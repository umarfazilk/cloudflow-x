from pathlib import Path

import numpy as np

from src.baselines import linear_interpolation, optical_flow_interpolation
from src.metrics import calculate_all_metrics, absolute_error_map
from src.utils import save_gray_image, save_heatmap, save_json, ensure_dir


OUTPUT_DIR = Path("data/outputs")


def create_synthetic_cloud_frame(size=256, shift_x=0, shift_y=0, growth=1.0, noise_seed=42):
    """
    Create a synthetic cloud-like grayscale satellite frame.

    This is not real satellite data.
    It is used only to test our full interpolation pipeline before M3.
    """
    rng = np.random.default_rng(noise_seed)

    y, x = np.meshgrid(
        np.linspace(0, size - 1, size),
        np.linspace(0, size - 1, size),
        indexing="ij",
    )

    cloud_blobs = [
        (70, 80, 28, 1.00),
        (130, 120, 42, 0.85),
        (185, 70, 35, 0.70),
        (160, 180, 48, 0.65),
    ]

    frame = np.zeros((size, size), dtype=np.float32)

    for center_x, center_y, sigma, amplitude in cloud_blobs:
        moved_x = center_x + shift_x
        moved_y = center_y + shift_y

        blob = amplitude * np.exp(
            -(((x - moved_x) ** 2 + (y - moved_y) ** 2) / (2 * sigma ** 2))
        )
        frame += blob

    # Add one elongated plume-like feature
    plume = np.exp(-(((x - (70 + shift_x)) ** 2) / (2 * 80 ** 2) + ((y - (185 + shift_y)) ** 2) / (2 * 14 ** 2)))
    frame += 0.45 * plume

    # Simulate slight cloud growth or dissipation
    frame = frame * growth

    # Add very small noise to imitate sensor texture
    noise = rng.normal(0, 0.01, size=(size, size)).astype(np.float32)
    frame = frame + noise

    # Normalize to 0-1 range
    frame = frame - np.min(frame)
    frame = frame / (np.max(frame) + 1e-8)

    return frame.astype(np.float32)


def print_metrics(method_name, metrics):
    """Print metrics cleanly in terminal."""
    print(f"\n{method_name} Metrics")
    print("-" * 40)

    for key, value in metrics.items():
        print(f"{key}: {value:.6f}")


def main():
    print("CloudFlow-X Synthetic Demo Started")
    ensure_dir(OUTPUT_DIR)

    # Create synthetic frame triplet
    frame_t0 = create_synthetic_cloud_frame(shift_x=0, shift_y=0, growth=1.00, noise_seed=1)
    frame_gt_mid = create_synthetic_cloud_frame(shift_x=8, shift_y=5, growth=1.04, noise_seed=2)
    frame_t1 = create_synthetic_cloud_frame(shift_x=16, shift_y=10, growth=1.08, noise_seed=3)

    # Run baseline interpolation models
    linear_mid = linear_interpolation(frame_t0, frame_t1, alpha=0.5)
    optical_flow_mid, flow_vectors = optical_flow_interpolation(
        frame_t0,
        frame_t1,
        alpha=0.5,
        return_flow=True,
    )

    # Calculate metrics against synthetic ground truth
    linear_metrics = calculate_all_metrics(linear_mid, frame_gt_mid)
    optical_flow_metrics = calculate_all_metrics(optical_flow_mid, frame_gt_mid)

    all_metrics = {
        "linear_interpolation": linear_metrics,
        "optical_flow_interpolation": optical_flow_metrics,
    }

    # Calculate error heatmaps
    linear_error = absolute_error_map(linear_mid, frame_gt_mid)
    optical_flow_error = absolute_error_map(optical_flow_mid, frame_gt_mid)

    # Calculate motion magnitude map
    motion_magnitude = np.sqrt(flow_vectors[..., 0] ** 2 + flow_vectors[..., 1] ** 2)

    # Save images
    save_gray_image(frame_t0, OUTPUT_DIR / "synthetic_t0.png")
    save_gray_image(frame_t1, OUTPUT_DIR / "synthetic_t1.png")
    save_gray_image(frame_gt_mid, OUTPUT_DIR / "synthetic_ground_truth_mid.png")
    save_gray_image(linear_mid, OUTPUT_DIR / "linear_interpolation.png")
    save_gray_image(optical_flow_mid, OUTPUT_DIR / "optical_flow_interpolation.png")

    # Save heatmaps
    save_heatmap(linear_error, OUTPUT_DIR / "linear_error_heatmap.png", title="Linear Error Heatmap")
    save_heatmap(optical_flow_error, OUTPUT_DIR / "optical_flow_error_heatmap.png", title="Optical Flow Error Heatmap")
    save_heatmap(motion_magnitude, OUTPUT_DIR / "motion_magnitude_map.png", title="Optical Flow Motion Magnitude")

    # Save metrics
    save_json(all_metrics, OUTPUT_DIR / "metrics.json")

    # Print result summary
    print_metrics("Linear Interpolation", linear_metrics)
    print_metrics("Optical Flow Interpolation", optical_flow_metrics)

    print("\nOutputs saved in:", OUTPUT_DIR)
    print("CloudFlow-X Synthetic Demo Completed Successfully")


if __name__ == "__main__":
    main()