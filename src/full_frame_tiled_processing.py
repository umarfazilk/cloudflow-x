from pathlib import Path
import csv
import json
import math
import shutil
import time

import cv2
import h5py
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "data" / "raw" / "uploaded_triplets" / "latest"
OUTPUT_DIR = PROJECT_ROOT / "data" / "outputs" / "full_frame_tiled_latest"
DASHBOARD_DIR = PROJECT_ROOT / "ui" / "public" / "results" / "full_frame_tiled_latest"

FRAME_T0 = INPUT_DIR / "frame_t0.nc"
FRAME_TMID = INPUT_DIR / "frame_tmid.nc"
FRAME_T1 = INPUT_DIR / "frame_t1.nc"

TILE_SIZE = 512
OVERLAP = 64
STEP = TILE_SIZE - OVERLAP
PREVIEW_MAX_SIZE = 1400


def attr_to_scalar(value, default=None):
    if value is None:
        return default

    if isinstance(value, np.ndarray):
        if value.size == 0:
            return default
        value = value.ravel()[0]

    if isinstance(value, bytes):
        return value.decode("utf-8", errors="ignore")

    try:
        return value.item()
    except Exception:
        return value


def read_goes_cmi(file_path: Path):
    if not file_path.exists():
        raise FileNotFoundError(f"Missing input file: {file_path}")

    with h5py.File(file_path, "r") as h5:
        if "CMI" in h5:
            variable_name = "CMI"
        else:
            keys = list(h5.keys())
            raise KeyError(f"CMI variable not found in {file_path}. Available keys: {keys[:30]}")

        dataset = h5[variable_name]
        raw = dataset[()]

        attrs = dict(dataset.attrs)

        fill_value = attr_to_scalar(attrs.get("_FillValue"), None)
        scale_factor = attr_to_scalar(attrs.get("scale_factor"), 1.0)
        add_offset = attr_to_scalar(attrs.get("add_offset"), 0.0)
        unsigned_flag = attr_to_scalar(attrs.get("_Unsigned"), "")

        fill_mask = np.zeros(raw.shape, dtype=bool)
        if fill_value is not None:
            try:
                fill_mask = raw == fill_value
            except Exception:
                fill_mask = np.zeros(raw.shape, dtype=bool)

        unsigned_text = str(unsigned_flag).lower()
        if unsigned_text == "true" and raw.dtype == np.int16:
            data = raw.view(np.uint16).astype(np.float32)
        else:
            data = raw.astype(np.float32)

        data = data * float(scale_factor) + float(add_offset)
        data[fill_mask] = np.nan

        # This project is using GOES ABI thermal CMI in Kelvin.
        # Remove physically impossible values.
        data[(data < 100.0) | (data > 400.0)] = np.nan

        meta = {
            "variable": variable_name,
            "shape": list(data.shape),
            "dtype_raw": str(raw.dtype),
            "scale_factor": float(scale_factor),
            "add_offset": float(add_offset),
            "unsigned": str(unsigned_flag),
        }

        return data.astype(np.float32), meta


def compute_normalization(t0, tmid, t1):
    lows = []
    highs = []

    for arr in [t0, tmid, t1]:
        valid = arr[np.isfinite(arr)]
        if valid.size == 0:
            continue
        lows.append(float(np.nanmin(valid)))
        highs.append(float(np.nanmax(valid)))

    if not lows or not highs:
        raise ValueError("No valid pixels found for normalization.")

    low = min(lows)
    high = max(highs)

    if not np.isfinite(low) or not np.isfinite(high) or high <= low:
        raise ValueError(f"Invalid normalization range: low={low}, high={high}")

    return low, high


def normalize_frame(arr, low, high):
    norm = (arr - low) / (high - low)
    norm = np.clip(norm, 0.0, 1.0)
    return norm.astype(np.float32)


def generate_starts(length, tile_size, step):
    if length <= tile_size:
        return [0]

    starts = list(range(0, length - tile_size + 1, step))
    final_start = length - tile_size

    if starts[-1] != final_start:
        starts.append(final_start)

    return starts


