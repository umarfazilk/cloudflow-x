from pathlib import Path
import json
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt


def ensure_dir(path):
    """Create a folder if it does not already exist."""
    Path(path).mkdir(parents=True, exist_ok=True)


def normalize_to_uint8(frame):
    """
    Convert a 2D scientific frame into 0-255 uint8 for visualization.

    Important:
    This is only for saving/showing images.
    Do not use this as the final scientific data.
    """
    frame = np.asarray(frame, dtype=np.float32)

    valid = np.isfinite(frame)
    if not np.any(valid):
        return np.zeros(frame.shape, dtype=np.uint8)

    valid_values = frame[valid]
    low, high = np.percentile(valid_values, [1, 99])

    if high <= low:
        low = float(np.min(valid_values))
        high = float(np.max(valid_values))

    if high == low:
        return np.zeros(frame.shape, dtype=np.uint8)

    clipped = np.clip(frame, low, high)
    normalized = (clipped - low) / (high - low)
    return (normalized * 255).astype(np.uint8)


def save_gray_image(frame, output_path):
    """Save a 2D frame as grayscale PNG."""
    output_path = Path(output_path)
    ensure_dir(output_path.parent)

    image = normalize_to_uint8(frame)
    Image.fromarray(image, mode="L").save(output_path)


def save_heatmap(frame, output_path, title=None):
    """Save a 2D error/uncertainty frame as a heatmap PNG."""
    output_path = Path(output_path)
    ensure_dir(output_path.parent)

    plt.figure(figsize=(5, 4))
    plt.imshow(frame, cmap="inferno")
    plt.axis("off")
    plt.colorbar(fraction=0.046, pad=0.04)

    if title:
        plt.title(title)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def save_json(data, output_path):
    """Save dictionary data as JSON."""
    output_path = Path(output_path)
    ensure_dir(output_path.parent)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)