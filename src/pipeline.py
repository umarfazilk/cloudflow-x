from pathlib import Path

import numpy as np

from src.preprocess import prepare_frame_pair, prepare_single_frame
from src.baselines import linear_interpolation, optical_flow_interpolation
from src.rife_inference import rife_interpolation
from src.metrics import calculate_all_metrics, absolute_error_map
from src.uncertainty import compute_uncertainty_bundle
from src.adaptive_roi import compute_adaptive_roi_bundle, save_roi_overlay
from src.utils import save_gray_image, save_heatmap, save_json, ensure_dir
from src.netcdf_writer import write_interpolated_netcdf


def run_interpolation_pipeline(
    frame0,
    frame1,
    ground_truth=None,
    output_dir="data/outputs",
    prefix="m5",
    target_size=(256, 256),
    use_rife=True,
):
    """
    Reusable CloudFlow-X interpolation pipeline.

    Inputs:
    - frame0: first satellite frame
    - frame1: second satellite frame
    - ground_truth: optional real middle frame
    - output_dir: where outputs are saved
    - prefix: filename prefix
    - target_size: resize target for model/demo
    - use_rife: whether to run RIFE deep learning interpolation

    Outputs:
    - Linear interpolation result as PNG and NetCDF
    - Optical-flow interpolation result as PNG and NetCDF
    - RIFE interpolation result as PNG and NetCDF if enabled
    - Motion magnitude map
    - Error heatmaps if ground truth is available
    - Metrics if ground truth is available
    - Uncertainty heatmap
    - Confidence map
    - Adaptive high-priority ROI maps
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

    input_t0_path = output_dir / f"{prefix}_input_t0.png"
    input_t1_path = output_dir / f"{prefix}_input_t1.png"

    save_gray_image(norm0, input_t0_path)
    save_gray_image(norm1, input_t1_path)

    # ---------------------------------------------------------
    # 2. Run interpolation methods
    # ---------------------------------------------------------
    print("\nRunning Linear Interpolation...")
    linear_mid = linear_interpolation(norm0, norm1, alpha=0.5)

    print("Running Optical Flow Interpolation...")
    optical_flow_mid, flow_vectors = optical_flow_interpolation(
        norm0,
        norm1,
        alpha=0.5,
        return_flow=True,
    )

    rife_mid = None

    if use_rife:
        print("Running RIFE Deep Learning Interpolation...")
        rife_mid = rife_interpolation(norm0, norm1, alpha=0.5)
    else:
        print("RIFE interpolation skipped.")

    # ---------------------------------------------------------
    # 3. Save generated outputs as PNG
    # ---------------------------------------------------------
    linear_png_path = output_dir / f"{prefix}_linear_mid.png"
    optical_flow_png_path = output_dir / f"{prefix}_optical_flow_mid.png"
    rife_png_path = output_dir / f"{prefix}_rife_mid.png"

    save_gray_image(linear_mid, linear_png_path)
    save_gray_image(optical_flow_mid, optical_flow_png_path)

    if rife_mid is not None:
        save_gray_image(rife_mid, rife_png_path)

    # ---------------------------------------------------------
    # 4. Save generated outputs as NetCDF scientific files
    # ---------------------------------------------------------
    linear_nc_path = output_dir / f"{prefix}_linear_mid.nc"
    optical_flow_nc_path = output_dir / f"{prefix}_optical_flow_mid.nc"
    rife_nc_path = output_dir / f"{prefix}_rife_mid.nc"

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

    if rife_mid is not None:
        write_interpolated_netcdf(
            output_path=rife_nc_path,
            interpolated_frame=rife_mid,
            reference_metadata={
                "prefix": prefix,
                "method": "rife_deep_interpolation",
                "input_frame0_stats": prepared["stats_frame0"],
                "input_frame1_stats": prepared["stats_frame1"],
            },
            variable_name="rife_interpolated_TIR",
            method_name="rife_deep_interpolation",
            time_label="tmid",
            units="normalized_0_to_1",
            description="RIFE deep learning interpolated intermediate thermal infrared frame",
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
    # 6. Uncertainty and confidence maps
    # ---------------------------------------------------------
    print("Computing uncertainty and confidence maps...")

    uncertainty_bundle = compute_uncertainty_bundle(
        frame0=norm0,
        frame1=norm1,
        linear_mid=linear_mid,
        optical_flow_mid=optical_flow_mid,
        flow_vectors=flow_vectors,
        rife_mid=rife_mid,
    )

    model_disagreement_path = output_dir / f"{prefix}_model_disagreement.png"
    motion_uncertainty_path = output_dir / f"{prefix}_motion_uncertainty.png"
    edge_uncertainty_path = output_dir / f"{prefix}_edge_uncertainty.png"
    temporal_change_uncertainty_path = output_dir / f"{prefix}_temporal_change_uncertainty.png"
    uncertainty_heatmap_path = output_dir / f"{prefix}_uncertainty_heatmap.png"
    confidence_map_path = output_dir / f"{prefix}_confidence_map.png"

    save_heatmap(
        uncertainty_bundle["model_disagreement"],
        model_disagreement_path,
        title="Model Disagreement Map",
    )

    save_heatmap(
        uncertainty_bundle["motion_uncertainty"],
        motion_uncertainty_path,
        title="Motion Uncertainty Map",
    )

    save_heatmap(
        uncertainty_bundle["edge_uncertainty"],
        edge_uncertainty_path,
        title="Edge Uncertainty Map",
    )

    save_heatmap(
        uncertainty_bundle["temporal_change_uncertainty"],
        temporal_change_uncertainty_path,
        title="Temporal Change Uncertainty Map",
    )

    save_heatmap(
        uncertainty_bundle["uncertainty_heatmap"],
        uncertainty_heatmap_path,
        title="Final Uncertainty Heatmap",
    )

    save_heatmap(
        uncertainty_bundle["confidence_map"],
        confidence_map_path,
        title="Confidence Map",
    )

    # ---------------------------------------------------------
    # 7. Adaptive high-priority ROI detection
    # ---------------------------------------------------------
    print("Computing adaptive high-priority ROI regions...")

    adaptive_roi_bundle = compute_adaptive_roi_bundle(
        uncertainty_heatmap=uncertainty_bundle["uncertainty_heatmap"],
        motion_uncertainty=uncertainty_bundle["motion_uncertainty"],
        edge_uncertainty=uncertainty_bundle["edge_uncertainty"],
        temporal_change_uncertainty=uncertainty_bundle["temporal_change_uncertainty"],
        threshold=0.65,
    )

    priority_map_path = output_dir / f"{prefix}_adaptive_priority_map.png"
    roi_mask_path = output_dir / f"{prefix}_adaptive_roi_mask.png"
    roi_overlay_path = output_dir / f"{prefix}_adaptive_roi_overlay.png"

    save_heatmap(
        adaptive_roi_bundle["priority_map"],
        priority_map_path,
        title="Adaptive Priority Map",
    )

    save_gray_image(
        adaptive_roi_bundle["roi_mask"],
        roi_mask_path,
    )

    reference_output_for_overlay = rife_mid if rife_mid is not None else optical_flow_mid

    save_roi_overlay(
        base_frame=reference_output_for_overlay,
        roi_mask=adaptive_roi_bundle["roi_mask"],
        output_path=roi_overlay_path,
    )

    # ---------------------------------------------------------
    # 8. Prepare result dictionary
    # ---------------------------------------------------------
    results = {
        "prefix": prefix,
        "target_size": list(target_size),
        "rife_enabled": use_rife,
        "input_stats": {
            "frame0": prepared["stats_frame0"],
            "frame1": prepared["stats_frame1"],
        },
        "metrics": {},
        "uncertainty_summary": uncertainty_bundle["uncertainty_summary"],
        "adaptive_roi_summary": adaptive_roi_bundle["adaptive_roi_summary"],
        "output_files": {
            "input_t0": str(input_t0_path),
            "input_t1": str(input_t1_path),
            "linear_mid": str(linear_png_path),
            "optical_flow_mid": str(optical_flow_png_path),
            "linear_mid_netcdf": str(linear_nc_path),
            "optical_flow_mid_netcdf": str(optical_flow_nc_path),
            "motion_magnitude": str(motion_path),
            "model_disagreement": str(model_disagreement_path),
            "motion_uncertainty": str(motion_uncertainty_path),
            "edge_uncertainty": str(edge_uncertainty_path),
            "temporal_change_uncertainty": str(temporal_change_uncertainty_path),
            "uncertainty_heatmap": str(uncertainty_heatmap_path),
            "confidence_map": str(confidence_map_path),
            "adaptive_priority_map": str(priority_map_path),
            "adaptive_roi_mask": str(roi_mask_path),
            "adaptive_roi_overlay": str(roi_overlay_path),
        },
    }

    if rife_mid is not None:
        results["output_files"]["rife_mid"] = str(rife_png_path)
        results["output_files"]["rife_mid_netcdf"] = str(rife_nc_path)

    # ---------------------------------------------------------
    # 9. If ground truth exists, calculate metrics and heatmaps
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

        results["metrics"] = {
            "linear_interpolation": linear_metrics,
            "optical_flow_interpolation": optical_flow_metrics,
        }

        if rife_mid is not None:
            rife_error = absolute_error_map(rife_mid, gt_norm)
            rife_error_path = output_dir / f"{prefix}_rife_error_heatmap.png"

            save_heatmap(
                rife_error,
                rife_error_path,
                title="RIFE Error Heatmap",
            )

            rife_metrics = calculate_all_metrics(rife_mid, gt_norm)

            results["metrics"]["rife_deep_interpolation"] = rife_metrics
            results["output_files"]["rife_error_heatmap"] = str(rife_error_path)

        results["ground_truth_stats"] = gt_stats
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

        if rife_mid is not None:
            print("\nRIFE Deep Interpolation Metrics")
            print("-" * 40)
            for key, value in results["metrics"]["rife_deep_interpolation"].items():
                print(f"{key}: {value:.6f}")

    else:
        print("\nNo ground truth provided. Metrics skipped.")

    # ---------------------------------------------------------
    # 10. Save pipeline result JSON
    # ---------------------------------------------------------
    result_json_path = output_dir / f"{prefix}_pipeline_results.json"
    save_json(results, result_json_path)

    print("\nUncertainty Summary")
    print("-" * 40)
    for key, value in uncertainty_bundle["uncertainty_summary"].items():
        print(f"{key}: {value:.6f}")

    print("\nAdaptive ROI Summary")
    print("-" * 40)
    for key, value in adaptive_roi_bundle["adaptive_roi_summary"].items():
        if key == "top_regions":
            print(f"{key}: {len(value)} regions")
        else:
            print(f"{key}: {value:.6f}")

    print(f"\nPipeline outputs saved in: {output_dir}")
    print(f"Pipeline JSON saved: {result_json_path}")

    print("\nNetCDF outputs saved:")
    print(f"- {linear_nc_path}")
    print(f"- {optical_flow_nc_path}")

    if rife_mid is not None:
        print(f"- {rife_nc_path}")

    print("\nCloudFlow-X Pipeline Completed Successfully")

    return results