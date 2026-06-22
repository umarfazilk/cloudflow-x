from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import streamlit as st
from PIL import Image


BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "data" / "outputs"
REPORT_DIR = BASE_DIR / "reports" / "figures"


st.set_page_config(
    page_title="CloudFlow-X Dashboard",
    page_icon="🛰️",
    layout="wide",
)


def load_image(path):
    path = Path(path)

    if not path.exists():
        return None

    return Image.open(path)


def load_json(path):
    path = Path(path)

    if not path.exists():
        return None

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def file_status(path):
    path = Path(path)

    if path.exists():
        size_kb = path.stat().st_size / 1024
        return f"✅ Exists — {size_kb:.2f} KB"

    return "❌ Missing"


def show_image_card(title, image_path, caption=None):
    image = load_image(image_path)

    st.subheader(title)

    if image is None:
        st.warning(f"Missing file: {image_path}")
        return

    st.image(image, caption=caption or str(image_path), use_container_width=True)


def load_metrics_dataframe():
    csv_path = REPORT_DIR / "m6_metrics_table.csv"

    if csv_path.exists():
        return pd.read_csv(csv_path)

    results_path = OUTPUT_DIR / "m5_synthetic_pipeline_results.json"
    results = load_json(results_path)

    if results is None or "metrics" not in results:
        return None

    rows = []

    for method, metrics in results["metrics"].items():
        row = {"method": method}
        row.update(metrics)
        rows.append(row)

    return pd.DataFrame(rows)


def load_pipeline_results():
    results_path = OUTPUT_DIR / "m5_synthetic_pipeline_results.json"
    return load_json(results_path)


def dashboard_header():
    st.title("🛰️ CloudFlow-X")
    st.markdown(
        "### Satellite Frame Interpolation using Optical Flow, RIFE, NetCDF Output, Metrics, Uncertainty and Adaptive ROI"
    )

    st.info(
        "Current demo uses synthetic satellite-like thermal infrared frames. "
        "The same pipeline will later be connected to real GOES/Himawari/INSAT NetCDF or HDF5 files."
    )


def page_overview():
    dashboard_header()

    st.markdown("## Problem")

    st.write(
        "Geostationary satellites capture Earth images at fixed time intervals. "
        "When the interval is large, fast-changing events such as cyclones, thunderstorms, "
        "fire smoke, floods, and rapid cloud development may be missed."
    )

    st.markdown("## Goal")

    st.write(
        "Given two consecutive thermal infrared satellite frames, CloudFlow-X generates "
        "a scientifically meaningful intermediate frame, evaluates it, and highlights risky regions."
    )

    st.code(
        """
Input:
  Frame at t0
  Frame at t1

Output:
  Generated intermediate frame at tmid
  Metrics
  Error heatmaps
  NetCDF output
  Uncertainty heatmap
  Confidence map
  Adaptive high-priority ROI
        """,
        language="text",
    )

    st.markdown("## Current Implemented Pipeline")

    st.code(
        """
M0  Project foundation
M1  GitHub + Python environment
M2  Synthetic demo pipeline
M3  NetCDF/HDF5 data reader
M4  Satellite frame preprocessing
M5  Linear + optical-flow interpolation pipeline
M6  Evaluation metrics and report generator
M7  Streamlit dashboard
M8  NetCDF output writer
M9  RIFE deep learning interpolation integration
M10 Uncertainty and confidence maps
M11 Adaptive high-priority ROI detection
        """,
        language="text",
    )

    st.markdown("## Why This Is More Than Simple RIFE")

    st.write(
        "CloudFlow-X does not blindly use one video interpolation model. "
        "It compares Linear, Optical Flow and RIFE outputs, saves scientific NetCDF files, "
        "computes uncertainty maps, and identifies high-priority regions for disaster monitoring."
    )


