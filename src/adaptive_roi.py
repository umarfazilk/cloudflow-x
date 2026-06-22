from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_opening, find_objects, label


def normalize_map(map_array):
    """
    Normalize a 2D map to range 0 to 1.
    """
    map_array = np.asarray(map_array, dtype=np.float32)

    min_value = float(np.nanmin(map_array))
    max_value = float(np.nanmax(map_array))

    if max_value == min_value:
        return np.zeros_like(map_array, dtype=np.float32)

    normalized = (map_array - min_value) / (max_value - min_value)
    return normalized.astype(np.float32)


def compute_priority_map(
    uncertainty_heatmap,
    motion_uncertainty,
    edge_uncertainty,
    temporal_change_uncertainty,
    weights=None,
):
    """
    Compute adaptive priority map.

    High value means:
    - high uncertainty
    - strong motion
    - complex cloud edges
    - strong temporal change

    This map tells which regions need more attention.
    """
    if weights is None:
        weights = {
            "uncertainty": 0.45,
            "motion": 0.25,
            "edge": 0.15,
            "temporal_change": 0.15,
        }

    uncertainty_heatmap = normalize_map(uncertainty_heatmap)
    motion_uncertainty = normalize_map(motion_uncertainty)
    edge_uncertainty = normalize_map(edge_uncertainty)
    temporal_change_uncertainty = normalize_map(temporal_change_uncertainty)

    priority_map = (
        weights["uncertainty"] * uncertainty_heatmap
        + weights["motion"] * motion_uncertainty
        + weights["edge"] * edge_uncertainty
        + weights["temporal_change"] * temporal_change_uncertainty
    )

    return normalize_map(priority_map)


def create_roi_mask(priority_map, threshold=0.65):
    """
    Create binary ROI mask from priority map.

    Pixels above threshold are considered high-priority adaptive regions.
    """
    priority_map = normalize_map(priority_map)

    roi_mask = priority_map >= threshold

    return roi_mask.astype(np.float32)


def clean_roi_mask(roi_mask):
    """
    Clean small holes/noise in ROI mask.

    This makes the final ROI regions easier to interpret.
    """
    roi_mask = np.asarray(roi_mask, dtype=bool)

    cleaned = binary_opening(roi_mask, structure=np.ones((3, 3)))
    cleaned = binary_closing(cleaned, structure=np.ones((5, 5)))

    return cleaned.astype(np.float32)


def extract_roi_regions(
    roi_mask,
    priority_map,
    min_area_pixels=20,
    max_regions=10,
):
    """
    Extract connected high-priority regions.

    Returns bounding boxes and region statistics.
    """
    roi_mask = np.asarray(roi_mask, dtype=bool)
    priority_map = np.asarray(priority_map, dtype=np.float32)

    labeled_map, number_of_regions = label(roi_mask)
    slices = find_objects(labeled_map)

    regions = []

    for region_id, region_slice in enumerate(slices, start=1):
        if region_slice is None:
            continue

        y_slice, x_slice = region_slice

        region_mask = labeled_map[region_slice] == region_id
        area_pixels = int(np.sum(region_mask))

        if area_pixels < min_area_pixels:
            continue

        y_min = int(y_slice.start)
        y_max = int(y_slice.stop - 1)
        x_min = int(x_slice.start)
        x_max = int(x_slice.stop - 1)

        region_priority_values = priority_map[region_slice][region_mask]

        region = {
            "region_id": int(region_id),
            "area_pixels": area_pixels,
            "bbox": {
                "x_min": x_min,
                "y_min": y_min,
                "x_max": x_max,
                "y_max": y_max,
            },
            "mean_priority": float(np.mean(region_priority_values)),
            "max_priority": float(np.max(region_priority_values)),
        }

        regions.append(region)

    regions = sorted(
        regions,
        key=lambda item: item["mean_priority"],
        reverse=True,
    )

    return regions[:max_regions]


def summarize_adaptive_roi(priority_map, roi_mask, roi_regions):
    """
    Create summary statistics for dashboard/report.
    """
    priority_map = np.asarray(priority_map, dtype=np.float32)
    roi_mask = np.asarray(roi_mask, dtype=np.float32)

    roi_area_percentage = float(np.mean(roi_mask > 0.5) * 100.0)

    summary = {
        "priority_min": float(np.min(priority_map)),
        "priority_max": float(np.max(priority_map)),
        "priority_mean": float(np.mean(priority_map)),
        "roi_area_percentage": roi_area_percentage,
        "high_priority_region_count": int(len(roi_regions)),
        "top_regions": roi_regions,
    }

    return summary


def save_roi_overlay(base_frame, roi_mask, output_path):
    """
    Save a visual overlay showing high-priority ROI on top of the generated frame.

    Base frame is shown in grayscale.
    ROI areas are highlighted.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    base_frame = normalize_map(base_frame)
    roi_mask = np.asarray(roi_mask, dtype=np.float32) > 0.5

    base_uint8 = (base_frame * 255.0).clip(0, 255).astype(np.uint8)

    rgb = np.stack(
        [base_uint8, base_uint8, base_uint8],
        axis=-1,
    )

    rgb[roi_mask, 0] = 255
    rgb[roi_mask, 1] = (rgb[roi_mask, 1] * 0.35).astype(np.uint8)
    rgb[roi_mask, 2] = (rgb[roi_mask, 2] * 0.35).astype(np.uint8)

    image = Image.fromarray(rgb)
    image.save(output_path)


def compute_adaptive_roi_bundle(
    uncertainty_heatmap,
    motion_uncertainty,
    edge_uncertainty,
    temporal_change_uncertainty,
    threshold=0.65,
):
    """
    Compute adaptive disaster/high-motion ROI bundle.

    Returns:
    - priority_map
    - roi_mask
    - roi_regions
    - adaptive_roi_summary
    """
    priority_map = compute_priority_map(
        uncertainty_heatmap=uncertainty_heatmap,
        motion_uncertainty=motion_uncertainty,
        edge_uncertainty=edge_uncertainty,
        temporal_change_uncertainty=temporal_change_uncertainty,
    )

    raw_roi_mask = create_roi_mask(
        priority_map=priority_map,
        threshold=threshold,
    )

    cleaned_roi_mask = clean_roi_mask(raw_roi_mask)

    roi_regions = extract_roi_regions(
        roi_mask=cleaned_roi_mask,
        priority_map=priority_map,
        min_area_pixels=20,
        max_regions=10,
    )

    adaptive_roi_summary = summarize_adaptive_roi(
        priority_map=priority_map,
        roi_mask=cleaned_roi_mask,
        roi_regions=roi_regions,
    )

    return {
        "priority_map": priority_map,
        "roi_mask": cleaned_roi_mask,
        "roi_regions": roi_regions,
        "adaptive_roi_summary": adaptive_roi_summary,
    }