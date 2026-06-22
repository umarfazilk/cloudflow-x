from pathlib import Path
import sys

import cv2
import numpy as np
import torch

from src.utils import normalize_to_uint8


RIFE_DIR = Path("external/ECCV2022-RIFE")
RIFE_TRAIN_LOG_DIR = RIFE_DIR / "train_log"


def get_device():
    """
    Select GPU if available, otherwise CPU.
    """
    if torch.cuda.is_available():
        return torch.device("cuda")

    return torch.device("cpu")


def check_rife_repository():
    """
    Check whether the external RIFE repository exists.
    """
    required_paths = [
        RIFE_DIR,
        RIFE_DIR / "inference_img.py",
        RIFE_DIR / "model",
    ]

    status = {
        "rife_dir": str(RIFE_DIR),
        "exists": RIFE_DIR.exists(),
        "required_files_ok": all(path.exists() for path in required_paths),
        "missing_paths": [str(path) for path in required_paths if not path.exists()],
    }

    return status


def check_rife_weights():
    """
    Check whether pretrained RIFE weights are available.

    Official RIFE usage expects pretrained model files under train_log/.
    """
    if not RIFE_TRAIN_LOG_DIR.exists():
        return {
            "weights_dir": str(RIFE_TRAIN_LOG_DIR),
            "exists": False,
            "weight_files": [],
            "ready": False,
        }

    weight_files = []
    for pattern in ["*.pkl", "*.pth", "*.pt"]:
        weight_files.extend(RIFE_TRAIN_LOG_DIR.glob(pattern))

    return {
        "weights_dir": str(RIFE_TRAIN_LOG_DIR),
        "exists": True,
        "weight_files": [str(path) for path in weight_files],
        "ready": len(weight_files) > 0,
    }


def frame_to_rife_rgb(frame):
    """
    Convert single-channel satellite frame to RGB uint8 image.

    RIFE expects normal image-like input.
    Our satellite thermal frame is single channel, so we repeat it into 3 channels.
    """
    gray = normalize_to_uint8(frame)
    rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    return rgb


def rgb_to_single_channel(rgb_image):
    """
    Convert RIFE RGB output back to single-channel normalized frame.
    """
    rgb_image = np.asarray(rgb_image)

    if rgb_image.ndim == 3:
        gray = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2GRAY)
    else:
        gray = rgb_image

    normalized = gray.astype(np.float32) / 255.0
    return normalized


def rife_environment_report():
    """
    Print RIFE and PyTorch readiness report.
    """
    repo_status = check_rife_repository()
    weight_status = check_rife_weights()
    device = get_device()

    print("CloudFlow-X M9 RIFE Environment Report")
    print("=" * 60)

    print("\nPyTorch")
    print("-" * 60)
    print(f"Torch version: {torch.__version__}")
    print(f"CUDA available: {torch.cuda.is_available()}")
    print(f"Selected device: {device}")

    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    print("\nRIFE Repository")
    print("-" * 60)
    print(f"RIFE path: {repo_status['rife_dir']}")
    print(f"Repository exists: {repo_status['exists']}")
    print(f"Required files OK: {repo_status['required_files_ok']}")

    if repo_status["missing_paths"]:
        print("Missing paths:")
        for path in repo_status["missing_paths"]:
            print(f"- {path}")

    print("\nRIFE Weights")
    print("-" * 60)
    print(f"Weights folder: {weight_status['weights_dir']}")
    print(f"Weights folder exists: {weight_status['exists']}")
    print(f"Weights ready: {weight_status['ready']}")

    if weight_status["weight_files"]:
        print("Detected weight files:")
        for path in weight_status["weight_files"]:
            print(f"- {path}")
    else:
        print("No RIFE weight files found yet.")

    print("\nCurrent M9 Status")
    print("-" * 60)

    if repo_status["required_files_ok"] and weight_status["ready"]:
        print("RIFE repository and weights are ready for model inference.")
    elif repo_status["required_files_ok"] and not weight_status["ready"]:
        print("RIFE repository is ready, but pretrained weights are missing.")
        print("Next step: download RIFE pretrained model files and place them inside external/ECCV2022-RIFE/train_log/")
    else:
        print("RIFE repository is not ready. Clone the repo into external/ECCV2022-RIFE first.")


def placeholder_rife_interpolation(frame0, frame1, alpha=0.5):
    """
    Temporary safe placeholder.

    This does NOT run actual RIFE yet.
    It gives a simple average output so our pipeline will not break while
    we prepare the official RIFE weights.

    Actual RIFE inference will replace this function in the next M9 step.
    """
    frame0 = np.asarray(frame0, dtype=np.float32)
    frame1 = np.asarray(frame1, dtype=np.float32)

    return (1.0 - alpha) * frame0 + alpha * frame1


if __name__ == "__main__":
    rife_environment_report()