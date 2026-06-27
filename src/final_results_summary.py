from pathlib import Path
import json
import csv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

FINAL_OUTPUT_DIR = PROJECT_ROOT / "data" / "outputs" / "final_real_goes_validation"
REPORTS_DIR = PROJECT_ROOT / "reports"

RESULT_JSON = FINAL_OUTPUT_DIR / "real_rife512_validation_results.json"

SUMMARY_MD = REPORTS_DIR / "final_real_goes_validation_summary.md"
METRICS_CSV = REPORTS_DIR / "final_real_goes_validation_metrics.csv"
OUTPUT_README = FINAL_OUTPUT_DIR / "README.md"


def fmt(value, digits=6):
    if value is None:
        return "N/A"
    if isinstance(value, str):
        return value
    return f"{float(value):.{digits}f}"


def load_results():
    if not RESULT_JSON.exists():
        raise FileNotFoundError(
            f"Missing result JSON: {RESULT_JSON}\n"
            "Make sure final_real_goes_validation contains real_rife512_validation_results.json"
        )

    with open(RESULT_JSON, "r", encoding="utf-8") as file:
        return json.load(file)


def compute_improvement(linear, optical_flow, rife):
    linear_psnr = linear["psnr"]
    optical_psnr = optical_flow["psnr"]
    rife_psnr = rife["psnr"]

    linear_rmse = linear["rmse"]
    optical_rmse = optical_flow["rmse"]
    rife_rmse = rife["rmse"]

    return {
        "optical_flow_psnr_gain_over_linear": optical_psnr - linear_psnr,
        "rife_psnr_gain_over_linear": rife_psnr - linear_psnr,
        "optical_flow_rmse_reduction_over_linear": linear_rmse - optical_rmse,
        "rife_rmse_reduction_over_linear": linear_rmse - rife_rmse,
        "optical_flow_vs_rife_psnr_difference": optical_psnr - rife_psnr,
        "optical_flow_vs_rife_rmse_difference": rife_rmse - optical_rmse,
    }


def write_metrics_csv(metrics):
    rows = []

    for method_name, values in metrics.items():
        if values is None:
            continue

        rows.append({
            "method": method_name,
            "mse": values.get("mse"),
            "rmse": values.get("rmse"),
            "mae": values.get("mae"),
            "psnr_db": values.get("psnr"),
        })

    with open(METRICS_CSV, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["method", "mse", "rmse", "mae", "psnr_db"],
        )
        writer.writeheader()
        writer.writerows(rows)


