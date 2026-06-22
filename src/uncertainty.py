import numpy as np
from scipy.ndimage import sobel


def normalize_map(map_array):
    """
    Normalize any 2D map to 0 to 1.

    If all values are same, return zeros.
    """
    map_array = np.asarray(map_array, dtype=np.float32)

    min_value = float(np.nanmin(map_array))
    max_value = float(np.nanmax(map_array))

    if max_value == min_value:
        return np.zeros_like(map_array, dtype=np.float32)

    normalized = (map_array - min_value) / (max_value - min_value)
    return normalized.astype(np.float32)


def gradient_magnitude(frame):
    """
    Calculate Sobel gradient magnitude.

    High values usually mean strong cloud edges or sharp structures.
    """
    frame = np.asarray(frame, dtype=np.float32)

    grad_x = sobel(frame, axis=1)
    grad_y = sobel(frame, axis=0)

    return np.sqrt(grad_x ** 2 + grad_y ** 2).astype(np.float32)


def compute_model_disagreement(linear_mid, optical_flow_mid, rife_mid=None):
    """
    Compute disagreement between interpolation models.

    If models disagree strongly, the generated result may be uncertain.

    Inputs:
    - linear_mid
    - optical_flow_mid
    - rife_mid optional

    Output:
    - normalized disagreement map from 0 to 1
    """
    linear_mid = np.asarray(linear_mid, dtype=np.float32)
    optical_flow_mid = np.asarray(optical_flow_mid, dtype=np.float32)

    disagreement_maps = []

    disagreement_maps.append(np.abs(linear_mid - optical_flow_mid))

    if rife_mid is not None:
        rife_mid = np.asarray(rife_mid, dtype=np.float32)
        disagreement_maps.append(np.abs(linear_mid - rife_mid))
        disagreement_maps.append(np.abs(optical_flow_mid - rife_mid))

    disagreement = np.mean(disagreement_maps, axis=0)

    return normalize_map(disagreement)


def compute_motion_uncertainty(flow_vectors):
    """
    Compute uncertainty from optical-flow motion magnitude.

    High motion areas are more difficult to interpolate.
    """
    flow_vectors = np.asarray(flow_vectors, dtype=np.float32)

    motion_magnitude = np.sqrt(
        flow_vectors[..., 0] ** 2 + flow_vectors[..., 1] ** 2
    )

    return normalize_map(motion_magnitude)


def compute_edge_uncertainty(frame0, frame1):
    """
    Compute uncertainty from cloud edge complexity.

    Sharp cloud boundaries are harder to predict accurately.
    """
    frame0 = np.asarray(frame0, dtype=np.float32)
    frame1 = np.asarray(frame1, dtype=np.float32)

    edge0 = gradient_magnitude(frame0)
    edge1 = gradient_magnitude(frame1)

    edge_strength = 0.5 * edge0 + 0.5 * edge1

    return normalize_map(edge_strength)


def compute_temporal_change_uncertainty(frame0, frame1):
    """
    Compute uncertainty from intensity change between two frames.

    Large changes may indicate cloud growth, dissipation or fast weather evolution.
    """
    frame0 = np.asarray(frame0, dtype=np.float32)
    frame1 = np.asarray(frame1, dtype=np.float32)

    change = np.abs(frame1 - frame0)

    return normalize_map(change)


def compute_combined_uncertainty(
    model_disagreement,
    motion_uncertainty,
    edge_uncertainty,
    temporal_change_uncertainty,
    weights=None,
):
    """
    Combine multiple uncertainty sources into one final uncertainty heatmap.

    Default weights:
    - model disagreement: 40%
    - motion uncertainty: 25%
    - edge uncertainty: 20%
    - temporal change uncertainty: 15%
    """
    if weights is None:
        weights = {
            "model_disagreement": 0.40,
            "motion_uncertainty": 0.25,
            "edge_uncertainty": 0.20,
            "temporal_change_uncertainty": 0.15,
        }

    combined = (
        weights["model_disagreement"] * model_disagreement
        + weights["motion_uncertainty"] * motion_uncertainty
        + weights["edge_uncertainty"] * edge_uncertainty
        + weights["temporal_change_uncertainty"] * temporal_change_uncertainty
    )

    return normalize_map(combined)


def compute_confidence_map(uncertainty_heatmap):
    """
    Confidence is inverse of uncertainty.

    High uncertainty = low confidence.
    Low uncertainty = high confidence.
    """
    uncertainty_heatmap = np.asarray(uncertainty_heatmap, dtype=np.float32)
    confidence = 1.0 - normalize_map(uncertainty_heatmap)

    return confidence.astype(np.float32)


def summarize_uncertainty(uncertainty_heatmap, confidence_map):
    """
    Create summary statistics for dashboard/report.
    """
    uncertainty_heatmap = np.asarray(uncertainty_heatmap, dtype=np.float32)
    confidence_map = np.asarray(confidence_map, dtype=np.float32)

    high_uncertainty_mask = uncertainty_heatmap >= 0.70
    medium_uncertainty_mask = (uncertainty_heatmap >= 0.40) & (uncertainty_heatmap < 0.70)
    low_uncertainty_mask = uncertainty_heatmap < 0.40

    summary = {
        "uncertainty_min": float(np.min(uncertainty_heatmap)),
        "uncertainty_max": float(np.max(uncertainty_heatmap)),
        "uncertainty_mean": float(np.mean(uncertainty_heatmap)),
        "confidence_min": float(np.min(confidence_map)),
        "confidence_max": float(np.max(confidence_map)),
        "confidence_mean": float(np.mean(confidence_map)),
        "high_uncertainty_percentage": float(np.mean(high_uncertainty_mask) * 100.0),
        "medium_uncertainty_percentage": float(np.mean(medium_uncertainty_mask) * 100.0),
        "low_uncertainty_percentage": float(np.mean(low_uncertainty_mask) * 100.0),
    }

    return summary


def compute_uncertainty_bundle(
    frame0,
    frame1,
    linear_mid,
    optical_flow_mid,
    flow_vectors,
    rife_mid=None,
):
    """
    Compute all uncertainty maps used in CloudFlow-X.

    Returns:
    - model_disagreement
    - motion_uncertainty
    - edge_uncertainty
    - temporal_change_uncertainty
    - uncertainty_heatmap
    - confidence_map
    - uncertainty_summary
    """
    model_disagreement = compute_model_disagreement(
        linear_mid=linear_mid,
        optical_flow_mid=optical_flow_mid,
        rife_mid=rife_mid,
    )

    motion_uncertainty = compute_motion_uncertainty(flow_vectors)

    edge_uncertainty = compute_edge_uncertainty(frame0, frame1)

    temporal_change_uncertainty = compute_temporal_change_uncertainty(frame0, frame1)

    uncertainty_heatmap = compute_combined_uncertainty(
        model_disagreement=model_disagreement,
        motion_uncertainty=motion_uncertainty,
        edge_uncertainty=edge_uncertainty,
        temporal_change_uncertainty=temporal_change_uncertainty,
    )

    confidence_map = compute_confidence_map(uncertainty_heatmap)

    uncertainty_summary = summarize_uncertainty(
        uncertainty_heatmap=uncertainty_heatmap,
        confidence_map=confidence_map,
    )

    return {
        "model_disagreement": model_disagreement,
        "motion_uncertainty": motion_uncertainty,
        "edge_uncertainty": edge_uncertainty,
        "temporal_change_uncertainty": temporal_change_uncertainty,
        "uncertainty_heatmap": uncertainty_heatmap,
        "confidence_map": confidence_map,
        "uncertainty_summary": uncertainty_summary,
    }