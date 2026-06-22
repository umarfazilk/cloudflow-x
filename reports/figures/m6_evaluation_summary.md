# CloudFlow-X M6 Evaluation Summary

## Compared Methods

- linear_interpolation
- optical_flow_interpolation
- rife_deep_interpolation

## Metrics Table

| method                     |         mse |      rmse |        mae |    psnr |     ssim |   gradient_error |   edge_ssim |
|:---------------------------|------------:|----------:|-----------:|--------:|---------:|-----------------:|------------:|
| linear_interpolation       | 0.000186695 | 0.0136636 | 0.0107719  | 37.2887 | 0.939299 |        0.0249506 |   0.101384  |
| optical_flow_interpolation | 0.00017735  | 0.0133173 | 0.010574   | 37.5117 | 0.940866 |        0.0246739 |   0.105275  |
| rife_deep_interpolation    | 0.000112493 | 0.0106063 | 0.00842332 | 39.4887 | 0.937449 |        0.0263423 |   0.0889519 |

## Best Performing Method

Best method: **optical_flow_interpolation**

Reason: highest SSIM

## Metric Meaning

- MSE / RMSE / MAE: lower is better.
- PSNR: higher is better.
- SSIM: higher is better.
- Gradient Error: lower is better; checks cloud-edge quality.
- Edge SSIM: higher is better; checks structural similarity of cloud boundaries.

## Note

This M6 evaluation uses synthetic satellite-like frames. The same evaluation pipeline will later be applied to real GOES/Himawari/INSAT frames.