def make_blend_weight(height, width):
    wy = np.hanning(height).astype(np.float32)
    wx = np.hanning(width).astype(np.float32)

    if height <= 2:
        wy = np.ones(height, dtype=np.float32)

    if width <= 2:
        wx = np.ones(width, dtype=np.float32)

    weight = np.outer(wy, wx).astype(np.float32)

    # Avoid zero-weight edges.
    weight = np.maximum(weight, 0.05)

    return weight


def optical_flow_midpoint(tile_t0, tile_t1):
    tile_t0 = np.nan_to_num(tile_t0, nan=0.0).astype(np.float32)
    tile_t1 = np.nan_to_num(tile_t1, nan=0.0).astype(np.float32)

    prev_u8 = (np.clip(tile_t0, 0.0, 1.0) * 255.0).astype(np.uint8)
    next_u8 = (np.clip(tile_t1, 0.0, 1.0) * 255.0).astype(np.uint8)

    flow = cv2.calcOpticalFlowFarneback(
        prev_u8,
        next_u8,
        None,
        0.5,
        3,
        15,
        3,
        5,
        1.2,
        0,
    )

    height, width = tile_t0.shape

    grid_x, grid_y = np.meshgrid(
        np.arange(width, dtype=np.float32),
        np.arange(height, dtype=np.float32),
    )

    map_t0_x = grid_x - 0.5 * flow[..., 0]
    map_t0_y = grid_y - 0.5 * flow[..., 1]

    map_t1_x = grid_x + 0.5 * flow[..., 0]
    map_t1_y = grid_y + 0.5 * flow[..., 1]

    warped_t0 = cv2.remap(
        tile_t0,
        map_t0_x,
        map_t0_y,
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT101,
    )

    warped_t1 = cv2.remap(
        tile_t1,
        map_t1_x,
        map_t1_y,
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT101,
    )

    midpoint = 0.5 * warped_t0 + 0.5 * warped_t1
    midpoint = np.clip(midpoint, 0.0, 1.0)

    return midpoint.astype(np.float32)


def calculate_metrics(pred, truth, valid_mask):
    mask = valid_mask & np.isfinite(pred) & np.isfinite(truth)

    if np.count_nonzero(mask) == 0:
        return {
            "mse": None,
            "rmse": None,
            "mae": None,
            "psnr_db": None,
            "valid_pixels": 0,
        }

    diff = pred[mask].astype(np.float64) - truth[mask].astype(np.float64)

    mse = float(np.mean(diff ** 2))
    rmse = float(math.sqrt(mse))
    mae = float(np.mean(np.abs(diff)))

    if mse <= 0:
        psnr = float("inf")
    else:
        psnr = float(10.0 * math.log10(1.0 / mse))

    return {
        "mse": mse,
        "rmse": rmse,
        "mae": mae,
        "psnr_db": psnr,
        "valid_pixels": int(np.count_nonzero(mask)),
    }


def resize_preview_uint8(image_uint8):
    height, width = image_uint8.shape[:2]
    longest = max(height, width)

    if longest <= PREVIEW_MAX_SIZE:
        return image_uint8

    scale = PREVIEW_MAX_SIZE / float(longest)
    new_width = int(round(width * scale))
    new_height = int(round(height * scale))

    return cv2.resize(image_uint8, (new_width, new_height), interpolation=cv2.INTER_AREA)


def save_gray_png(arr, path):
    arr = np.nan_to_num(arr, nan=0.0)
    img = (np.clip(arr, 0.0, 1.0) * 255.0).astype(np.uint8)
    img = resize_preview_uint8(img)
    cv2.imwrite(str(path), img)


def save_heatmap_png(arr, path):
    arr = arr.astype(np.float32)
    finite = np.isfinite(arr)

    if np.count_nonzero(finite) == 0:
        norm = np.zeros(arr.shape, dtype=np.float32)
    else:
        values = arr[finite]
        high = float(np.nanpercentile(values, 99.0))
        if not np.isfinite(high) or high <= 0:
            high = float(np.nanmax(values)) if values.size else 1.0
        if not np.isfinite(high) or high <= 0:
            high = 1.0
        norm = np.clip(arr / high, 0.0, 1.0)
        norm[~finite] = 0.0

    img = (norm * 255.0).astype(np.uint8)
    img = resize_preview_uint8(img)

    colored = cv2.applyColorMap(img, cv2.COLORMAP_JET)
    cv2.imwrite(str(path), colored)


