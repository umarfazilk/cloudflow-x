export const completedMilestones = [
  { id: "M0",  title: "Project Foundation",        detail: "Repository, environment, and module scaffolding." },
  { id: "M1",  title: "GitHub + Environment",      detail: "Version control, dependency pinning, CI-ready structure." },
  { id: "M2",  title: "Initial Simulation Demo",   detail: "Simulation frame triplets for early pipeline testing." },
  { id: "M3",  title: "NetCDF/HDF5 Reader",        detail: "Scientific data ingestion for satellite-format inputs." },
  { id: "M4",  title: "Preprocessing",             detail: "Frame normalization, alignment, and quality filtering." },
  { id: "M5",  title: "Baselines",                 detail: "Linear and optical flow interpolation baselines." },
  { id: "M6",  title: "Metrics",                   detail: "MSE, RMSE, MAE, PSNR, SSIM, Gradient Error, Edge SSIM." },
  { id: "M7",  title: "Dashboard v1",              detail: "Visualization layer for results, metrics, reliability maps." },
  { id: "M8",  title: "NetCDF Writer",             detail: "Scientific-format export of interpolated outputs." },
  { id: "M9",  title: "RIFE Integration",          detail: "Deep learning interpolation — active via cached NPY export." },
  { id: "M10", title: "Uncertainty + Confidence",  detail: "Per-pixel reliability scoring across all methods." },
  { id: "ROI", title: "Adaptive ROI",              detail: "High-priority region detection from uncertainty and motion." },
  { id: "M11", title: "512×512 Final Validation",  detail: "Real GOES ABI CMI validation — Optical Flow PSNR 32.032 dB." },
  { id: "M12", title: "Scientific Exports",        detail: "NetCDF, HDF5, CSV, JSON export products generated." },
];

export const upcomingMilestones = [
  { id: "M13", title: "Backend Processing API",    detail: "FastAPI endpoint /api/process-uploaded-triplet for end-to-end pipeline trigger." },
  { id: "M14", title: "Report & Demo Video",       detail: "Final technical report, demonstration video, and BAH submission packaging." },
];
