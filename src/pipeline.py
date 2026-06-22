from pathlib import Path

import numpy as np

from src.preprocess import prepare_frame_pair, prepare_single_frame
from src.baselines import linear_interpolation, optical_flow_interpolation
from src.metrics import calculate_all_metrics, absolute_error_map
from src.utils import save_gray_image, save_heatmap, save_json, ensure_dir
from src.netcdf_writer import write_interpolated_netcdf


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
    - Linear interpolation result as PNG and NetCDF
    - Optical-flow interpolation result as PNG and NetCDF
    - Motion magnitude map
    - Error heatmaps if ground truth is available
    - Metrics if ground truth is available
    """

    print(f"\nCloudFlow-X Pipeline Started: {prefix}")

    output_dir = Path(output_dir)
    ensure_dir(output_dir)

    # ---------------------------------------------------------
    # 1. Preprocess input frames
    # ---------------------------------------------------------
    prepared = prepare_frame_pair(
        frame0,
        frame1,
        target_size=target_size,
    )

    norm0 = prepared["normalized_frame0"]
    norm1 = prepared["normalized_frame1"]

    # Save input frame previews
    save_gray_image(norm0, output_dir / f"{prefix}_input_t0.png")
    save_gray_image(norm1, output_dir / f"{prefix}_input_t1.png")

    # ---------------------------------------------------------
    # 2. Run interpolation baselines
    # ---------------------------------------------------------
    linear_mid = linear_interpolation(norm0, norm1, alpha=0.5)

    optical_flow_mid, flow_vectors = optical_flow_interpolation(
        norm0,
        norm1,
        alpha=0.5,
        return_flow=True,
    )

    # ---------------------------------------------------------
    # 3. Save generated outputs as PNG
    # ---------------------------------------------------------
    linear_png_path = output_dir / f"{prefix}_linear_mid.png"
    optical_flow_png_path = output_dir / f"{prefix}_optical_flow_mid.png"

    save_gray_image(linear_mid, linear_png_path)
    save_gray_image(optical_flow_mid, optical_flow_png_path)

    # ---------------------------------------------------------
    # 4. Save generated outputs as NetCDF scientific files
    # ---------------------------------------------------------
    linear_nc_path = output_dir / f"{prefix}_linear_mid.nc"
    optical_flow_nc_path = output_dir / f"{prefix}_optical_flow_mid.nc"

    write_interpolated_netcdf(
        output_path=linear_nc_path,
        interpolated_frame=linear_mid,
        reference_metadata={
            "prefix": prefix,
            "method": "linear_interpolation",
            "input_frame0_stats": prepared["stats_frame0"],
            "input_frame1_stats": prepared["stats_frame1"],
        },
        variable_name="linear_interpolated_TIR",
        method_name="linear_interpolation",
        time_label="tmid",
        units="normalized_0_to_1",
        description="Linear interpolated intermediate thermal infrared frame",
    )

    write_interpolated_netcdf(
        output_path=optical_flow_nc_path,
        interpolated_frame=optical_flow_mid,
        reference_metadata={
            "prefix": prefix,
            "method": "optical_flow_interpolation",
            "input_frame0_stats": prepared["stats_frame0"],
            "input_frame1_stats": prepared["stats_frame1"],
        },
        variable_name="optical_flow_interpolated_TIR",
        method_name="optical_flow_interpolation",
        time_label="tmid",
        units="normalized_0_to_1",
        description="Optical-flow interpolated intermediate thermal infrared frame",
    )

    # ---------------------------------------------------------
    # 5. Motion magnitude map
    # ---------------------------------------------------------
    motion_magnitude = np.sqrt(flow_vectors[..., 0] ** 2 + flow_vectors[..., 1] ** 2)

    motion_path = output_dir / f"{prefix}_motion_magnitude.png"

    save_heatmap(
        motion_magnitude,
        motion_path,
        title="Optical Flow Motion Magnitude",
    )

    # ---------------------------------------------------------
    # 6. Prepare result dictionary
    # ---------------------------------------------------------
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
            "linear_mid": str(linear_png_path),
            "optical_flow_mid": str(optical_flow_png_path),
            "linear_mid_netcdf": str(linear_nc_path),
            "optical_flow_mid_netcdf": str(optical_flow_nc_path),
            "motion_magnitude": str(motion_path),
        },
    }

    # ---------------------------------------------------------
    # 7. If ground truth exists, calculate metrics and heatmaps
    # ---------------------------------------------------------
    if ground_truth is not None:
        _, gt_norm, _, gt_stats = prepare_single_frame(
            ground_truth,
            target_size=target_size,
        )

        gt_path = output_dir / f"{prefix}_ground_truth_mid.png"
        save_gray_image(gt_norm, gt_path)

        linear_error = absolute_error_map(linear_mid, gt_norm)
        optical_flow_error = absolute_error_map(optical_flow_mid, gt_norm)

        linear_error_path = output_dir / f"{prefix}_linear_error_heatmap.png"
        optical_flow_error_path = output_dir / f"{prefix}_optical_flow_error_heatmap.png"

        save_heatmap(
            linear_error,
            linear_error_path,
            title="Linear Error Heatmap",
        )

        save_heatmap(
            optical_flow_error,
            optical_flow_error_path,
            title="Optical Flow Error Heatmap",
        )

        linear_metrics = calculate_all_metrics(linear_mid, gt_norm)
        optical_flow_metrics = calculate_all_metrics(optical_flow_mid, gt_norm)

        results["ground_truth_stats"] = gt_stats

        results["metrics"] = {
            "linear_interpolation": linear_metrics,
            "optical_flow_interpolation": optical_flow_metrics,
        }

        results["output_files"]["ground_truth_mid"] = str(gt_path)
        results["output_files"]["linear_error_heatmap"] = str(linear_error_path)
        results["output_files"]["optical_flow_error_heatmap"] = str(optical_flow_error_path)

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

    # ---------------------------------------------------------
    # 8. Save pipeline result JSON
    # ---------------------------------------------------------
    result_json_path = output_dir / f"{prefix}_pipeline_results.json"
    save_json(results, result_json_path)

    print(f"\nPipeline outputs saved in: {output_dir}")
    print(f"Pipeline JSON saved: {result_json_path}")
    print("NetCDF outputs saved:")
    print(f"- {linear_nc_path}")
    print(f"- {optical_flow_nc_path}")
    print("CloudFlow-X Pipeline Completed Successfully")

    return results