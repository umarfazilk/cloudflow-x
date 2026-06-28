from pathlib import Path
import sys
import csv
import time

import cv2
import h5py
import numpy as np
import torch


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.rife_inference import rife_interpolation


INPUT_DIR = PROJECT_ROOT / "data" / "raw" / "uploaded_triplets" / "latest"
OUTPUT_DIR = PROJECT_ROOT / "data" / "outputs" / "full_frame_rife_experimental_4tiles"

FRAME_T0 = INPUT_DIR / "frame_t0.nc"
FRAME_TMID = INPUT_DIR / "frame_tmid.nc"
FRAME_T1 = INPUT_DIR / "frame_t1.nc"

TILE_SIZE = 512


def read_goes_cmi(file_path):
    with h5py.File(file_path, "r") as h5:
        if "CMI" not in h5:
            raise KeyError(f"CMI not found in {file_path}")

        ds = h5["CMI"]
        raw = ds[()]

        scale_factor = float(np.array(ds.attrs.get("scale_factor", 1.0)).ravel()[0])
        add_offset = float(np.array(ds.attrs.get("add_offset", 0.0)).ravel()[0])
        fill_value = ds.attrs.get("_FillValue", None)

        if str(ds.attrs.get("_Unsigned", "")).lower() == "true" and raw.dtype == np.int16:
            data = raw.view(np.uint16).astype(np.float32)
        else:
            data = raw.astype(np.float32)

        data = data * scale_factor + add_offset

        if fill_value is not None:
            try:
                data[raw == fill_value] = np.nan
            except Exception:
                pass

        data[(data < 100.0) | (data > 400.0)] = np.nan
        return data.astype(np.float32)


def normalize(arr, low, high):
    out = (arr - low) / (high - low)
    out = np.clip(out, 0.0, 1.0)
    return out.astype(np.float32)


def safe_for_rife(arr):
    return np.nan_to_num(arr, nan=0.0).astype(np.float32)


def save_gray_png(arr, path):
    img = np.nan_to_num(arr, nan=0.0)
    img = (np.clip(img, 0.0, 1.0) * 255).astype(np.uint8)
    cv2.imwrite(str(path), img)


def save_heatmap_png(arr, path):
    arr = np.asarray(arr, dtype=np.float32)
    finite = np.isfinite(arr)

    if np.count_nonzero(finite) == 0:
        norm = np.zeros(arr.shape, dtype=np.float32)
    else:
        high = float(np.nanpercentile(arr[finite], 99.0))
        if not np.isfinite(high) or high <= 0:
            high = float(np.nanmax(arr[finite]))
        if not np.isfinite(high) or high <= 0:
            high = 1.0

        norm = np.clip(arr / high, 0.0, 1.0)
        norm[~finite] = 0.0

    img = (norm * 255).astype(np.uint8)
    colored = cv2.applyColorMap(img, cv2.COLORMAP_JET)
    cv2.imwrite(str(path), colored)


def clamp_start(value, max_length):
    value = int(value)
    return max(0, min(value, max_length - TILE_SIZE))


def compute_metrics(pred, truth, valid_mask):
    mask = valid_mask & np.isfinite(pred) & np.isfinite(truth)

    if np.count_nonzero(mask) == 0:
        return {
            "mse": None,
            "rmse": None,
            "mae": None,
            "psnr_db": None,
            "valid_percentage": 0.0,
        }

    diff = pred[mask] - truth[mask]

    mse = float(np.mean(diff ** 2))
    rmse = float(np.sqrt(mse))
    mae = float(np.mean(np.abs(diff)))
    psnr = float(10.0 * np.log10(1.0 / mse)) if mse > 0 else float("inf")
    valid_percentage = float(100.0 * np.count_nonzero(mask) / mask.size)

    return {
        "mse": mse,
        "rmse": rmse,
        "mae": mae,
        "psnr_db": psnr,
        "valid_percentage": valid_percentage,
    }


