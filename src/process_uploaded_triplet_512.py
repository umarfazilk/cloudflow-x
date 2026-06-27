from pathlib import Path
import json
import math
import shutil

import cv2
import h5py
import numpy as np
import pandas as pd
import xarray as xr


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "data" / "raw" / "uploaded_triplets" / "latest"
OUTPUT_DIR = PROJECT_ROOT / "data" / "outputs" / "uploaded_triplet_latest"
DASHBOARD_RESULTS_DIR = PROJECT_ROOT / "ui" / "public" / "results" / "uploaded_triplet_latest"

FRAME_T0 = INPUT_DIR / "frame_t0.nc"
FRAME_TMID = INPUT_DIR / "frame_tmid.nc"
FRAME_T1 = INPUT_DIR / "frame_t1.nc"

VARIABLE_NAME = "CMI"
CROP_SIZE = 512


def read_attr(attrs, name, default):
    value = attrs.get(name, default)

    if isinstance(value, np.ndarray):
        value = value.flat[0]

    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="ignore")

    return value


def read_center_crop(path):
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Missing uploaded file: {path}")

    with h5py.File(path, "r") as file:
        if VARIABLE_NAME not in file:
            raise KeyError(f"Variable '{VARIABLE_NAME}' not found in {path.name}")

        dataset = file[VARIABLE_NAME]

        height, width = dataset.shape

        if height < CROP_SIZE or width < CROP_SIZE:
            raise ValueError(
                f"{path.name} is smaller than {CROP_SIZE}x{CROP_SIZE}. "
                f"Found shape: {height}x{width}"
            )

        y0 = (height - CROP_SIZE) // 2
        x0 = (width - CROP_SIZE) // 2

        raw_crop = dataset[y0:y0 + CROP_SIZE, x0:x0 + CROP_SIZE].astype(np.float32)

        scale_factor = float(read_attr(dataset.attrs, "scale_factor", 1.0))
        add_offset = float(read_attr(dataset.attrs, "add_offset", 0.0))
        fill_value = read_attr(dataset.attrs, "_FillValue", None)

        mask = np.zeros(raw_crop.shape, dtype=bool)

        if fill_value is not None:
            mask |= raw_crop == float(fill_value)

        dqf_available = "DQF" in file

        if dqf_available:
            dqf_crop = file["DQF"][y0:y0 + CROP_SIZE, x0:x0 + CROP_SIZE]
            mask |= dqf_crop != 0

        kelvin = raw_crop * scale_factor + add_offset
        kelvin[mask] = np.nan

        if np.isnan(kelvin).all():
            raise ValueError(f"All values are invalid/NaN in crop for {path.name}")

        median_value = np.nanmedian(kelvin)
        kelvin[np.isnan(kelvin)] = median_value

        metadata = {
            "file": path.name,
            "full_shape_y": int(height),
            "full_shape_x": int(width),
            "crop_size": int(CROP_SIZE),
            "crop_start_y": int(y0),
            "crop_start_x": int(x0),
            "scale_factor": float(scale_factor),
            "add_offset": float(add_offset),
            "dqf_available": bool(dqf_available),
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
        raise ValueError("Invalid normalization range.")

    def normalize(frame):
        frame = np.clip(frame, low, high)
        return ((frame - low) / (high - low)).astype(np.float32)

    return normalize(t0), normalize(tmid), normalize(t1), low, high


def denormalize(frame, low, high):
    return (frame * (high - low) + low).astype(np.float32)


def normalize_map(arr):
    arr = np.asarray(arr, dtype=np.float32)

    mn = float(np.min(arr))
    mx = float(np.max(arr))

    if mx - mn < 1e-8:
        return np.zeros_like(arr, dtype=np.float32)

    return ((arr - mn) / (mx - mn)).astype(np.float32)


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

    warped0 = cv2.remap(
        t0,
        map_x0,
        map_y0,
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT,
    )

    warped1 = cv2.remap(
        t1,
        map_x1,
        map_y1,
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT,
    )

    pred = ((warped0 + warped1) / 2.0).astype(np.float32)
    motion = np.sqrt(flow[:, :, 0] ** 2 + flow[:, :, 1] ** 2)

    return pred, normalize_map(motion)


def rife_interpolation_required(t0, t1):
    print("Loading RIFE for uploaded triplet processing...")

    try:
        from src.rife_inference import rife_interpolation

        rife = rife_interpolation(t0, t1)
        rife = np.asarray(rife, dtype=np.float32)

        if rife.ndim == 3:
            rife = np.squeeze(rife)

        if rife.shape != t0.shape:
            rife = cv2.resize(rife, (t0.shape[1], t0.shape[0]))

        rife = np.clip(rife, 0, 1).astype(np.float32)

        print("RIFE completed successfully.")
        return rife

    except Exception as error:
        raise RuntimeError(
            "RIFE processing failed. "
            "This endpoint requires RIFE output. "
            f"Reason: {error}"
        )


def compute_metrics(pred, gt):
    pred = np.clip(pred, 0, 1).astype(np.float32)
    gt = np.clip(gt, 0, 1).astype(np.float32)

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
        "psnr_db": psnr,
    }


