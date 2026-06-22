# CloudFlow-X

Uncertainty-Guided Satellite Frame Interpolation for INSAT Thermal Infrared Imagery.

CloudFlow-X is a hackathon prototype for ISRO Problem Statement 12: enhancing temporal resolution of geostationary satellite imagery using AI/ML-based optical flow and frame interpolation.

## Objective

Input two consecutive satellite thermal infrared frames and generate the missing intermediate frame.

Example:
- Input: frame at 00:00 and frame at 00:20
- Output: generated frame at 00:10

## Key Features

- NetCDF / HDF5 satellite data input support
- Thermal infrared frame preprocessing
- Linear interpolation baseline
- Optical-flow interpolation baseline
- RIFE-based deep interpolation planned
- MSE, PSNR, SSIM and edge-based evaluation metrics
- Error heatmap and uncertainty heatmap
- Streamlit dashboard for visualization
- Final INSAT-3DS/3DR TIR interpolation demo

## Current Status

Step 1: Project folder structure completed.
Step 2: GitHub-ready base files added.

## Team Note

Large satellite files, model weights, generated videos and outputs are intentionally ignored from GitHub. Only code, documentation, small samples and reproducible instructions should be pushed.