def page_frame_viewer():
    st.title("Frame Viewer")

    st.write(
        "This page shows the input frames, ground truth middle frame, and generated outputs "
        "from Linear, Optical Flow and RIFE interpolation."
    )

    st.markdown("## Input and Ground Truth Frames")

    col1, col2, col3 = st.columns(3)

    with col1:
        show_image_card(
            "Input Frame t0",
            OUTPUT_DIR / "m5_synthetic_input_t0.png",
            "Synthetic satellite-like starting frame",
        )

    with col2:
        show_image_card(
            "Ground Truth Middle Frame",
            OUTPUT_DIR / "m5_synthetic_ground_truth_mid.png",
            "Synthetic middle frame used for validation",
        )

    with col3:
        show_image_card(
            "Input Frame t1",
            OUTPUT_DIR / "m5_synthetic_input_t1.png",
            "Synthetic satellite-like ending frame",
        )

    st.divider()

    st.markdown("## Generated Intermediate Frames")

    col4, col5, col6 = st.columns(3)

    with col4:
        show_image_card(
            "Linear Interpolation Output",
            OUTPUT_DIR / "m5_synthetic_linear_mid.png",
            "Simple average between t0 and t1",
        )

    with col5:
        show_image_card(
            "Optical Flow Interpolation Output",
            OUTPUT_DIR / "m5_synthetic_optical_flow_mid.png",
            "Motion-aware interpolation output",
        )

    with col6:
        show_image_card(
            "RIFE Deep Interpolation Output",
            OUTPUT_DIR / "m5_synthetic_rife_mid.png",
            "Deep learning interpolation output",
        )


def page_error_motion():
    st.title("Error Heatmaps and Motion Map")

    st.write(
        "Error heatmaps show where the generated frame differs from the ground truth. "
        "The motion magnitude map shows regions where optical flow detected movement."
    )

    st.markdown("## Error Heatmaps")

    col1, col2, col3 = st.columns(3)

    with col1:
        show_image_card(
            "Linear Error Heatmap",
            OUTPUT_DIR / "m5_synthetic_linear_error_heatmap.png",
            "Difference between linear output and ground truth",
        )

    with col2:
        show_image_card(
            "Optical Flow Error Heatmap",
            OUTPUT_DIR / "m5_synthetic_optical_flow_error_heatmap.png",
            "Difference between optical-flow output and ground truth",
        )

    with col3:
        show_image_card(
            "RIFE Error Heatmap",
            OUTPUT_DIR / "m5_synthetic_rife_error_heatmap.png",
            "Difference between RIFE output and ground truth",
        )

    st.divider()

    st.markdown("## Motion Magnitude Map")

    show_image_card(
        "Optical Flow Motion Magnitude",
        OUTPUT_DIR / "m5_synthetic_motion_magnitude.png",
        "High values indicate stronger estimated cloud motion",
    )

    st.info(
        "This motion map is one input for uncertainty estimation and adaptive high-motion region detection."
    )