def compute_uncertainty(linear, optical_flow, rife, motion):
    stack = np.stack([linear, optical_flow, rife], axis=0)

    model_disagreement = normalize_map(np.std(stack, axis=0))
    uncertainty = normalize_map(0.55 * model_disagreement + 0.45 * motion)
    confidence = 1.0 - uncertainty

    roi_threshold = np.quantile(uncertainty, 0.99)
    roi_mask = (uncertainty >= roi_threshold).astype(np.uint8)

    return {
        "model_disagreement": model_disagreement.astype(np.float32),
        "uncertainty": uncertainty.astype(np.float32),
        "confidence": confidence.astype(np.float32),
        "roi_mask": roi_mask,
        "summary": {
            "mean_uncertainty": float(np.mean(uncertainty)),
            "mean_confidence": float(np.mean(confidence)),
            "roi_area_percentage": float(np.mean(roi_mask) * 100),
        },
    }


def save_gray_png(path, frame):
    frame = np.clip(frame, 0, 1)
    image = (frame * 255).astype(np.uint8)
    cv2.imwrite(str(path), image)


def save_heatmap_png(path, frame):
    frame = normalize_map(frame)
    image = (frame * 255).astype(np.uint8)
    heatmap = cv2.applyColorMap(image, cv2.COLORMAP_TURBO)
    cv2.imwrite(str(path), heatmap)


def save_mask_png(path, mask):
    image = (mask.astype(np.uint8) * 255)
    cv2.imwrite(str(path), image)


def save_all_pngs(t0, tmid, t1, linear, optical_flow, rife, uncertainty_bundle):
    save_gray_png(OUTPUT_DIR / "input_t0.png", t0)
    save_gray_png(OUTPUT_DIR / "ground_truth_tmid.png", tmid)
    save_gray_png(OUTPUT_DIR / "input_t1.png", t1)

    save_gray_png(OUTPUT_DIR / "linear_output.png", linear)
    save_gray_png(OUTPUT_DIR / "optical_flow_output.png", optical_flow)
    save_gray_png(OUTPUT_DIR / "rife_output.png", rife)

    save_heatmap_png(OUTPUT_DIR / "linear_error_heatmap.png", np.abs(linear - tmid))
    save_heatmap_png(OUTPUT_DIR / "optical_flow_error_heatmap.png", np.abs(optical_flow - tmid))
    save_heatmap_png(OUTPUT_DIR / "rife_error_heatmap.png", np.abs(rife - tmid))

    save_heatmap_png(OUTPUT_DIR / "uncertainty_heatmap.png", uncertainty_bundle["uncertainty"])
    save_heatmap_png(OUTPUT_DIR / "confidence_map.png", uncertainty_bundle["confidence"])
    save_mask_png(OUTPUT_DIR / "adaptive_roi_mask.png", uncertainty_bundle["roi_mask"])