def save_mask_png(mask, path):
    img = (mask.astype(np.uint8) * 255).astype(np.uint8)
    img = resize_preview_uint8(img)
    cv2.imwrite(str(path), img)


def export_metrics_csv(metrics, path):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["method", "mse", "rmse", "mae", "psnr_db", "valid_pixels"])

        for method, values in metrics.items():
            writer.writerow([
                method,
                values["mse"],
                values["rmse"],
                values["mae"],
                values["psnr_db"],
                values["valid_pixels"],
            ])


def export_hdf5(path, arrays, metadata):
    with h5py.File(path, "w") as h5:
        h5.attrs["project"] = "CloudFlow-X"
        h5.attrs["mode"] = "full_frame_tiled_linear_optical_flow"
        h5.attrs["tile_size"] = TILE_SIZE
        h5.attrs["overlap"] = OVERLAP
        h5.attrs["step"] = STEP

        for key, value in metadata.items():
            try:
                h5.attrs[key] = value
            except Exception:
                h5.attrs[key] = str(value)

        for name, arr in arrays.items():
            h5.create_dataset(
                name,
                data=arr.astype(np.float32),
                compression="gzip",
                compression_opts=4,
                chunks=True,
            )


def export_netcdf(path, arrays, metadata):
    try:
        from netCDF4 import Dataset
    except Exception as error:
        print(f"NetCDF export skipped. netCDF4 not available: {error}")
        return False

    height, width = next(iter(arrays.values())).shape

    with Dataset(path, "w", format="NETCDF4") as ds:
        ds.createDimension("y", height)
        ds.createDimension("x", width)

        ds.project = "CloudFlow-X"
        ds.mode = "full_frame_tiled_linear_optical_flow"
        ds.tile_size = TILE_SIZE
        ds.overlap = OVERLAP
        ds.step = STEP

        for key, value in metadata.items():
            try:
                setattr(ds, key, value)
            except Exception:
                setattr(ds, key, str(value))

        for name, arr in arrays.items():
            var = ds.createVariable(
                name,
                "f4",
                ("y", "x"),
                zlib=True,
                complevel=4,
                fill_value=np.nan,
            )
            var[:, :] = arr.astype(np.float32)

    return True


def copy_dashboard_files(output_dir, dashboard_dir):
    dashboard_dir.mkdir(parents=True, exist_ok=True)

    for file_path in output_dir.iterdir():
        if file_path.suffix.lower() in [".png", ".csv", ".json"]:
            shutil.copy2(file_path, dashboard_dir / file_path.name)


