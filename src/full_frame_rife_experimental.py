from pathlib import Path
import sys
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
OUTPUT_DIR = PROJECT_ROOT / "data" / "outputs" / "full_frame_rife_experimental"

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
    out = np.nan_to_num(out, nan=0.0)
    return out.astype(np.float32)


def save_gray_png(arr, path):
    img = (np.clip(arr, 0.0, 1.0) * 255).astype(np.uint8)
    cv2.imwrite(str(path), img)


def main():
    print("CloudFlow-X Full-Frame RIFE Experimental Test")
    print("Mode: SAFE TEST - 1 tile only")
    print(f"Tile size: {TILE_SIZE}x{TILE_SIZE}")
    print("Using existing working src.rife_inference.rife_interpolation loader")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading full-frame files...")
    t0 = read_goes_cmi(FRAME_T0)
    tmid = read_goes_cmi(FRAME_TMID)
    t1 = read_goes_cmi(FRAME_T1)

    h, w = t0.shape
    print(f"Full frame shape: {h}x{w}")

    low = float(np.nanmin([np.nanmin(t0), np.nanmin(tmid), np.nanmin(t1)]))
    high = float(np.nanmax([np.nanmax(t0), np.nanmax(tmid), np.nanmax(t1)]))
    print(f"Normalization range: {low:.3f} K to {high:.3f} K")

    y0 = h // 2 - TILE_SIZE // 2
    x0 = w // 2 - TILE_SIZE // 2
    y1 = y0 + TILE_SIZE
    x1 = x0 + TILE_SIZE

    print(f"Selected center tile: y={y0}:{y1}, x={x0}:{x1}")

    tile_t0 = normalize(t0[y0:y1, x0:x1], low, high)
    tile_tmid = normalize(tmid[y0:y1, x0:x1], low, high)
    tile_t1 = normalize(t1[y0:y1, x0:x1], low, high)

    save_gray_png(tile_t0, OUTPUT_DIR / "test_tile_input_t0.png")
    save_gray_png(tile_tmid, OUTPUT_DIR / "test_tile_ground_truth_tmid.png")
    save_gray_png(tile_t1, OUTPUT_DIR / "test_tile_input_t1.png")

    if torch.cuda.is_available():
        print(f"\nGPU: {torch.cuda.get_device_name(0)}")
        print(f"Before RIFE memory allocated: {torch.cuda.memory_allocated() / 1024**2:.2f} MB")
        print(f"Before RIFE memory reserved: {torch.cuda.memory_reserved() / 1024**2:.2f} MB")
    else:
        print("\nCUDA not available. Running on CPU may be slow.")

    print("\nRunning RIFE on one tile...")
    start = time.time()

    rife = rife_interpolation(tile_t0, tile_t1)
    rife = np.asarray(rife, dtype=np.float32)

    if rife.ndim == 3:
        rife = np.squeeze(rife)

    if rife.shape != tile_t0.shape:
        rife = cv2.resize(rife, (tile_t0.shape[1], tile_t0.shape[0]))

    rife = np.clip(rife, 0.0, 1.0).astype(np.float32)

    elapsed = time.time() - start

    save_gray_png(rife, OUTPUT_DIR / "test_tile_rife_output.png")

    diff = rife - tile_tmid
    mse = float(np.mean(diff ** 2))
    rmse = float(np.sqrt(mse))
    mae = float(np.mean(np.abs(diff)))
    psnr = float(10.0 * np.log10(1.0 / mse)) if mse > 0 else float("inf")

    print("\nRIFE 1-tile test completed.")
    print(f"Elapsed time: {elapsed:.2f} seconds")
    print(f"MSE: {mse}")
    print(f"RMSE: {rmse}")
    print(f"MAE: {mae}")
    print(f"PSNR: {psnr} dB")

    if torch.cuda.is_available():
        print(f"After RIFE memory allocated: {torch.cuda.memory_allocated() / 1024**2:.2f} MB")
        print(f"After RIFE memory reserved: {torch.cuda.memory_reserved() / 1024**2:.2f} MB")
        torch.cuda.empty_cache()
        print("CUDA cache cleared.")

    print(f"\nOutput folder: {OUTPUT_DIR}")
    print("Generated:")
    print("test_tile_input_t0.png")
    print("test_tile_ground_truth_tmid.png")
    print("test_tile_input_t1.png")
    print("test_tile_rife_output.png")


if __name__ == "__main__":
    main()
