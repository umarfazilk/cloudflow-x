from pathlib import Path
import json
import numpy as np
import cv2

from src.real_satellite_validation_rife_512 import (
    FRAME_T0,
    FRAME_TMID,
    FRAME_T1,
    VARIABLE_NAME,
    CROP_SIZE,
    read_center_crop_only,
    normalize_triplet,
    compute_metrics,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

EXPORT_DIR = PROJECT_ROOT / "data" / "outputs" / "final_scientific_exports"

RIFE_CACHE_NPY = EXPORT_DIR / "rife_cache_512_normalized.npy"
RIFE_CACHE_JSON = EXPORT_DIR / "rife_cache_512_metrics.json"


def main():
    print("CloudFlow-X RIFE 512 Cache Generation")
    print("Mode: 512x512 real GOES crop")
    print("Goal: Save RIFE output as .npy for final NetCDF/HDF5 export")

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading real GOES crops...")
    t0_kelvin, meta0 = read_center_crop_only(FRAME_T0)
    tmid_kelvin, meta_mid = read_center_crop_only(FRAME_TMID)
    t1_kelvin, meta1 = read_center_crop_only(FRAME_T1)

    print("Crops loaded safely")
    print("Crop shape:", t0_kelvin.shape)

    t0, tmid, t1, low, high = normalize_triplet(
        t0_kelvin,
        tmid_kelvin,
        t1_kelvin,
    )

    print(f"Normalization range: {low:.3f} K to {high:.3f} K")

    print("\nLoading RIFE and running inference...")
    from src.rife_inference import rife_interpolation

    rife = rife_interpolation(t0, t1)
    rife = np.asarray(rife, dtype=np.float32)

    if rife.ndim == 3:
        rife = np.squeeze(rife)

    if rife.shape != t0.shape:
        rife = cv2.resize(rife, (t0.shape[1], t0.shape[0]))

    rife = np.clip(rife, 0, 1).astype(np.float32)

    print("RIFE inference completed successfully.")
    print("RIFE output shape:", rife.shape)

    rife_metrics = compute_metrics(rife, tmid)

    np.save(RIFE_CACHE_NPY, rife)

    cache_info = {
        "project": "CloudFlow-X",
        "mode": "rife_cache_512",
        "source": "Real GOES ABI CMI NetCDF triplet",
        "variable": VARIABLE_NAME,
        "crop_size": CROP_SIZE,
        "rife_cache_file": RIFE_CACHE_NPY.name,
        "normalization_low_kelvin": low,
        "normalization_high_kelvin": high,
        "metadata": {
            "t0": meta0,
            "tmid": meta_mid,
            "t1": meta1,
        },
        "rife_metrics": rife_metrics,
    }

    with open(RIFE_CACHE_JSON, "w", encoding="utf-8") as file:
        json.dump(cache_info, file, indent=2)

    print("\nRIFE cache saved successfully.")
    print(f"NPY:  {RIFE_CACHE_NPY}")
    print(f"JSON: {RIFE_CACHE_JSON}")

    print("\nRIFE metrics:")
    print(f"  RMSE: {rife_metrics['rmse']:.6f}")
    print(f"  MAE:  {rife_metrics['mae']:.6f}")
    print(f"  PSNR: {rife_metrics['psnr']:.6f} dB")


if __name__ == "__main__":
    main()