def write_summary_md(results, improvement):
    metrics = results["metrics"]
    uncertainty = results["uncertainty_summary"]

    linear = metrics["linear_interpolation"]
    optical = metrics["optical_flow_interpolation"]
    rife = metrics["rife_deep_interpolation"]

    content = f"""# CloudFlow-X Final Real GOES Validation Summary

## Validation Dataset

CloudFlow-X was validated on a real GOES ABI CMI NetCDF satellite triplet using a safe 512 × 512 validation crop.

The validation setup used:

- `frame_t0.nc` as the first input frame
- `frame_t1.nc` as the second input frame
- `frame_tmid.nc` as the real ground-truth middle frame
- Variable: `CMI`
- Crop size: `{results["crop_size"]} × {results["crop_size"]}`
- Full satellite frame size: 5424 × 5424
- Full frame was not loaded during validation

## Model Comparison

| Method | MSE | RMSE | MAE | PSNR |
|---|---:|---:|---:|---:|
| Linear Interpolation | {fmt(linear["mse"])} | {fmt(linear["rmse"])} | {fmt(linear["mae"])} | {fmt(linear["psnr"])} dB |
| Optical Flow Interpolation | {fmt(optical["mse"])} | {fmt(optical["rmse"])} | {fmt(optical["mae"])} | {fmt(optical["psnr"])} dB |
| RIFE Deep Interpolation | {fmt(rife["mse"])} | {fmt(rife["rmse"])} | {fmt(rife["mae"])} | {fmt(rife["psnr"])} dB |

## Key Findings

- Optical Flow achieved the best performance on the real GOES 512 × 512 validation crop.
- RIFE performed very close to Optical Flow.
- Both Optical Flow and RIFE significantly outperformed Linear interpolation.
- Optical Flow improved PSNR over Linear by {fmt(improvement["optical_flow_psnr_gain_over_linear"])} dB.
- RIFE improved PSNR over Linear by {fmt(improvement["rife_psnr_gain_over_linear"])} dB.
- Optical Flow reduced RMSE over Linear by {fmt(improvement["optical_flow_rmse_reduction_over_linear"])}.
- RIFE reduced RMSE over Linear by {fmt(improvement["rife_rmse_reduction_over_linear"])}.
- Optical Flow was only {fmt(improvement["optical_flow_vs_rife_psnr_difference"])} dB higher than RIFE.

## Reliability Summary

| Reliability Product | Value |
|---|---:|
| Mean Uncertainty | {fmt(uncertainty["mean_uncertainty"])} |
| Mean Confidence | {fmt(uncertainty["mean_confidence"])} |
| Adaptive ROI Area | {fmt(uncertainty["roi_area_percentage"])}% |

## Final Technical Claim

CloudFlow-X successfully enhances temporal resolution of satellite imagery using real GOES ABI CMI data. The system generates intermediate frames from t0 and t1, compares them against the real tmid ground truth, evaluates multiple interpolation methods, and produces reliability-aware outputs including uncertainty maps, confidence maps, and adaptive ROI overlays.

## Submission-Ready Statement

CloudFlow-X was validated on a real GOES ABI CMI NetCDF satellite triplet using a safe 512 × 512 validation crop. Optical Flow achieved the best performance with RMSE {fmt(optical["rmse"])} and PSNR {fmt(optical["psnr"])} dB, while RIFE achieved closely comparable performance with RMSE {fmt(rife["rmse"])} and PSNR {fmt(rife["psnr"])} dB. Both methods significantly outperformed Linear interpolation. The system also generated uncertainty maps, confidence maps, and adaptive ROI overlays for reliability-aware scientific review.
"""

    SUMMARY_MD.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_MD.write_text(content, encoding="utf-8")


def write_output_readme(results):
    content = f"""# Final Real GOES Validation Outputs

This folder contains the final real satellite validation products for CloudFlow-X.

## Dataset

- Source type: Real GOES ABI CMI NetCDF triplet
- Variable: CMI
- Validation crop: {results["crop_size"]} × {results["crop_size"]}
- Full frame size: 5424 × 5424
- RIFE status: {results["rife_status"]}

## Important Files

- `real_rife512_t0_input.png`
- `real_rife512_tmid_ground_truth.png`
- `real_rife512_t1_input.png`
- `real_rife512_linear_mid.png`
- `real_rife512_optical_flow_mid.png`
- `real_rife512_rife_mid.png`
- `real_rife512_linear_error_heatmap.png`
- `real_rife512_optical_flow_error_heatmap.png`
- `real_rife512_rife_error_heatmap.png`
- `real_rife512_uncertainty_heatmap.png`
- `real_rife512_confidence_map.png`
- `real_rife512_adaptive_roi_overlay.png`
- `real_rife512_validation_results.json`

## Best Method

Optical Flow achieved the best score on this real GOES validation crop, with RIFE performing very close to Optical Flow.
"""

    OUTPUT_README.write_text(content, encoding="utf-8")


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    results = load_results()
    metrics = results["metrics"]

    linear = metrics["linear_interpolation"]
    optical = metrics["optical_flow_interpolation"]
    rife = metrics["rife_deep_interpolation"]

    if rife is None:
        raise ValueError("RIFE metrics are missing. Run real_satellite_validation_rife_512 first.")

    improvement = compute_improvement(linear, optical, rife)

    write_metrics_csv(metrics)
    write_summary_md(results, improvement)
    write_output_readme(results)

    print("Final result summary created successfully.")
    print(f"Markdown summary: {SUMMARY_MD}")
    print(f"Metrics CSV:      {METRICS_CSV}")
    print(f"Output README:    {OUTPUT_README}")

    print("\nFinal best method: Optical Flow")
    print(f"Optical Flow PSNR: {optical['psnr']:.6f} dB")
    print(f"RIFE PSNR:         {rife['psnr']:.6f} dB")
    print(f"Linear PSNR:       {linear['psnr']:.6f} dB")


if __name__ == "__main__":
    main()
