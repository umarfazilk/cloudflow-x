export const methods = [
  {
    id: "linear",
    name: "Linear Interpolation",
    short: "Linear",
    isBest: false,
    description: "Pixel-wise temporal averaging between real GOES ABI t0 and t1 frames. Used as the baseline reference.",
    metrics: { mse: 0.001586588, rmse: 0.039832, mae: 0.026990, psnr: 27.995257 },
    strengths: "Fast, deterministic, and stable baseline.",
    limitations: "Blurs moving cloud structures and weakens dynamic boundaries.",
    image: "/results/real_safe_linear_mid.png",
  },
  {
    id: "opticalFlow",
    name: "Optical Flow Interpolation",
    short: "Optical Flow",
    isBest: true,
    description: "Motion-aware interpolation using dense optical flow between real GOES ABI t0 and t1 frames. Best overall performer on 512Ã—512 GOES ABI CMI validation.",
    metrics: { mse: 0.000626299, rmse: 0.025026, mae: 0.016958, psnr: 32.032080 },
    strengths: "Best PSNR and lowest RMSE/MAE on real satellite data. Superior cloud boundary reconstruction.",
    limitations: "Depends on motion-field quality; may struggle in complex cloud deformation regions.",
    image: "/results/real_safe_optical_flow_mid.png",
  },
  {
    id: "rife",
    name: "RIFE Deep Interpolation",
    short: "RIFE",
    isBest: false,
    description: "Deep learning frame interpolation using RIFE network, exported via cached NPY method for GOES ABI CMI data. Close second to Optical Flow.",
    metrics: { mse: 0.000641001, rmse: 0.025318, mae: 0.017356, psnr: 31.931279 },
    strengths: "Near-optimal deep learning performance. Strong structural fidelity on satellite imagery.",
    limitations: "Requires cached NPY preprocessing step; slightly lower PSNR than Optical Flow on this dataset.",
    image: "/results/real_rife512_mid.png",
  },
];

export const metricMeta = [
  { key: "rmse", label: "RMSE", direction: "lower", unit: "" },
  { key: "mae",  label: "MAE",  direction: "lower", unit: "" },
  { key: "psnr", label: "PSNR", direction: "higher", unit: "dB" },
];

export const bestMethodSummary = [
  { metric: "Best PSNR",    method: "Optical Flow Interpolation", value: "32.032 dB" },
  { metric: "Lowest RMSE",  method: "Optical Flow Interpolation", value: "0.025026" },
  { metric: "PSNR Gain",    method: "Optical Flow over Linear",   value: "+4.037 dB" },
  { metric: "RIFE PSNR",    method: "RIFE Deep Interpolation",    value: "31.931 dB" },
];

export const uncertaintySummary = {
  meanUncertainty: 0.272161,
  meanConfidence: 0.727839,
  highUncertaintyArea: 1.000214,
  lowUncertaintyArea: 98.999786,
};

export const roiSummary = {
  roiAreaPercentage: 1.000214,
  highPriorityRegionCount: 1,
};

export const reliabilityMaps = [
  { id: "uncertainty", title: "Real GOES Uncertainty Heatmap", image: "/results/real_safe_uncertainty_heatmap.png", note: "Per-pixel uncertainty from motion and model disagreement." },
  { id: "confidence",  title: "Real GOES Confidence Map",      image: "/results/real_safe_confidence_map.png",    note: "Inverse reliability map showing higher-confidence regions." },
  { id: "disagreement",title: "Model Disagreement Map",        image: "/results/real_safe_model_disagreement.png",note: "Difference between Linear and Optical Flow outputs." },
  { id: "motion",      title: "Motion Map",                    image: "/results/real_safe_motion_map.png",        note: "Optical-flow motion magnitude from real satellite crop." },
];

export const roiMaps = [
  { id: "uncertainty", title: "Adaptive Priority Map",   image: "/results/real_safe_uncertainty_heatmap.png",  note: "Priority score derived from uncertainty and motion." },
  { id: "overlay",     title: "Adaptive ROI Overlay",    image: "/results/real_safe_adaptive_roi_overlay.png", note: "High-priority region overlaid on optical-flow output." },
  { id: "disagreement",title: "Model Disagreement Driver",image: "/results/real_safe_model_disagreement.png",  note: "Highlights where interpolation methods disagree." },
];

export const roiRegionTable = [
  { id: "GOES-ROI-001", area: "1.000%", priority: "High", driver: "Motion + uncertainty co-occurrence", status: "Flagged for review" },
];

