from pathlib import Path

import cv2
import numpy as np

from src.data_io import create_demo_netcdf, read_netcdf_variable
from src.utils import save_gray_image, save_json, ensure_dir


def replace_invalid_values(frame, fill_value=None):
    """
    Replace invalid satellite values with NaN.

    Satellite files may contain fill values like -9999, 65535, etc.
    """
    frame = np.asarray(frame, dtype=np.float32).copy()

    if fill_value is not None:
        frame[frame == fill_value] = np.nan

    frame[~np.isfinite(frame)] = np.nan

    return frame


def fill_missing_values(frame):
    """
    Fill NaN values using the median of valid pixels.
    """
    frame = np.asarray(frame, dtype=np.float32).copy()

    valid_mask = np.isfinite(frame)

    if not np.any(valid_mask):
        return np.zeros_like(frame, dtype=np.float32), valid_mask

    median_value = np.nanmedian(frame)
    frame[~valid_mask] = median_value

    return frame, valid_mask


def clip_extreme_values(frame, lower_percentile=1, upper_percentile=99):
    """
    Clip extreme values to reduce noise/outliers.

    This keeps the image stable for model input and visualization.
    """
    frame = np.asarray(frame, dtype=np.float32)

    low = np.percentile(frame, lower_percentile)
    high = np.percentile(frame, upper_percentile)

    if high <= low:
        return frame

    return np.clip(frame, low, high)


def normalize_for_model(frame):
    """
    Normalize frame to 0 to 1 range for ML model input.
    """
    frame = np.asarray(frame, dtype=np.float32)

    min_value = float(np.min(frame))
    max_value = float(np.max(frame))

    if max_value == min_value:
        return np.zeros_like(frame, dtype=np.float32)

    normalized = (frame - min_value) / (max_value - min_value)
    return normalized.astype(np.float32)


def resize_frame(frame, target_size=None):
    """
    Resize frame if target_size is given.

    target_size format: (height, width)
    """
    frame = np.asarray(frame, dtype=np.float32)

    if target_size is None:
        return frame

    target_height, target_width = target_size

    resized = cv2.resize(
        frame,
        (target_width, target_height),
        interpolation=cv2.INTER_AREA,
    )

    return resized.astype(np.float32)


def prepare_single_frame(frame, target_size=None, fill_value=None):
    """
    Full preprocessing for one satellite frame.

    Returns:
    - cleaned_frame: scientific-like cleaned frame
    - normalized_frame: 0 to 1 model input frame
    - valid_mask: original valid pixel mask
    - stats: preprocessing summary
    """
    raw_frame = np.asarray(frame, dtype=np.float32)

    invalid_handled = replace_invalid_values(raw_frame, fill_value=fill_value)
    filled_frame, valid_mask = fill_missing_values(invalid_handled)
    clipped_frame = clip_extreme_values(filled_frame)
    resized_frame = resize_frame(clipped_frame, target_size=target_size)
    normalized_frame = normalize_for_model(resized_frame)

    stats = {
        "original_shape": list(raw_frame.shape),
        "processed_shape": list(normalized_frame.shape),
        "raw_min": float(np.nanmin(raw_frame)),
        "raw_max": float(np.nanmax(raw_frame)),
        "raw_mean": float(np.nanmean(raw_frame)),
        "processed_min": float(np.min(resized_frame)),
        "processed_max": float(np.max(resized_frame)),
        "processed_mean": float(np.mean(resized_frame)),
        "normalized_min": float(np.min(normalized_frame)),
        "normalized_max": float(np.max(normalized_frame)),
        "valid_pixel_percentage": float(np.mean(valid_mask) * 100.0),
    }

    return resized_frame, normalized_frame, valid_mask, stats


def prepare_frame_pair(frame0, frame1, target_size=None):
    """
    Preprocess two frames together and ensure both are model-ready.
    """
    cleaned0, norm0, mask0, stats0 = prepare_single_frame(frame0, target_size=target_size)
    cleaned1, norm1, mask1, stats1 = prepare_single_frame(frame1, target_size=target_size)

    if norm0.shape != norm1.shape:
        raise ValueError(f"Frame shape mismatch: {norm0.shape} vs {norm1.shape}")

    combined_valid_mask = mask0 & mask1

    return {
        "cleaned_frame0": cleaned0,
        "cleaned_frame1": cleaned1,
        "normalized_frame0": norm0,
        "normalized_frame1": norm1,
        "valid_mask": combined_valid_mask,
        "stats_frame0": stats0,
        "stats_frame1": stats1,
    }


def demo_preprocessing():
    """
    Test M4 preprocessing using our demo NetCDF file.
    """
    print("CloudFlow-X M4 Preprocessing Demo Started")

    demo_path = Path("data/samples/demo_satellite_tir.nc")
    output_dir = Path("data/outputs")
    ensure_dir(output_dir)

    if not demo_path.exists():
        create_demo_netcdf(demo_path)

    raw_frame, metadata = read_netcdf_variable(demo_path)

    cleaned_frame, normalized_frame, valid_mask, stats = prepare_single_frame(
        raw_frame,
        target_size=(128, 128),
    )

    save_gray_image(raw_frame, output_dir / "m4_raw_tir_preview.png")
    save_gray_image(cleaned_frame, output_dir / "m4_cleaned_tir_preview.png")
    save_gray_image(normalized_frame, output_dir / "m4_normalized_model_input.png")
    save_json(
        {
            "metadata": metadata,
            "preprocessing_stats": stats,
        },
        output_dir / "m4_preprocessing_summary.json",
    )

    print("\nM4 Preprocessing Summary")
    print("-" * 50)
    for key, value in stats.items():
        print(f"{key}: {value}")

    print("\nSaved outputs:")
    print(output_dir / "m4_raw_tir_preview.png")
    print(output_dir / "m4_cleaned_tir_preview.png")
    print(output_dir / "m4_normalized_model_input.png")
    print(output_dir / "m4_preprocessing_summary.json")
    print("\nCloudFlow-X M4 Preprocessing Demo Completed Successfully")


if __name__ == "__main__":
    demo_preprocessing()