def save_netcdf(path, t0, tmid, t1, linear, optical_flow, rife, uncertainty_bundle, low, high, metadata, metrics):
    y = np.arange(t0.shape[0], dtype=np.int32)
    x = np.arange(t0.shape[1], dtype=np.int32)

    ds = xr.Dataset(
        data_vars={
            "t0_normalized": (("y", "x"), t0.astype(np.float32)),
            "tmid_ground_truth_normalized": (("y", "x"), tmid.astype(np.float32)),
            "t1_normalized": (("y", "x"), t1.astype(np.float32)),

            "linear_interpolated_normalized": (("y", "x"), linear.astype(np.float32)),
            "optical_flow_interpolated_normalized": (("y", "x"), optical_flow.astype(np.float32)),
            "rife_interpolated_normalized": (("y", "x"), rife.astype(np.float32)),

            "linear_interpolated_kelvin": (("y", "x"), denormalize(linear, low, high)),
            "optical_flow_interpolated_kelvin": (("y", "x"), denormalize(optical_flow, low, high)),
            "rife_interpolated_kelvin": (("y", "x"), denormalize(rife, low, high)),

            "linear_absolute_error": (("y", "x"), np.abs(linear - tmid).astype(np.float32)),
            "optical_flow_absolute_error": (("y", "x"), np.abs(optical_flow - tmid).astype(np.float32)),
            "rife_absolute_error": (("y", "x"), np.abs(rife - tmid).astype(np.float32)),

            "model_disagreement": (("y", "x"), uncertainty_bundle["model_disagreement"].astype(np.float32)),
            "uncertainty": (("y", "x"), uncertainty_bundle["uncertainty"].astype(np.float32)),
            "confidence": (("y", "x"), uncertainty_bundle["confidence"].astype(np.float32)),
            "adaptive_roi_mask": (("y", "x"), uncertainty_bundle["roi_mask"].astype(np.uint8)),
        },
        coords={"y": y, "x": x},
        attrs={
            "title": "CloudFlow-X Uploaded Triplet 512x512 Processing Export",
            "project": "CloudFlow-X",
            "source": "User uploaded NetCDF/HDF5 triplet",
            "variable": VARIABLE_NAME,
            "crop_size": int(CROP_SIZE),
            "normalization_low_kelvin": float(low),
            "normalization_high_kelvin": float(high),
            "best_method": "optical_flow_interpolation",
            "metrics_json": json.dumps(metrics),
            "uncertainty_summary_json": json.dumps(uncertainty_bundle["summary"]),
            "t0_file": metadata["t0"]["file"],
            "tmid_file": metadata["tmid"]["file"],
            "t1_file": metadata["t1"]["file"],
        },
    )

    encoding = {
        name: {"zlib": True, "complevel": 4}
        for name in ds.data_vars
    }

    ds.to_netcdf(path, encoding=encoding)


