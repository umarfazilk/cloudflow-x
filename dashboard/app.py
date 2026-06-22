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
    """Load image safely."""
    path = Path(path)

    if not path.exists():
        return None

    return Image.open(path)


def load_json(path):
    """Load JSON safely."""
    path = Path(path)

    if not path.exists():
        return None

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def show_image_card(title, image_path, caption=None):
    """Display one image card."""
    image = load_image(image_path)

    st.subheader(title)

    if image is None:
        st.warning(f"Missing file: {image_path}")
        return

    st.image(image, caption=caption or str(image_path), use_container_width=True)


def load_metrics_dataframe():
    """Load M6 metrics table."""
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


def dashboard_header():
    st.title("🛰️ CloudFlow-X")
    st.markdown(
        "### Uncertainty-Guided Satellite Frame Interpolation for INSAT Thermal Infrared Imagery"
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
        "a scientifically meaningful intermediate frame."
    )

    st.code(
        """
Input:
  Frame at t0
  Frame at t1

Output:
  Generated intermediate frame at tmid
        """,
        language="text",
    )

    st.markdown("## Current Pipeline")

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
        """,
        language="text",
    )

    st.markdown("## Final Planned System")

    st.write(
        "The final version will include real satellite data reading, NetCDF output, "
        "RIFE-based deep interpolation, uncertainty maps, adaptive disaster-region interpolation, "
        "and an INSAT TIR demo."
    )


def page_frame_viewer():
    st.title("Frame Viewer")

    st.write("This page shows the input frames, ground truth middle frame, and generated outputs.")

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

    col4, col5 = st.columns(2)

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


def page_error_motion():
    st.title("Error Heatmaps and Motion Map")

    st.write(
        "Error heatmaps show where the generated frame differs from the ground truth. "
        "The motion magnitude map shows regions where optical flow detected movement."
    )

    col1, col2 = st.columns(2)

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

    st.divider()

    show_image_card(
        "Motion Magnitude Map",
        OUTPUT_DIR / "m5_synthetic_motion_magnitude.png",
        "High values indicate stronger estimated cloud motion",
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
        best_row = df.sort_values("ssim", ascending=False).iloc[0]
        st.success(f"Best method based on SSIM: {best_row['method']}")
    elif "mse" in df.columns:
        best_row = df.sort_values("mse", ascending=True).iloc[0]
        st.success(f"Best method based on MSE: {best_row['method']}")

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
        "with NetCDF/HDF5 support, motion-aware interpolation, error maps, "
        "uncertainty estimation, adaptive ROI detection, and final INSAT application."
    )


def main():
    st.sidebar.title("CloudFlow-X Navigation")

    page = st.sidebar.radio(
        "Go to",
        [
            "Overview",
            "Frame Viewer",
            "Error + Motion",
            "Metrics",
            "Pipeline JSON",
            "Final Roadmap",
        ],
    )

    st.sidebar.divider()

    st.sidebar.markdown("### Current Progress")
    st.sidebar.progress(70)
    st.sidebar.write("M7 Dashboard in progress")

    st.sidebar.markdown("### Local Paths")
    st.sidebar.code(f"Outputs: {OUTPUT_DIR}", language="text")
    st.sidebar.code(f"Reports: {REPORT_DIR}", language="text")

    if page == "Overview":
        page_overview()
    elif page == "Frame Viewer":
        page_frame_viewer()
    elif page == "Error + Motion":
        page_error_motion()
    elif page == "Metrics":
        page_metrics()
    elif page == "Pipeline JSON":
        page_pipeline_results()
    elif page == "Final Roadmap":
        page_final_plan()


if __name__ == "__main__":
    main()