def main():
    print("CloudFlow-X Full-Frame RIFE Experimental Test")
    print("Mode: SAFE TEST - 4 tiles only")
    print(f"Tile size: {TILE_SIZE}x{TILE_SIZE}")
    print("Using existing working src.rife_inference.rife_interpolation loader")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading full-frame files...")
    t0 = read_goes_cmi(FRAME_T0)
    tmid = read_goes_cmi(FRAME_TMID)
    t1 = read_goes_cmi(FRAME_T1)

    height, width = t0.shape
    print(f"Full frame shape: {height}x{width}")

    low = float(np.nanmin([np.nanmin(t0), np.nanmin(tmid), np.nanmin(t1)]))
    high = float(np.nanmax([np.nanmax(t0), np.nanmax(tmid), np.nanmax(t1)]))
    print(f"Normalization range: {low:.3f} K to {high:.3f} K")

    tile_specs = [
        ("north_west_region", clamp_start(height * 0.30 - TILE_SIZE / 2, height), clamp_start(width * 0.30 - TILE_SIZE / 2, width)),
        ("north_east_region", clamp_start(height * 0.30 - TILE_SIZE / 2, height), clamp_start(width * 0.70 - TILE_SIZE / 2, width)),
        ("center_region", clamp_start(height * 0.50 - TILE_SIZE / 2, height), clamp_start(width * 0.50 - TILE_SIZE / 2, width)),
        ("south_east_region", clamp_start(height * 0.70 - TILE_SIZE / 2, height), clamp_start(width * 0.70 - TILE_SIZE / 2, width)),
    ]

    if torch.cuda.is_available():
        print(f"\nGPU: {torch.cuda.get_device_name(0)}")

    rows = []
    total_start = time.time()

    for idx, (name, y0, x0) in enumerate(tile_specs, start=1):
        y1 = y0 + TILE_SIZE
        x1 = x0 + TILE_SIZE

        print("\n" + "-" * 70)
        print(f"Tile {idx}/4: {name}")
        print(f"Location: y={y0}:{y1}, x={x0}:{x1}")

        tile_t0_raw = t0[y0:y1, x0:x1]
        tile_tmid_raw = tmid[y0:y1, x0:x1]
        tile_t1_raw = t1[y0:y1, x0:x1]

        valid_mask = (
            np.isfinite(tile_t0_raw)
            & np.isfinite(tile_tmid_raw)
            & np.isfinite(tile_t1_raw)
        )

        valid_percentage = float(100.0 * np.count_nonzero(valid_mask) / valid_mask.size)
        print(f"Valid pixels: {valid_percentage:.2f}%")

        tile_t0 = normalize(tile_t0_raw, low, high)
        tile_tmid = normalize(tile_tmid_raw, low, high)
        tile_t1 = normalize(tile_t1_raw, low, high)

        save_gray_png(tile_t0, OUTPUT_DIR / f"{idx}_{name}_input_t0.png")
        save_gray_png(tile_tmid, OUTPUT_DIR / f"{idx}_{name}_ground_truth_tmid.png")
        save_gray_png(tile_t1, OUTPUT_DIR / f"{idx}_{name}_input_t1.png")

        if torch.cuda.is_available():
            print(f"Before tile memory allocated: {torch.cuda.memory_allocated() / 1024**2:.2f} MB")
            print(f"Before tile memory reserved: {torch.cuda.memory_reserved() / 1024**2:.2f} MB")

        print("Running RIFE...")
        start = time.time()

        rife = rife_interpolation(safe_for_rife(tile_t0), safe_for_rife(tile_t1))
        rife = np.asarray(rife, dtype=np.float32)

        if rife.ndim == 3:
            rife = np.squeeze(rife)

        if rife.shape != tile_t0.shape:
            rife = cv2.resize(rife, (tile_t0.shape[1], tile_t0.shape[0]))

        rife = np.clip(rife, 0.0, 1.0).astype(np.float32)

        elapsed = time.time() - start

        save_gray_png(rife, OUTPUT_DIR / f"{idx}_{name}_rife_output.png")
        save_heatmap_png(np.abs(rife - tile_tmid), OUTPUT_DIR / f"{idx}_{name}_rife_error_heatmap.png")

        metrics = compute_metrics(rife, tile_tmid, valid_mask)

        print(f"Tile elapsed time: {elapsed:.2f} seconds")
        print(f"MSE: {metrics['mse']}")
        print(f"RMSE: {metrics['rmse']}")
        print(f"MAE: {metrics['mae']}")
        print(f"PSNR: {metrics['psnr_db']} dB")

        rows.append({
            "tile": idx,
            "name": name,
            "y0": y0,
            "x0": x0,
            "valid_percentage": metrics["valid_percentage"],
            "elapsed_seconds": elapsed,
            "mse": metrics["mse"],
            "rmse": metrics["rmse"],
            "mae": metrics["mae"],
            "psnr_db": metrics["psnr_db"],
        })

        if torch.cuda.is_available():
            print(f"After tile memory allocated: {torch.cuda.memory_allocated() / 1024**2:.2f} MB")
            print(f"After tile memory reserved: {torch.cuda.memory_reserved() / 1024**2:.2f} MB")
            torch.cuda.empty_cache()
            print("CUDA cache cleared.")

    total_elapsed = time.time() - total_start

    csv_path = OUTPUT_DIR / "rife_4tile_metrics.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        fieldnames = ["tile", "name", "y0", "x0", "valid_percentage", "elapsed_seconds", "mse", "rmse", "mae", "psnr_db"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    valid_psnr = [r["psnr_db"] for r in rows if r["psnr_db"] is not None and np.isfinite(r["psnr_db"])]
    valid_mse = [r["mse"] for r in rows if r["mse"] is not None and np.isfinite(r["mse"])]

    print("\n" + "=" * 70)
    print("4-tile RIFE experiment completed.")
    print(f"Total elapsed time: {total_elapsed:.2f} seconds")
    print(f"Output folder: {OUTPUT_DIR}")
    print(f"Metrics CSV: {csv_path}")

    if valid_psnr:
        print(f"Average PSNR: {float(np.mean(valid_psnr)):.3f} dB")
        print(f"Best PSNR: {float(np.max(valid_psnr)):.3f} dB")
        print(f"Worst PSNR: {float(np.min(valid_psnr)):.3f} dB")

    if valid_mse:
        print(f"Average MSE: {float(np.mean(valid_mse)):.8f}")

    print("\nGenerated PNGs for each tile:")
    print("input_t0, ground_truth_tmid, input_t1, rife_output, rife_error_heatmap")


if __name__ == "__main__":
    main()