def main():
    start_time = time.time()

    print("CloudFlow-X full-frame tiled processing started.")
    print("Mode: 5424x5424 full frame, tiled Linear + Optical Flow")
    print(f"Input folder: {INPUT_DIR}")
    print(f"Tile size: {TILE_SIZE}")
    print(f"Overlap: {OVERLAP}")
    print(f"Step: {STEP}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading full-frame GOES ABI files...")
    t0_kelvin, meta_t0 = read_goes_cmi(FRAME_T0)
    tmid_kelvin, meta_tmid = read_goes_cmi(FRAME_TMID)
    t1_kelvin, meta_t1 = read_goes_cmi(FRAME_T1)

    if t0_kelvin.shape != tmid_kelvin.shape or t0_kelvin.shape != t1_kelvin.shape:
        raise ValueError(
            f"Input shapes do not match: "
            f"t0={t0_kelvin.shape}, tmid={tmid_kelvin.shape}, t1={t1_kelvin.shape}"
        )

    height, width = t0_kelvin.shape

    print(f"Full-frame shape loaded: {height}x{width}")

    low, high = compute_normalization(t0_kelvin, tmid_kelvin, t1_kelvin)
    print(f"Normalization range: {low:.3f} K to {high:.3f} K")

    valid_mask = (
        np.isfinite(t0_kelvin)
        & np.isfinite(tmid_kelvin)
        & np.isfinite(t1_kelvin)
    )

    valid_pixels = int(np.count_nonzero(valid_mask))
    total_pixels = int(height * width)
    valid_percentage = 100.0 * valid_pixels / total_pixels

    print(f"Valid pixels: {valid_pixels} / {total_pixels} ({valid_percentage:.2f}%)")

    print("\nNormalizing frames...")
    t0_norm = normalize_frame(t0_kelvin, low, high)
    tmid_norm = normalize_frame(tmid_kelvin, low, high)
    t1_norm = normalize_frame(t1_kelvin, low, high)

    t0_norm = np.nan_to_num(t0_norm, nan=0.0).astype(np.float32)
    tmid_norm = np.nan_to_num(tmid_norm, nan=0.0).astype(np.float32)
    t1_norm = np.nan_to_num(t1_norm, nan=0.0).astype(np.float32)

    print("Creating full-frame Linear interpolation...")
    linear_mid = 0.5 * t0_norm + 0.5 * t1_norm
    linear_mid[~valid_mask] = np.nan

    print("Creating tiled Optical Flow interpolation...")
    optical_sum = np.zeros((height, width), dtype=np.float32)
    weight_sum = np.zeros((height, width), dtype=np.float32)

    y_starts = generate_starts(height, TILE_SIZE, STEP)
    x_starts = generate_starts(width, TILE_SIZE, STEP)

    total_tiles = len(y_starts) * len(x_starts)
    tile_counter = 0

    weight = make_blend_weight(TILE_SIZE, TILE_SIZE)

    for y0 in y_starts:
        for x0 in x_starts:
            tile_counter += 1

            y1 = y0 + TILE_SIZE
            x1 = x0 + TILE_SIZE

            tile_t0 = t0_norm[y0:y1, x0:x1]
            tile_t1 = t1_norm[y0:y1, x0:x1]

            tile_mid = optical_flow_midpoint(tile_t0, tile_t1)

            optical_sum[y0:y1, x0:x1] += tile_mid * weight
            weight_sum[y0:y1, x0:x1] += weight

            if tile_counter == 1 or tile_counter % 10 == 0 or tile_counter == total_tiles:
                print(f"Processed tile {tile_counter}/{total_tiles}")

    optical_mid = optical_sum / np.maximum(weight_sum, 1e-6)
    optical_mid = np.clip(optical_mid, 0.0, 1.0).astype(np.float32)
    optical_mid[~valid_mask] = np.nan

    del optical_sum
    del weight_sum

    print("\nCalculating metrics...")
    metrics = {
        "linear_interpolation": calculate_metrics(linear_mid, tmid_norm, valid_mask),
        "optical_flow_interpolation": calculate_metrics(optical_mid, tmid_norm, valid_mask),
    }

    best_method = min(
        metrics.keys(),
        key=lambda method: metrics[method]["mse"] if metrics[method]["mse"] is not None else float("inf"),
    )

    print("\nMetrics:")
    for method, values in metrics.items():
        print(
            f"{method}: "
            f"MSE={values['mse']}, "
            f"RMSE={values['rmse']}, "
            f"MAE={values['mae']}, "
            f"PSNR={values['psnr_db']}"
        )

    print(f"Best method: {best_method}")

    print("\nCreating uncertainty, confidence, and ROI maps...")
    uncertainty = np.abs(optical_mid - linear_mid).astype(np.float32)
    uncertainty[~valid_mask] = np.nan

    finite_unc = uncertainty[np.isfinite(uncertainty)]
    if finite_unc.size:
        unc_high = float(np.nanpercentile(finite_unc, 99.0))
        if not np.isfinite(unc_high) or unc_high <= 0:
            unc_high = float(np.nanmax(finite_unc))
        if not np.isfinite(unc_high) or unc_high <= 0:
            unc_high = 1.0
    else:
        unc_high = 1.0

    uncertainty_norm = np.clip(uncertainty / unc_high, 0.0, 1.0).astype(np.float32)
    confidence = 1.0 - uncertainty_norm
    confidence[~valid_mask] = np.nan

    tmid_for_grad = np.nan_to_num(tmid_norm, nan=0.0).astype(np.float32)
    grad_x = cv2.Sobel(tmid_for_grad, cv2.CV_32F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(tmid_for_grad, cv2.CV_32F, 0, 1, ksize=3)
    gradient_mag = np.sqrt(grad_x ** 2 + grad_y ** 2).astype(np.float32)

    finite_grad = gradient_mag[valid_mask]
    if finite_grad.size:
        grad_high = float(np.nanpercentile(finite_grad, 99.0))
        if not np.isfinite(grad_high) or grad_high <= 0:
            grad_high = float(np.nanmax(finite_grad))
        if not np.isfinite(grad_high) or grad_high <= 0:
            grad_high = 1.0
    else:
        grad_high = 1.0

    gradient_norm = np.clip(gradient_mag / grad_high, 0.0, 1.0).astype(np.float32)
    priority_map = 0.6 * np.nan_to_num(uncertainty_norm, nan=0.0) + 0.4 * gradient_norm
    priority_map[~valid_mask] = np.nan

    valid_priority = priority_map[np.isfinite(priority_map)]
    if valid_priority.size:
        roi_threshold = float(np.nanpercentile(valid_priority, 90.0))
    else:
        roi_threshold = 1.0

    adaptive_roi_mask = (priority_map >= roi_threshold) & valid_mask
    roi_percentage = 100.0 * int(np.count_nonzero(adaptive_roi_mask)) / max(valid_pixels, 1)

    uncertainty_summary = {
        "mean_uncertainty": float(np.nanmean(uncertainty_norm)),
        "mean_confidence": float(np.nanmean(confidence)),
        "roi_area_percentage_of_valid_pixels": float(roi_percentage),
        "uncertainty_normalization_p99": float(unc_high),
        "roi_threshold": float(roi_threshold),
    }

    print(
        f"Mean uncertainty={uncertainty_summary['mean_uncertainty']:.6f}, "
        f"Mean confidence={uncertainty_summary['mean_confidence']:.6f}, "
        f"ROI area={uncertainty_summary['roi_area_percentage_of_valid_pixels']:.3f}%"
    )

    print("\nSaving preview PNG files...")
    save_gray_png(t0_norm, OUTPUT_DIR / "full_frame_input_t0.png")
    save_gray_png(tmid_norm, OUTPUT_DIR / "full_frame_ground_truth_tmid.png")
    save_gray_png(t1_norm, OUTPUT_DIR / "full_frame_input_t1.png")
    save_gray_png(linear_mid, OUTPUT_DIR / "full_frame_linear_output.png")
    save_gray_png(optical_mid, OUTPUT_DIR / "full_frame_optical_flow_output.png")

    save_heatmap_png(np.abs(linear_mid - tmid_norm), OUTPUT_DIR / "full_frame_linear_error_heatmap.png")
    save_heatmap_png(np.abs(optical_mid - tmid_norm), OUTPUT_DIR / "full_frame_optical_flow_error_heatmap.png")
    save_heatmap_png(uncertainty_norm, OUTPUT_DIR / "full_frame_uncertainty_heatmap.png")
    save_heatmap_png(confidence, OUTPUT_DIR / "full_frame_confidence_map.png")
    save_mask_png(adaptive_roi_mask, OUTPUT_DIR / "full_frame_adaptive_roi_mask.png")

    print("Saving metrics CSV...")
    metrics_csv = OUTPUT_DIR / "cloudflowx_full_frame_tiled_metrics.csv"
    export_metrics_csv(metrics, metrics_csv)

    elapsed_seconds = time.time() - start_time

    summary = {
        "project": "CloudFlow-X",
        "mode": "full_frame_tiled_linear_optical_flow",
        "source": "Uploaded triplet from data/raw/uploaded_triplets/latest",
        "input_folder": str(INPUT_DIR),
        "output_folder": str(OUTPUT_DIR),
        "dashboard_folder": str(DASHBOARD_DIR),
        "frame_shape": {
            "height": int(height),
            "width": int(width),
        },
        "tile_config": {
            "tile_size": TILE_SIZE,
            "overlap": OVERLAP,
            "step": STEP,
            "number_of_tiles": int(total_tiles),
        },
        "normalization": {
            "low_kelvin": float(low),
            "high_kelvin": float(high),
        },
        "valid_pixels": {
            "count": valid_pixels,
            "total_pixels": total_pixels,
            "percentage": float(valid_percentage),
        },
        "metrics": metrics,
        "best_method": best_method,
        "uncertainty_summary": uncertainty_summary,
        "elapsed_seconds": float(elapsed_seconds),
        "dashboard_urls": {
            "input_t0": "/results/full_frame_tiled_latest/full_frame_input_t0.png",
            "ground_truth_tmid": "/results/full_frame_tiled_latest/full_frame_ground_truth_tmid.png",
            "input_t1": "/results/full_frame_tiled_latest/full_frame_input_t1.png",
            "linear_output": "/results/full_frame_tiled_latest/full_frame_linear_output.png",
            "optical_flow_output": "/results/full_frame_tiled_latest/full_frame_optical_flow_output.png",
            "linear_error_heatmap": "/results/full_frame_tiled_latest/full_frame_linear_error_heatmap.png",
            "optical_flow_error_heatmap": "/results/full_frame_tiled_latest/full_frame_optical_flow_error_heatmap.png",
            "uncertainty_heatmap": "/results/full_frame_tiled_latest/full_frame_uncertainty_heatmap.png",
            "confidence_map": "/results/full_frame_tiled_latest/full_frame_confidence_map.png",
            "adaptive_roi_mask": "/results/full_frame_tiled_latest/full_frame_adaptive_roi_mask.png",
            "metrics_csv": "/results/full_frame_tiled_latest/cloudflowx_full_frame_tiled_metrics.csv",
            "summary_json": "/results/full_frame_tiled_latest/cloudflowx_full_frame_tiled_summary.json",
        },
        "metadata": {
            "frame_t0": meta_t0,
            "frame_tmid": meta_tmid,
            "frame_t1": meta_t1,
        },
    }

    summary_json = OUTPUT_DIR / "cloudflowx_full_frame_tiled_summary.json"
    with summary_json.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, allow_nan=True)

    print("Saving HDF5 export...")
    hdf5_path = OUTPUT_DIR / "cloudflowx_full_frame_tiled_validation.h5"

    export_arrays = {
        "ground_truth_tmid_normalized": tmid_norm,
        "linear_interpolation_normalized": linear_mid,
        "optical_flow_interpolation_normalized": optical_mid,
        "uncertainty_normalized": uncertainty_norm,
        "confidence": confidence,
        "adaptive_roi_mask": adaptive_roi_mask.astype(np.float32),
    }

    export_metadata = {
        "normalization_low_kelvin": float(low),
        "normalization_high_kelvin": float(high),
        "best_method": best_method,
        "valid_pixel_percentage": float(valid_percentage),
    }

    export_hdf5(hdf5_path, export_arrays, export_metadata)

    print("Saving NetCDF export...")
    netcdf_path = OUTPUT_DIR / "cloudflowx_full_frame_tiled_validation.nc"
    netcdf_saved = export_netcdf(netcdf_path, export_arrays, export_metadata)

    if not netcdf_saved:
        print("NetCDF export was skipped, but HDF5/CSV/JSON/PNG outputs were saved.")

    print("Copying dashboard preview files...")
    copy_dashboard_files(OUTPUT_DIR, DASHBOARD_DIR)

    print("\nFull-frame tiled processing completed.")
    print(f"Output folder: {OUTPUT_DIR}")
    print(f"Dashboard folder: {DASHBOARD_DIR}")
    print(f"Elapsed time: {elapsed_seconds:.2f} seconds")


if __name__ == "__main__":
    main()
