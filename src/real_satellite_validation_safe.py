from pathlib import Path
import json
import math
import numpy as np
import h5py
import cv2
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "data" / "raw" / "real_triplets" / "triplet_01"
OUTPUT_DIR = PROJECT_ROOT / "data" / "outputs" / "real_triplet_01_safe"

FRAME_T0 = INPUT_DIR / "frame_t0.nc"
FRAME_TMID = INPUT_DIR / "frame_tmid.nc"
FRAME_T1 = INPUT_DIR / "frame_t1.nc"

VARIABLE_NAME = "CMI"
CROP_SIZE = 256


def read_attr(attrs, name, default):
    value = attrs.get(name, default)
    if isinstance(value, np.ndarray):
        value = value.flat[0]
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="ignore")
    return value


def read_center_crop_only(path):
    path = Path(path)

    with h5py.File(path, "r") as file:
        dataset = file[VARIABLE_NAME]

        height, width = dataset.shape
        y0 = (height - CROP_SIZE) // 2
        x0 = (width - CROP_SIZE) // 2

        raw_crop = dataset[y0:y0 + CROP_SIZE, x0:x0 + CROP_SIZE].astype(np.float32)

        scale_factor = float(read_attr(dataset.attrs, "scale_factor", 1.0))
        add_offset = float(read_attr(dataset.attrs, "add_offset", 0.0))
        fill_value = read_attr(dataset.attrs, "_FillValue", None)

        mask = np.zeros(raw_crop.shape, dtype=bool)

        if fill_value is not None:
            mask |= raw_crop == float(fill_value)

        if "DQF" in file:
            dqf_crop = file["DQF"][y0:y0 + CROP_SIZE, x0:x0 + CROP_SIZE]
            mask |= dqf_crop != 0

        kelvin = raw_crop * scale_factor + add_offset
        kelvin[mask] = np.nan

        if np.isnan(kelvin).all():
            raise ValueError(f"All values are NaN in crop for {path.name}")

        median_value = np.nanmedian(kelvin)
        kelvin[np.isnan(kelvin)] = median_value

        metadata = {
            "file": path.name,
            "full_shape": [int(height), int(width)],
            "crop_size": CROP_SIZE,
            "crop_start_y": int(y0),
            "crop_start_x": int(x0),
            "scale_factor": scale_factor,
            "add_offset": add_offset,
            "min_kelvin": float(np.min(kelvin)),
            "max_kelvin": float(np.max(kelvin)),
            "mean_kelvin": float(np.mean(kelvin)),
        }

    return kelvin.astype(np.float32), metadata


def normalize_triplet(t0, tmid, t1):
    stack = np.stack([t0, tmid, t1], axis=0)

    low = float(np.percentile(stack, 1))
    high = float(np.percentile(stack, 99))

    if high <= low:
        raise ValueError("Invalid normalization range")

    def normalize(frame):
        frame = np.clip(frame, low, high)
        return ((frame - low) / (high - low)).astype(np.float32)

    return normalize(t0), normalize(tmid), normalize(t1), low, high


def linear_interpolation(t0, t1):
    return ((t0 + t1) / 2.0).astype(np.float32)


def optical_flow_interpolation(t0, t1):
    t0_u8 = np.uint8(np.clip(t0, 0, 1) * 255)
    t1_u8 = np.uint8(np.clip(t1, 0, 1) * 255)

    flow = cv2.calcOpticalFlowFarneback(
        t0_u8,
        t1_u8,
        None,
        pyr_scale=0.5,
        levels=3,
        winsize=25,
        iterations=3,
        poly_n=5,
        poly_sigma=1.2,
        flags=0,
    )

    height, width = t0.shape
    grid_x, grid_y = np.meshgrid(np.arange(width), np.arange(height))

    map_x0 = (grid_x - 0.5 * flow[:, :, 0]).astype(np.float32)
    map_y0 = (grid_y - 0.5 * flow[:, :, 1]).astype(np.float32)

    map_x1 = (grid_x + 0.5 * flow[:, :, 0]).astype(np.float32)
    map_y1 = (grid_y + 0.5 * flow[:, :, 1]).astype(np.float32)

    warped0 = cv2.remap(t0, map_x0, map_y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    warped1 = cv2.remap(t1, map_x1, map_y1, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    pred = ((warped0 + warped1) / 2.0).astype(np.float32)
    motion = np.sqrt(flow[:, :, 0] ** 2 + flow[:, :, 1] ** 2)

    return pred, normalize_map(motion)


def normalize_map(arr):
    arr = np.asarray(arr, dtype=np.float32)
    mn = float(np.min(arr))
    mx = float(np.max(arr))

    if mx - mn < 1e-8:
        return np.zeros_like(arr, dtype=np.float32)

    return ((arr - mn) / (mx - mn)).astype(np.float32)


def compute_metrics(pred, gt):
    error = pred - gt
    mse = float(np.mean(error ** 2))
    rmse = float(math.sqrt(mse))
    mae = float(np.mean(np.abs(error)))

    if mse <= 1e-12:
        psnr = 99.0
    else:
        psnr = float(20 * math.log10(1.0 / math.sqrt(mse)))

    return {
        "mse": mse,
        "rmse": rmse,
        "mae": mae,
        "psnr": psnr,
    }


def save_image(path, image, cmap="gray"):
    path.parent.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(5, 5))
    plt.imshow(image, cmap=cmap, vmin=0, vmax=1)
    plt.axis("off")
    plt.tight_layout(pad=0)
    plt.savefig(path, dpi=150, bbox_inches="tight", pad_inches=0)
    plt.close()


def save_heatmap(path, image):
    save_image(path, normalize_map(image), cmap="magma")


def save_overlay(path, base, mask):
    base = np.clip(base, 0, 1)
    rgb = np.dstack([base, base, base])
    overlay = rgb.copy()
    overlay[mask] = [1.0, 0.15, 0.05]
    mixed = 0.70 * rgb + 0.30 * overlay

    path.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(5, 5))
    plt.imshow(mixed)
    plt.axis("off")
    plt.tight_layout(pad=0)
    plt.savefig(path, dpi=150, bbox_inches="tight", pad_inches=0)
    plt.close()


