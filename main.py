import numpy as np

from src.pipeline import run_interpolation_pipeline


def create_synthetic_cloud_frame(
    size=256,
    shift_x=0,
    shift_y=0,
    growth=1.0,
    noise_seed=42,
):
    """
    Create a synthetic cloud-like grayscale satellite frame.

    This is not real satellite data.
    It is used only to test our interpolation pipeline before real GOES/INSAT data.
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

    plume = np.exp(
        -(
            ((x - (70 + shift_x)) ** 2) / (2 * 80**2)
            + ((y - (185 + shift_y)) ** 2) / (2 * 14**2)
        )
    )
    frame += 0.45 * plume

    frame = frame * growth

    noise = rng.normal(0, 0.01, size=(size, size)).astype(np.float32)
    frame = frame + noise

    frame = frame - np.min(frame)
    frame = frame / (np.max(frame) + 1e-8)

    return frame.astype(np.float32)


def main():
    print("CloudFlow-X M5 Baseline Pipeline Demo Started")

    frame_t0 = create_synthetic_cloud_frame(
        shift_x=0,
        shift_y=0,
        growth=1.00,
        noise_seed=1,
    )

    frame_gt_mid = create_synthetic_cloud_frame(
        shift_x=8,
        shift_y=5,
        growth=1.04,
        noise_seed=2,
    )

    frame_t1 = create_synthetic_cloud_frame(
        shift_x=16,
        shift_y=10,
        growth=1.08,
        noise_seed=3,
    )

    run_interpolation_pipeline(
        frame0=frame_t0,
        frame1=frame_t1,
        ground_truth=frame_gt_mid,
        output_dir="data/outputs",
        prefix="m5_synthetic",
        target_size=(256, 256),
    )

    print("\nCloudFlow-X M5 Baseline Pipeline Demo Completed")


if __name__ == "__main__":
    main()