def save_hdf5(path, t0, tmid, t1, linear, optical_flow, rife, uncertainty_bundle, low, high, metadata, metrics):
    with h5py.File(path, "w") as file:
        file.attrs["title"] = "CloudFlow-X Uploaded Triplet 512x512 Processing Export"
        file.attrs["project"] = "CloudFlow-X"
        file.attrs["source"] = "User uploaded NetCDF/HDF5 triplet"
        file.attrs["variable"] = VARIABLE_NAME
        file.attrs["crop_size"] = int(CROP_SIZE)
        file.attrs["normalization_low_kelvin"] = float(low)
        file.attrs["normalization_high_kelvin"] = float(high)
        file.attrs["best_method"] = "optical_flow_interpolation"
        file.attrs["metrics_json"] = json.dumps(metrics)
        file.attrs["uncertainty_summary_json"] = json.dumps(uncertainty_bundle["summary"])

        inputs = file.create_group("inputs")
        outputs = file.create_group("outputs")
        errors = file.create_group("errors")
        reliability = file.create_group("reliability")
        meta_group = file.create_group("metadata")

        inputs.create_dataset("t0_normalized", data=t0.astype(np.float32), compression="gzip")
        inputs.create_dataset("tmid_ground_truth_normalized", data=tmid.astype(np.float32), compression="gzip")
        inputs.create_dataset("t1_normalized", data=t1.astype(np.float32), compression="gzip")

        outputs.create_dataset("linear_interpolated_normalized", data=linear.astype(np.float32), compression="gzip")
        outputs.create_dataset("optical_flow_interpolated_normalized", data=optical_flow.astype(np.float32), compression="gzip")
        outputs.create_dataset("rife_interpolated_normalized", data=rife.astype(np.float32), compression="gzip")

        outputs.create_dataset("linear_interpolated_kelvin", data=denormalize(linear, low, high), compression="gzip")
        outputs.create_dataset("optical_flow_interpolated_kelvin", data=denormalize(optical_flow, low, high), compression="gzip")
        outputs.create_dataset("rife_interpolated_kelvin", data=denormalize(rife, low, high), compression="gzip")

        errors.create_dataset("linear_absolute_error", data=np.abs(linear - tmid).astype(np.float32), compression="gzip")
        errors.create_dataset("optical_flow_absolute_error", data=np.abs(optical_flow - tmid).astype(np.float32), compression="gzip")
        errors.create_dataset("rife_absolute_error", data=np.abs(rife - tmid).astype(np.float32), compression="gzip")

        reliability.create_dataset("model_disagreement", data=uncertainty_bundle["model_disagreement"].astype(np.float32), compression="gzip")
        reliability.create_dataset("uncertainty", data=uncertainty_bundle["uncertainty"].astype(np.float32), compression="gzip")
        reliability.create_dataset("confidence", data=uncertainty_bundle["confidence"].astype(np.float32), compression="gzip")
        reliability.create_dataset("adaptive_roi_mask", data=uncertainty_bundle["roi_mask"].astype(np.uint8), compression="gzip")

        for key, values in metadata.items():
            subgroup = meta_group.create_group(key)
            for attr_name, attr_value in values.items():
                subgroup.attrs[attr_name] = attr_value


def save_metrics_csv(path, metrics):
    rows = []

    for method, values in metrics.items():
        rows.append({
            "method": method,
            "mse": values["mse"],
            "rmse": values["rmse"],
            "mae": values["mae"],
            "psnr_db": values["psnr_db"],
        })

    pd.DataFrame(rows).to_csv(path, index=False)


def copy_outputs_to_dashboard():
    DASHBOARD_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    for file_path in OUTPUT_DIR.iterdir():
        if file_path.is_file():
            shutil.copy2(file_path, DASHBOARD_RESULTS_DIR / file_path.name)


