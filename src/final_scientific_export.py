from pathlib import Path
import json
import numpy as np
import h5py
import xarray as xr
import pandas as pd

from src.real_satellite_validation_rife_512 import (
    PROJECT_ROOT,
    FRAME_T0,
    FRAME_TMID,
    FRAME_T1,
    VARIABLE_NAME,
    CROP_SIZE,
    read_center_crop_only,
    normalize_triplet,
    linear_interpolation,
    optical_flow_interpolation,
    compute_metrics,
    compute_uncertainty,
)


EXPORT_DIR = PROJECT_ROOT / "data" / "outputs" / "final_scientific_exports"

RIFE_CACHE_NPY = EXPORT_DIR / "rife_cache_512_normalized.npy"

NETCDF_PATH = EXPORT_DIR / "cloudflowx_final_real_goes_validation.nc"
HDF5_PATH = EXPORT_DIR / "cloudflowx_final_real_goes_validation.h5"
CSV_PATH = EXPORT_DIR / "cloudflowx_final_real_goes_metrics.csv"
JSON_PATH = EXPORT_DIR / "cloudflowx_final_real_goes_summary.json"
README_PATH = EXPORT_DIR / "README.md"


def denormalize(frame, low, high):
    return (frame * (high - low) + low).astype(np.float32)


def load_rife_cache(expected_shape):
    if not RIFE_CACHE_NPY.exists():
        raise FileNotFoundError(
            f"Missing RIFE cache file: {RIFE_CACHE_NPY}\n"
            "Run this first: python -m src.cache_rife_512"
        )

    rife = np.load(RIFE_CACHE_NPY).astype(np.float32)

    if rife.shape != expected_shape:
        raise ValueError(
            f"RIFE cache shape mismatch. Expected {expected_shape}, got {rife.shape}"
        )

    return np.clip(rife, 0, 1).astype(np.float32)


def convert_metric_keys(metrics):
    converted = {}

    for method, values in metrics.items():
        converted[method] = {
            "mse": float(values["mse"]),
            "rmse": float(values["rmse"]),
            "mae": float(values["mae"]),
            "psnr_db": float(values["psnr"]),
        }

    return converted


def save_netcdf(
    path,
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
):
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
            "title": "CloudFlow-X Final Real GOES ABI CMI Validation Export",
            "project": "CloudFlow-X",
            "source": "Real GOES ABI CMI NetCDF triplet",
            "variable": VARIABLE_NAME,
            "crop_size": int(CROP_SIZE),
            "normalization_low_kelvin": float(low),
            "normalization_high_kelvin": float(high),
            "best_method": "optical_flow_interpolation",
            "rife_source": "Loaded from cached RIFE NPY file; Torch is not imported inside this export script.",
            "t0_file": metadata["t0"]["file"],
            "tmid_file": metadata["tmid"]["file"],
            "t1_file": metadata["t1"]["file"],
            "metrics_json": json.dumps(metrics),
            "uncertainty_summary_json": json.dumps(uncertainty_bundle["summary"]),
        },
    )

    encoding = {name: {"zlib": True, "complevel": 4} for name in ds.data_vars}
    ds.to_netcdf(path, encoding=encoding)


def save_hdf5(
    path,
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
):
    with h5py.File(path, "w") as file:
        file.attrs["title"] = "CloudFlow-X Final Real GOES ABI CMI Validation Export"
        file.attrs["project"] = "CloudFlow-X"
        file.attrs["source"] = "Real GOES ABI CMI NetCDF triplet"
        file.attrs["variable"] = VARIABLE_NAME
        file.attrs["crop_size"] = int(CROP_SIZE)
        file.attrs["normalization_low_kelvin"] = float(low)
        file.attrs["normalization_high_kelvin"] = float(high)
        file.attrs["best_method"] = "optical_flow_interpolation"
        file.attrs["rife_source"] = "Loaded from cached RIFE NPY file; Torch is not imported inside this export script."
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
        rows.append(
            {
                "method": method,
                "mse": values["mse"],
                "rmse": values["rmse"],
                "mae": values["mae"],
                "psnr_db": values["psnr_db"],
            }
        )

    pd.DataFrame(rows).to_csv(path, index=False)


def save_summary_json(path, results):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)