def page_uncertainty():
    st.title("Uncertainty and Confidence Maps")

    st.write(
        "This page shows where CloudFlow-X believes the generated frame may be risky or reliable. "
        "This is a major differentiator compared to simple frame interpolation."
    )

    results = load_pipeline_results()

    st.markdown("## Final Uncertainty and Confidence")

    col1, col2 = st.columns(2)

    with col1:
        show_image_card(
            "Final Uncertainty Heatmap",
            OUTPUT_DIR / "m5_synthetic_uncertainty_heatmap.png",
            "Brighter/hotter regions indicate higher interpolation risk",
        )

    with col2:
        show_image_card(
            "Confidence Map",
            OUTPUT_DIR / "m5_synthetic_confidence_map.png",
            "Brighter regions indicate higher confidence",
        )

    st.divider()

    st.markdown("## Components Used to Build Uncertainty")

    col3, col4 = st.columns(2)

    with col3:
        show_image_card(
            "Model Disagreement Map",
            OUTPUT_DIR / "m5_synthetic_model_disagreement.png",
            "High values mean Linear, Optical Flow and RIFE disagree",
        )

    with col4:
        show_image_card(
            "Motion Uncertainty Map",
            OUTPUT_DIR / "m5_synthetic_motion_uncertainty.png",
            "High values mean stronger motion and higher interpolation risk",
        )

    col5, col6 = st.columns(2)

    with col5:
        show_image_card(
            "Edge Uncertainty Map",
            OUTPUT_DIR / "m5_synthetic_edge_uncertainty.png",
            "High values mean sharp or complex cloud boundaries",
        )

    with col6:
        show_image_card(
            "Temporal Change Uncertainty Map",
            OUTPUT_DIR / "m5_synthetic_temporal_change_uncertainty.png",
            "High values mean strong change between t0 and t1",
        )

    st.divider()

    st.markdown("## Uncertainty Summary")

    if results is None or "uncertainty_summary" not in results:
        st.warning("Uncertainty summary missing. Run `python main.py` first.")
        return

    summary = results["uncertainty_summary"]

    col7, col8, col9 = st.columns(3)

    with col7:
        st.metric(
            "Mean Uncertainty",
            f"{summary.get('uncertainty_mean', 0):.3f}",
        )

    with col8:
        st.metric(
            "Mean Confidence",
            f"{summary.get('confidence_mean', 0):.3f}",
        )

    with col9:
        st.metric(
            "High Uncertainty Area",
            f"{summary.get('high_uncertainty_percentage', 0):.2f}%",
        )

    summary_df = pd.DataFrame(
        [
            {"metric": key, "value": value}
            for key, value in summary.items()
        ]
    )

    st.dataframe(summary_df, use_container_width=True)

    st.markdown("## Interpretation")

    st.success(
        "A low high-uncertainty percentage means most of the generated frame is stable. "
        "The high-risk areas can be shown to users instead of blindly trusting the interpolated image."
    )

    st.write(
        "This supports operational trust: during cyclone, thunderstorm, fire smoke or rapid cloud movement, "
        "the system can highlight regions where interpolation should be treated carefully."
    )


def page_adaptive_roi():
    st.title("Adaptive High-Priority ROI")

    st.write(
        "This page identifies high-priority regions where interpolation may require extra attention. "
        "It combines uncertainty, motion, cloud-edge complexity and temporal change."
    )

    results = load_pipeline_results()

    st.markdown("## Adaptive ROI Visual Outputs")

    col1, col2 = st.columns(2)

    with col1:
        show_image_card(
            "Adaptive Priority Map",
            OUTPUT_DIR / "m5_synthetic_adaptive_priority_map.png",
            "Higher values indicate regions that need more attention",
        )

    with col2:
        show_image_card(
            "Adaptive ROI Overlay",
            OUTPUT_DIR / "m5_synthetic_adaptive_roi_overlay.png",
            "High-priority region highlighted over generated frame",
        )

    st.divider()

    st.markdown("## ROI Binary Mask")

    show_image_card(
        "Adaptive ROI Mask",
        OUTPUT_DIR / "m5_synthetic_adaptive_roi_mask.png",
        "White/red regions represent selected high-priority areas",
    )

    st.divider()

    st.markdown("## Adaptive ROI Summary")

    if results is None or "adaptive_roi_summary" not in results:
        st.warning("Adaptive ROI summary missing. Run `python main.py` first.")
        return

    summary = results["adaptive_roi_summary"]

    col3, col4, col5 = st.columns(3)

    with col3:
        st.metric(
            "Mean Priority",
            f"{summary.get('priority_mean', 0):.3f}",
        )

    with col4:
        st.metric(
            "ROI Area",
            f"{summary.get('roi_area_percentage', 0):.3f}%",
        )

    with col5:
        st.metric(
            "High-Priority Regions",
            f"{summary.get('high_priority_region_count', 0)}",
        )

    st.markdown("## Summary Table")

    summary_rows = []

    for key, value in summary.items():
        if key == "top_regions":
            continue

        summary_rows.append(
            {
                "metric": key,
                "value": value,
            }
        )

    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True)

    st.markdown("## Top Detected ROI Regions")

    top_regions = summary.get("top_regions", [])

    if len(top_regions) == 0:
        st.info("No high-priority connected ROI regions detected.")
    else:
        region_rows = []

        for region in top_regions:
            bbox = region.get("bbox", {})

            region_rows.append(
                {
                    "region_id": region.get("region_id"),
                    "area_pixels": region.get("area_pixels"),
                    "x_min": bbox.get("x_min"),
                    "y_min": bbox.get("y_min"),
                    "x_max": bbox.get("x_max"),
                    "y_max": bbox.get("y_max"),
                    "mean_priority": region.get("mean_priority"),
                    "max_priority": region.get("max_priority"),
                }
            )

        st.dataframe(pd.DataFrame(region_rows), use_container_width=True)

    st.markdown("## Why This Matters")

    st.success(
        "Adaptive ROI helps CloudFlow-X move from simple interpolation to decision-support. "
        "Instead of treating all pixels equally, the system highlights regions where weather motion or uncertainty is important."
    )

    st.write(
        "For real satellite usage, these regions can be used to prioritize cyclone bands, "
        "convective clouds, fire smoke plumes, flood-producing systems or rapidly changing weather cells."
    )