export const dataProductImages = [
  { id: "t0",          title: "Real GOES Input Frame t0",          image: "/results/real_safe_t0_input.png",          tag: "Input" },
  { id: "gt",          title: "Ground Truth Middle Frame",          image: "/results/real_safe_tmid_ground_truth.png", tag: "Reference" },
  { id: "t1",          title: "Real GOES Input Frame t1",          image: "/results/real_safe_t1_input.png",          tag: "Input" },
  { id: "linear",      title: "Linear Interpolated Output",         image: "/results/real_safe_linear_mid.png",        tag: "Generated" },
  { id: "of",          title: "Optical Flow Interpolated Output",   image: "/results/real_safe_optical_flow_mid.png",  tag: "Best" },
  { id: "uncertainty", title: "Real GOES Uncertainty Heatmap",     image: "/results/real_safe_uncertainty_heatmap.png",tag: "Heatmap" },
];

export const scientificOutputs = [
  { id: "json-real", title: "Real GOES Safe Validation Results", file: "real_safe_validation_results.json",         format: "JSON", status: "available" },
  { id: "png-t0",    title: "Real GOES Input Frame t0",          file: "real_safe_t0_input.png",                    format: "PNG",  status: "available" },
  { id: "png-tmid",  title: "Ground Truth Middle Frame",          file: "real_safe_tmid_ground_truth.png",           format: "PNG",  status: "available" },
  { id: "png-of",    title: "Optical Flow Satellite Output",      file: "real_safe_optical_flow_mid.png",            format: "PNG",  status: "available" },
  { id: "png-uncertainty", title: "Uncertainty Heatmap",         file: "real_safe_uncertainty_heatmap.png",          format: "PNG",  status: "available" },
  { id: "png-roi",   title: "Adaptive ROI Overlay",              file: "real_safe_adaptive_roi_overlay.png",         format: "PNG",  status: "available" },
];

export const finalExports = [
  { id: "nc",   title: "Validation NetCDF",    file: "cloudflowx_final_real_goes_validation.nc",  format: "NetCDF",   ext: ".nc",  path: "/results/cloudflowx_final_real_goes_validation.nc" },
  { id: "h5",   title: "Validation HDF5",      file: "cloudflowx_final_real_goes_validation.h5",  format: "HDF5",     ext: ".h5",  path: "/results/cloudflowx_final_real_goes_validation.h5" },
  { id: "csv",  title: "Metrics CSV",           file: "cloudflowx_final_real_goes_metrics.csv",    format: "CSV",      ext: ".csv", path: "/results/cloudflowx_final_real_goes_metrics.csv" },
  { id: "json", title: "Summary JSON",          file: "cloudflowx_final_real_goes_summary.json",   format: "JSON",     ext: ".json",path: "/results/cloudflowx_final_real_goes_summary.json" },
];

export const pipelineStages = [
  "Upload Triplet",
  "Validate CMI/DQF",
  "Preprocess",
  "Interpolate",
  "Evaluate",
  "Export Products",
];

export const statusCards = [
  { id: "dataset",    title: "Dataset Mode",              value: "Real GOES ABI Â· 512Ã—512", detail: "Final validated CMI NetCDF triplet", tone: "green" },
  { id: "models",     title: "Model Suite",               value: "Linear Â· Optical Flow Â· RIFE", detail: "All three methods active and validated", tone: "blue" },
  { id: "validation", title: "Real Satellite Validation", value: "Completed Â· 512Ã—512",     detail: "t0 + t1 predicted against real tmid", tone: "green" },
  { id: "reliability",title: "Reliability Layer",         value: "Available",               detail: "Uncertainty, confidence, and ROI generated", tone: "green" },
  { id: "output",     title: "Scientific Output",         value: "NC Â· H5 Â· CSV Â· JSON",    detail: "Final export products ready", tone: "blue" },
];

export const kpiCards = [
  { id: "confidence", label: "Mean Confidence", value: "0.728", suffix: "",     accent: "green" },
  { id: "uncertainty",label: "Mean Uncertainty",value: "0.272", suffix: "",     accent: "amber" },
  { id: "roiArea",    label: "ROI Area",         value: "1.000", suffix: "%",   accent: "blue" },
  { id: "psnrBest",   label: "Best PSNR",        value: "32.032",suffix: " dB", accent: "teal" },
  { id: "bestMethod", label: "Best Method",       value: "Opt. Flow", suffix: "",accent: "green" },
];