def process_uploaded_triplet_512():
    print("CloudFlow-X uploaded triplet processing started.")
    print("Mode: 512x512 safe crop")
    print("Input folder:", INPUT_DIR)

    required_files = [FRAME_T0, FRAME_TMID, FRAME_T1]

    for file_path in required_files:
        if not file_path.exists():
            raise FileNotFoundError(f"Missing uploaded file: {file_path}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for old_file in OUTPUT_DIR.iterdir():
        if old_file.is_file():
            old_file.unlink()

    t0_kelvin, meta0 = read_center_crop(FRAME_T0)
    tmid_kelvin, meta_mid = read_center_crop(FRAME_TMID)
    t1_kelvin, meta1 = read_center_crop(FRAME_T1)

    metadata = {
        "t0": meta0,
        "tmid": meta_mid,
        "t1": meta1,
    }

    t0, tmid, t1, low, high = normalize_triplet(
        t0_kelvin,
        tmid_kelvin,
        t1_kelvin,
    )

    print(f"Crop loaded: {CROP_SIZE}x{CROP_SIZE}")
    print(f"Normalization range: {low:.3f} K to {high:.3f} K")

    linear = linear_interpolation(t0, t1)
    optical_flow, motion = optical_flow_interpolation(t0, t1)
    rife = rife_interpolation_required(t0, t1)

    metrics = {
        "linear_interpolation": compute_metrics(linear, tmid),
        "optical_flow_interpolation": compute_metrics(optical_flow, tmid),
        "rife_deep_interpolation": compute_metrics(rife, tmid),
    }

    uncertainty_bundle = compute_uncertainty(linear, optical_flow, rife, motion)

    np.save(OUTPUT_DIR / "rife_output_normalized.npy", rife)

    save_all_pngs(
        t0,
        tmid,
        t1,
        linear,
        optical_flow,
        rife,
        uncertainty_bundle,
    )

    save_netcdf(
        OUTPUT_DIR / "cloudflowx_uploaded_triplet_512_validation.nc",
        t0,
        tmid,
        t1,
        linear,
        optical_flow,
        rife,
        uncertainty_bundle,
        low,
        high,
        metadata,
        metrics,
    )

    save_hdf5(
        OUTPUT_DIR / "cloudflowx_uploaded_triplet_512_validation.h5",
        t0,
        tmid,
        t1,
        linear,
        optical_flow,
        rife,
        uncertainty_bundle,
        low,
        high,
        metadata,
        metrics,
    )

    save_metrics_csv(
        OUTPUT_DIR / "cloudflowx_uploaded_triplet_512_metrics.csv",
        metrics,
    )

    summary = {
        "status": "success",
        "project": "CloudFlow-X",
        "mode": "uploaded_triplet_512_processing",
        "source": "Uploaded triplet from data/raw/uploaded_triplets/latest",
        "variable": VARIABLE_NAME,
        "crop_size": CROP_SIZE,
        "normalization_low_kelvin": low,
        "normalization_high_kelvin": high,
        "best_method": "optical_flow_interpolation",
        "metadata": metadata,
        "metrics": metrics,
        "uncertainty_summary": uncertainty_bundle["summary"],
        "output_folder": str(OUTPUT_DIR),
        "dashboard_results_folder": str(DASHBOARD_RESULTS_DIR),
        "dashboard_urls": {
            "input_t0": "/results/uploaded_triplet_latest/input_t0.png",
            "ground_truth_tmid": "/results/uploaded_triplet_latest/ground_truth_tmid.png",
            "input_t1": "/results/uploaded_triplet_latest/input_t1.png",
            "linear_output": "/results/uploaded_triplet_latest/linear_output.png",
            "optical_flow_output": "/results/uploaded_triplet_latest/optical_flow_output.png",
            "rife_output": "/results/uploaded_triplet_latest/rife_output.png",
            "uncertainty_heatmap": "/results/uploaded_triplet_latest/uncertainty_heatmap.png",
            "confidence_map": "/results/uploaded_triplet_latest/confidence_map.png",
            "adaptive_roi_mask": "/results/uploaded_triplet_latest/adaptive_roi_mask.png",
            "netcdf": "/results/uploaded_triplet_latest/cloudflowx_uploaded_triplet_512_validation.nc",
            "hdf5": "/results/uploaded_triplet_latest/cloudflowx_uploaded_triplet_512_validation.h5",
            "csv": "/results/uploaded_triplet_latest/cloudflowx_uploaded_triplet_512_metrics.csv",
            "json": "/results/uploaded_triplet_latest/cloudflowx_uploaded_triplet_512_summary.json",
        },
    }

    with open(OUTPUT_DIR / "cloudflowx_uploaded_triplet_512_summary.json", "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)

    copy_outputs_to_dashboard()

    print("Uploaded triplet processing completed.")
    print("Output folder:", OUTPUT_DIR)
    print("Dashboard folder:", DASHBOARD_RESULTS_DIR)

    return summary


if __name__ == "__main__":
    result = process_uploaded_triplet_512()
    print(json.dumps(result, indent=2))