def page_metrics():
    st.title("Evaluation Metrics")

    df = load_metrics_dataframe()

    if df is None:
        st.warning("Metrics not found. Run `python main.py` and `python -m src.evaluation` first.")
        return

    st.markdown("## Metrics Table")
    st.dataframe(df, use_container_width=True)

    st.markdown("## Best Method Decision")

    if "ssim" in df.columns:
        best_ssim = df.sort_values("ssim", ascending=False).iloc[0]
        st.success(f"Best method based on SSIM: {best_ssim['method']}")

    if "psnr" in df.columns:
        best_psnr = df.sort_values("psnr", ascending=False).iloc[0]
        st.info(f"Best method based on PSNR: {best_psnr['method']}")

    if "mse" in df.columns:
        best_mse = df.sort_values("mse", ascending=True).iloc[0]
        st.info(f"Best method based on MSE: {best_mse['method']}")

    st.markdown("## Metric Charts")

    numeric_columns = [col for col in df.columns if col != "method"]

    selected_metric = st.selectbox(
        "Choose metric to visualize",
        numeric_columns,
        index=numeric_columns.index("ssim") if "ssim" in numeric_columns else 0,
    )

    fig = px.bar(
        df,
        x="method",
        y=selected_metric,
        title=f"{selected_metric.upper()} Comparison",
        text_auto=True,
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("## Metric Meaning")

    st.markdown(
        """
- **MSE / RMSE / MAE**: lower is better.
- **PSNR**: higher is better.
- **SSIM**: higher is better; measures structural similarity.
- **Gradient Error**: lower is better; checks cloud-edge quality.
- **Edge SSIM**: higher is better; checks similarity of cloud boundary structures.
        """
    )

    st.markdown("## Current Interpretation")

    st.write(
        "In our current synthetic test, RIFE performs strongly in pixel-level error metrics "
        "such as MSE, RMSE, MAE and PSNR. Optical flow performs better in SSIM and edge-based "
        "structure metrics. This proves why CloudFlow-X compares multiple methods instead of blindly trusting one model."
    )


def page_netcdf_outputs():
    st.title("NetCDF Scientific Output Status")

    st.write(
        "This page checks whether generated intermediate frames are saved as scientific NetCDF files. "
        "This is important because satellite workflows need `.nc` or `.h5` style outputs, not only PNG images."
    )

    netcdf_files = {
        "Linear NetCDF Output": OUTPUT_DIR / "m5_synthetic_linear_mid.nc",
        "Optical Flow NetCDF Output": OUTPUT_DIR / "m5_synthetic_optical_flow_mid.nc",
        "RIFE NetCDF Output": OUTPUT_DIR / "m5_synthetic_rife_mid.nc",
    }

    rows = []

    for name, path in netcdf_files.items():
        rows.append(
            {
                "output": name,
                "path": str(path),
                "status": file_status(path),
            }
        )

    df = pd.DataFrame(rows)

    st.dataframe(df, use_container_width=True)

    st.markdown("## Why NetCDF Output Matters")

    st.write(
        "PNG files are useful for humans to view. NetCDF files are useful for scientific satellite systems. "
        "By saving the generated intermediate frame as NetCDF, CloudFlow-X becomes closer to an operational "
        "satellite data workflow."
    )


def page_pipeline_results():
    st.title("Pipeline JSON Results")

    results_path = OUTPUT_DIR / "m5_synthetic_pipeline_results.json"
    results = load_json(results_path)

    if results is None:
        st.warning("Pipeline result JSON missing. Run `python main.py` first.")
        return

    st.json(results)


def page_final_plan():
    st.title("Final Model Roadmap")

    st.markdown("## Locked Roadmap")

    st.code(
        """
M0  Project foundation
M1  GitHub and Python environment
M2  Synthetic demo pipeline
M3  Satellite data input pipeline
M4  Preprocessing pipeline
M5  Baseline interpolation models
M6  Evaluation metrics
M7  Streamlit dashboard
M8  NetCDF output writer
M9  RIFE deep learning model integration
M10 Uncertainty and confidence system
M11 Adaptive disaster-region interpolation
M12 INSAT final application
M13 Report, demo video, and submission
        """,
        language="text",
    )

    st.markdown("## Innovation Claim")

    st.write(
        "CloudFlow-X is not only a generic video interpolation project. "
        "It is designed for scientific satellite thermal infrared imagery, "
        "with NetCDF/HDF5 support, motion-aware interpolation, RIFE deep interpolation, "
        "error maps, uncertainty estimation, adaptive ROI detection, and final INSAT application."
    )

    st.markdown("## Current Strategic Position")

    st.success(
        "The system now has a complete working baseline + deep learning interpolation pipeline "
        "with uncertainty, confidence mapping and adaptive high-priority ROI detection. "
        "The next winning step is real GOES/Himawari/INSAT validation."
    )


def main():
    st.sidebar.title("CloudFlow-X Navigation")

    page = st.sidebar.radio(
        "Go to",
        [
            "Overview",
            "Frame Viewer",
            "Error + Motion",
            "Uncertainty",
            "Adaptive ROI",
            "Metrics",
            "NetCDF Outputs",
            "Pipeline JSON",
            "Final Roadmap",
        ],
    )

    st.sidebar.divider()

    st.sidebar.markdown("### Current Progress")
    st.sidebar.progress(94)
    st.sidebar.write("M11 adaptive ROI integrated")

    st.sidebar.markdown("### Current Methods")
    st.sidebar.write("✅ Linear")
    st.sidebar.write("✅ Optical Flow")
    st.sidebar.write("✅ RIFE Deep Interpolation")
    st.sidebar.write("✅ Uncertainty Heatmap")
    st.sidebar.write("✅ Confidence Map")
    st.sidebar.write("✅ Adaptive ROI")

    st.sidebar.markdown("### Local Paths")
    st.sidebar.code(f"Outputs: {OUTPUT_DIR}", language="text")
    st.sidebar.code(f"Reports: {REPORT_DIR}", language="text")

    if page == "Overview":
        page_overview()
    elif page == "Frame Viewer":
        page_frame_viewer()
    elif page == "Error + Motion":
        page_error_motion()
    elif page == "Uncertainty":
        page_uncertainty()
    elif page == "Adaptive ROI":
        page_adaptive_roi()
    elif page == "Metrics":
        page_metrics()
    elif page == "NetCDF Outputs":
        page_netcdf_outputs()
    elif page == "Pipeline JSON":
        page_pipeline_results()
    elif page == "Final Roadmap":
        page_final_plan()


if __name__ == "__main__":
    main()