def main():
    print("CloudFlow-X M12 SAFE Real Satellite Validation")
    print("Mode: 256x256 crop only")
    print("RIFE: OFF")
    print("Full 5424x5424 frame will NOT be loaded")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    t0_kelvin, meta0 = read_center_crop_only(FRAME_T0)
    tmid_kelvin, meta_mid = read_center_crop_only(FRAME_TMID)
    t1_kelvin, meta1 = read_center_crop_only(FRAME_T1)

    print("Crops loaded safely")
    print("Crop shape:", t0_kelvin.shape)

    t0, tmid, t1, low, high = normalize_triplet(t0_kelvin, tmid_kelvin, t1_kelvin)

    print(f"Normalization range: {low:.3f} K to {high:.3f} K")

    linear = linear_interpolation(t0, t1)
    optical_flow, motion = optical_flow_interpolation(t0, t1)

    linear_metrics = compute_metrics(linear, tmid)
    optical_flow_metrics = compute_metrics(optical_flow, tmid)

    model_disagreement = normalize_map(np.abs(linear - optical_flow))
    uncertainty = normalize_map(0.55 * model_disagreement + 0.45 * motion)
    confidence = 1.0 - uncertainty

    roi_threshold = np.quantile(uncertainty, 0.99)
    roi_mask = uncertainty >= roi_threshold

    save_image(OUTPUT_DIR / "real_safe_t0_input.png", t0)
    save_image(OUTPUT_DIR / "real_safe_tmid_ground_truth.png", tmid)
    save_image(OUTPUT_DIR / "real_safe_t1_input.png", t1)

    save_image(OUTPUT_DIR / "real_safe_linear_mid.png", linear)
    save_image(OUTPUT_DIR / "real_safe_optical_flow_mid.png", optical_flow)

    save_heatmap(OUTPUT_DIR / "real_safe_linear_error_heatmap.png", np.abs(linear - tmid))
    save_heatmap(OUTPUT_DIR / "real_safe_optical_flow_error_heatmap.png", np.abs(optical_flow - tmid))
    save_heatmap(OUTPUT_DIR / "real_safe_motion_map.png", motion)
    save_heatmap(OUTPUT_DIR / "real_safe_model_disagreement.png", model_disagreement)
    save_heatmap(OUTPUT_DIR / "real_safe_uncertainty_heatmap.png", uncertainty)
    save_image(OUTPUT_DIR / "real_safe_confidence_map.png", confidence)
    save_overlay(OUTPUT_DIR / "real_safe_adaptive_roi_overlay.png", optical_flow, roi_mask)

    results = {
        "mode": "safe_real_satellite_validation",
        "rife": "disabled",
        "crop_size": CROP_SIZE,
        "variable": VARIABLE_NAME,
        "normalization_low_kelvin": low,
        "normalization_high_kelvin": high,
        "metadata": {
            "t0": meta0,
            "tmid": meta_mid,
            "t1": meta1,
        },
        "metrics": {
            "linear_interpolation": linear_metrics,
            "optical_flow_interpolation": optical_flow_metrics,
        },
        "uncertainty_summary": {
            "mean_uncertainty": float(np.mean(uncertainty)),
            "mean_confidence": float(np.mean(confidence)),
            "roi_area_percentage": float(np.mean(roi_mask) * 100),
        },
    }

    with open(OUTPUT_DIR / "real_safe_validation_results.json", "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)

    print("\nSAFE validation completed successfully")
    print("Outputs saved to:", OUTPUT_DIR)

    print("\nLinear metrics:")
    for key, value in linear_metrics.items():
        print(f"  {key}: {value}")

    print("\nOptical Flow metrics:")
    for key, value in optical_flow_metrics.items():
        print(f"  {key}: {value}")

    print("\nUncertainty summary:")
    print("  mean_uncertainty:", results["uncertainty_summary"]["mean_uncertainty"])
    print("  mean_confidence:", results["uncertainty_summary"]["mean_confidence"])
    print("  roi_area_percentage:", results["uncertainty_summary"]["roi_area_percentage"])


if __name__ == "__main__":
    main()