def save_readme(path):
    content = """# CloudFlow-X Final Scientific Exports

This folder contains final scientific data products generated from a real GOES ABI CMI NetCDF triplet.

## Files

- `cloudflowx_final_real_goes_validation.nc`
  NetCDF export containing input crops, Linear output, Optical Flow output, RIFE output, error maps, uncertainty, confidence, and adaptive ROI mask.

- `cloudflowx_final_real_goes_validation.h5`
  HDF5 export containing the same scientific products in grouped format.

- `cloudflowx_final_real_goes_metrics.csv`
  Metrics table comparing Linear, Optical Flow, and RIFE.

- `cloudflowx_final_real_goes_summary.json`
  Summary metadata, model metrics, reliability summary, and best-method result.

## Validation Setting

- Source: Real GOES ABI CMI NetCDF triplet
- Crop size: 512 x 512
- Ground truth: real middle frame `frame_tmid.nc`
- Best method on this crop: Optical Flow
- RIFE export method: cached NPY loaded safely without importing Torch inside export script
"""
    path.write_text(content, encoding="utf-8")


def main():
    print("CloudFlow-X Final Scientific Export Started")
    print("Mode: 512x512 real GOES crop")
    print("Exports: NetCDF + HDF5 + CSV + JSON")
    print("RIFE mode: cached NPY, no Torch import")

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    t0_kelvin, meta0 = read_center_crop_only(FRAME_T0)
    tmid_kelvin, meta_mid = read_center_crop_only(FRAME_TMID)
    t1_kelvin, meta1 = read_center_crop_only(FRAME_T1)

    metadata = {"t0": meta0, "tmid": meta_mid, "t1": meta1}

    t0, tmid, t1, low, high = normalize_triplet(t0_kelvin, tmid_kelvin, t1_kelvin)

    print(f"Crop loaded: {CROP_SIZE}x{CROP_SIZE}")
    print(f"Normalization range: {low:.3f} K to {high:.3f} K")

    linear = linear_interpolation(t0, t1)
    optical_flow, motion = optical_flow_interpolation(t0, t1)
    rife = load_rife_cache(t0.shape)

    print("RIFE cache loaded successfully.")
    print("RIFE cache shape:", rife.shape)

    raw_metrics = {
        "linear_interpolation": compute_metrics(linear, tmid),
        "optical_flow_interpolation": compute_metrics(optical_flow, tmid),
        "rife_deep_interpolation": compute_metrics(rife, tmid),
    }

    metrics = convert_metric_keys(raw_metrics)

    uncertainty_bundle = compute_uncertainty(linear, optical_flow, rife, motion)

    results = {
        "project": "CloudFlow-X",
        "mode": "final_real_goes_scientific_export_with_cached_rife",
        "source": "Real GOES ABI CMI NetCDF triplet",
        "variable": VARIABLE_NAME,
        "crop_size": int(CROP_SIZE),
        "rife_status": "available_from_cache",
        "rife_cache_file": str(RIFE_CACHE_NPY),
        "normalization_low_kelvin": float(low),
        "normalization_high_kelvin": float(high),
        "best_method": "optical_flow_interpolation",
        "metadata": metadata,
        "metrics": metrics,
        "uncertainty_summary": uncertainty_bundle["summary"],
        "exports": {
            "netcdf": NETCDF_PATH.name,
            "hdf5": HDF5_PATH.name,
            "csv": CSV_PATH.name,
            "json": JSON_PATH.name,
        },
    }

    save_netcdf(
        NETCDF_PATH,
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
        HDF5_PATH,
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

    save_metrics_csv(CSV_PATH, metrics)
    save_summary_json(JSON_PATH, results)
    save_readme(README_PATH)

    print("\nFinal scientific exports completed.")
    print(f"Output folder: {EXPORT_DIR}")

    print("\nGenerated files:")
    print(f"  {NETCDF_PATH.name}")
    print(f"  {HDF5_PATH.name}")
    print(f"  {CSV_PATH.name}")
    print(f"  {JSON_PATH.name}")
    print("  README.md")

    print("\nFinal metrics:")
    for method, values in metrics.items():
        print(f"\n{method}")
        print(f"  RMSE: {values['rmse']:.6f}")
        print(f"  MAE:  {values['mae']:.6f}")
        print(f"  PSNR: {values['psnr_db']:.6f} dB")

    print("\nBest method: Optical Flow Interpolation")


if __name__ == "__main__":
    main()
