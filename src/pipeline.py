from pathlib import Path

import numpy as np

from src.preprocess import prepare_frame_pair, prepare_single_frame
from src.baselines import linear_interpolation, optical_flow_interpolation
from src.metrics import calculate_all_metrics, absolute_error_map
from src.utils import save_gray_image, save_heatmap, save_json, ensure_dir


def run_interpolation_pipeline(
    frame0,
    frame1,
    ground_truth=None,
    output_dir="data/outputs",
    prefix="m5",
    target_size=(256, 256),
):
    """
    Reusable CloudFlow-X baseline interpolation pipeline.

    Inputs:
    - frame0: first satellite frame
    - frame1: second satellite frame
    - ground_truth: optional real middle frame
    - output_dir: where outputs are saved
    - prefix: filename prefix
    - target_size: resize target for model/demo

    Outputs:
    - Linear interpolation result
    - Optical-flow interpolation result
    - Motion magnitude map
    - Metrics if ground truth is available
    """

    print(f"\nCloudFlow-X Pipeline Started: {prefix}")
    output_dir = Path(output_dir)
    ensure_dir(output_dir)

    # Preprocess input pair
    prepared = prepare_frame_pair(
        frame0,
        frame1,
        target_size=target_size,
    )

    norm0 = prepared["normalized_frame0"]
    norm1 = prepared["normalized_frame1"]

    # Save input previews
    save_gray_image(norm0, output_dir / f"{prefix}_input_t0.png")
    save_gray_image(norm1, output_dir / f"{prefix}_input_t1.png")

    # Run interpolation baselines
    linear_mid = linear_interpolation(norm0, norm1, alpha=0.5)

    optical_flow_mid, flow_vectors = optical_flow_interpolation(
        norm0,
        norm1,
        alpha=0.5,
        return_flow=True,
    )

    # Save generated frames
    save_gray_image(linear_mid, output_dir / f"{prefix}_linear_mid.png")
    save_gray_image(optical_flow_mid, output_dir / f"{prefix}_optical_flow_mid.png")

    # Motion magnitude map
    motion_magnitude = np.sqrt(flow_vectors[..., 0] ** 2 + flow_vectors[..., 1] ** 2)
    save_heatmap(
        motion_magnitude,
        output_dir / f"{prefix}_motion_magnitude.png",
        title="Optical Flow Motion Magnitude",
    )

    results = {
        "prefix": prefix,
        "target_size": list(target_size),
        "input_stats": {
            "frame0": prepared["stats_frame0"],
            "frame1": prepared["stats_frame1"],
        },
        "metrics": {},
        "output_files": {
            "input_t0": str(output_dir / f"{prefix}_input_t0.png"),
            "input_t1": str(output_dir / f"{prefix}_input_t1.png"),
            "linear_mid": str(output_dir / f"{prefix}_linear_mid.png"),
            "optical_flow_mid": str(output_dir / f"{prefix}_optical_flow_mid.png"),
            "motion_magnitude": str(output_dir / f"{prefix}_motion_magnitude.png"),
        },
    }

    # If ground truth is available, calculate metrics and error maps
    if ground_truth is not None:
        _, gt_norm, _, gt_stats = prepare_single_frame(
            ground_truth,
            target_size=target_size,
        )

        save_gray_image(gt_norm, output_dir / f"{prefix}_ground_truth_mid.png")

        linear_error = absolute_error_map(linear_mid, gt_norm)
        optical_flow_error = absolute_error_map(optical_flow_mid, gt_norm)

        save_heatmap(
            linear_error,
            output_dir / f"{prefix}_linear_error_heatmap.png",
            title="Linear Error Heatmap",
        )

        save_heatmap(
            optical_flow_error,
            output_dir / f"{prefix}_optical_flow_error_heatmap.png",
            title="Optical Flow Error Heatmap",
        )

        linear_metrics = calculate_all_metrics(linear_mid, gt_norm)
        optical_flow_metrics = calculate_all_metrics(optical_flow_mid, gt_norm)

        results["ground_truth_stats"] = gt_stats
        results["metrics"] = {
            "linear_interpolation": linear_metrics,
            "optical_flow_interpolation": optical_flow_metrics,
        }

        results["output_files"]["ground_truth_mid"] = str(
            output_dir / f"{prefix}_ground_truth_mid.png"
        )
        results["output_files"]["linear_error_heatmap"] = str(
            output_dir / f"{prefix}_linear_error_heatmap.png"
        )
        results["output_files"]["optical_flow_error_heatmap"] = str(
            output_dir / f"{prefix}_optical_flow_error_heatmap.png"
        )

        print("\nLinear Interpolation Metrics")
        print("-" * 40)
        for key, value in linear_metrics.items():
            print(f"{key}: {value:.6f}")

        print("\nOptical Flow Interpolation Metrics")
        print("-" * 40)
        for key, value in optical_flow_metrics.items():
            print(f"{key}: {value:.6f}")

    else:
        print("\nNo ground truth provided. Metrics skipped.")

    save_json(results, output_dir / f"{prefix}_pipeline_results.json")

    print(f"\nPipeline outputs saved in: {output_dir}")
    print("CloudFlow-X Pipeline Completed Successfully")

    return results