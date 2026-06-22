from pathlib import Path
import importlib
import sys

import cv2
import numpy as np
import torch
import torch.nn.functional as F

from src.utils import normalize_to_uint8, save_gray_image, ensure_dir


RIFE_DIR = Path("external/ECCV2022-RIFE")
RIFE_TRAIN_LOG_DIR = RIFE_DIR / "train_log"

_MODEL_CACHE = None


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

    We are using RIFE_trained_model_v3.6.
    Expected important files:
    - flownet.pkl
    - IFNet_HDv3.py
    - RIFE_HDv3.py
    """
    expected_files = [
        RIFE_TRAIN_LOG_DIR / "flownet.pkl",
        RIFE_TRAIN_LOG_DIR / "IFNet_HDv3.py",
        RIFE_TRAIN_LOG_DIR / "RIFE_HDv3.py",
    ]

    weight_files = []
    if RIFE_TRAIN_LOG_DIR.exists():
        for pattern in ["*.pkl", "*.pth", "*.pt"]:
            weight_files.extend(RIFE_TRAIN_LOG_DIR.glob(pattern))

    return {
        "weights_dir": str(RIFE_TRAIN_LOG_DIR),
        "exists": RIFE_TRAIN_LOG_DIR.exists(),
        "expected_files_ok": all(path.exists() for path in expected_files),
        "missing_expected_files": [str(path) for path in expected_files if not path.exists()],
        "weight_files": [str(path) for path in weight_files],
        "ready": RIFE_TRAIN_LOG_DIR.exists()
        and all(path.exists() for path in expected_files)
        and len(weight_files) > 0,
    }


def add_rife_paths_to_python():
    """
    Add RIFE folders to Python import path.

    This allows Python to import files from:
    external/ECCV2022-RIFE
    external/ECCV2022-RIFE/train_log
    """
    rife_dir_str = str(RIFE_DIR.resolve())
    train_log_str = str(RIFE_TRAIN_LOG_DIR.resolve())

    if rife_dir_str not in sys.path:
        sys.path.insert(0, rife_dir_str)

    if train_log_str not in sys.path:
        sys.path.insert(0, train_log_str)


def load_rife_model():
    """
    Load RIFE v3.6 model from train_log.

    Returns a cached model so we do not reload weights every time.
    """
    global _MODEL_CACHE

    if _MODEL_CACHE is not None:
        return _MODEL_CACHE

    repo_status = check_rife_repository()
    weight_status = check_rife_weights()

    if not repo_status["required_files_ok"]:
        raise FileNotFoundError(
            "RIFE repository is not ready. "
            "Expected repo at external/ECCV2022-RIFE."
        )

    if not weight_status["ready"]:
        raise FileNotFoundError(
            "RIFE weights are not ready. "
            "Place flownet.pkl, IFNet_HDv3.py and RIFE_HDv3.py inside "
            "external/ECCV2022-RIFE/train_log."
        )

    add_rife_paths_to_python()

    print("Loading RIFE model from train_log...")

    rife_module = importlib.import_module("RIFE_HDv3")
    Model = getattr(rife_module, "Model")

    model = Model()

    # RIFE expects the directory containing flownet.pkl
    model.load_model(str(RIFE_TRAIN_LOG_DIR), -1)
    model.eval()
    model.device()

    _MODEL_CACHE = model

    print("RIFE model loaded successfully.")

    return model


def frame_to_rife_tensor(frame, device):
    """
    Convert a single-channel satellite-like frame into a RIFE tensor.

    Input:
    - frame: 2D numpy array

    Output:
    - tensor: shape [1, 3, H, W], float32, range 0 to 1
    """
    gray_uint8 = normalize_to_uint8(frame)
    rgb_uint8 = cv2.cvtColor(gray_uint8, cv2.COLOR_GRAY2RGB)

    tensor = torch.from_numpy(rgb_uint8).float()
    tensor = tensor.permute(2, 0, 1).unsqueeze(0)
    tensor = tensor / 255.0
    tensor = tensor.to(device)

    return tensor


def pad_rife_tensor(tensor, divisor=32):
    """
    Pad tensor height and width to a multiple of 32.

    RIFE works better when image size is divisible by 32.
    """
    _, _, height, width = tensor.shape

    padded_height = ((height - 1) // divisor + 1) * divisor
    padded_width = ((width - 1) // divisor + 1) * divisor

    padding = (
        0,
        padded_width - width,
        0,
        padded_height - height,
    )

    padded_tensor = F.pad(tensor, padding)

    return padded_tensor, height, width


def rife_tensor_to_single_channel(tensor, original_height, original_width):
    """
    Convert RIFE output tensor back to single-channel normalized frame.
    """
    tensor = tensor[:, :, :original_height, :original_width]
    tensor = tensor.detach().float().cpu().clamp(0, 1)

    image = tensor[0].permute(1, 2, 0).numpy()
    image_uint8 = (image * 255.0).astype(np.uint8)

    gray = cv2.cvtColor(image_uint8, cv2.COLOR_RGB2GRAY)
    normalized_gray = gray.astype(np.float32) / 255.0

    return normalized_gray


def rife_interpolation(frame0, frame1, alpha=0.5):
    """
    Generate an intermediate frame using RIFE.

    Current practical implementation:
    - Uses RIFE midpoint interpolation.
    - alpha is kept for future extension.
    - For now alpha=0.5 is expected.

    Returns:
    - single-channel normalized interpolated frame
    """
    if alpha != 0.5:
        print(
            "Warning: Current RIFE wrapper supports midpoint interpolation best. "
            "Using RIFE midpoint output."
        )

    device = get_device()
    model = load_rife_model()

    img0 = frame_to_rife_tensor(frame0, device)
    img1 = frame_to_rife_tensor(frame1, device)

    img0, original_height, original_width = pad_rife_tensor(img0)
    img1, _, _ = pad_rife_tensor(img1)

    with torch.no_grad():
        try:
            prediction = model.inference(img0, img1, scale=1.0)
        except TypeError:
            prediction = model.inference(img0, img1)

    output = rife_tensor_to_single_channel(
        prediction,
        original_height,
        original_width,
    )

    return output.astype(np.float32)


def create_rife_demo_frames(size=256):
    """
    Create two simple synthetic satellite-like frames for standalone RIFE testing.
    """
    y, x = np.meshgrid(
        np.linspace(0, size - 1, size),
        np.linspace(0, size - 1, size),
        indexing="ij",
    )

    frame0 = np.exp(-(((x - 90) ** 2 + (y - 120) ** 2) / (2 * 35**2)))
    frame0 += 0.65 * np.exp(-(((x - 160) ** 2 + (y - 80) ** 2) / (2 * 45**2)))

    frame1 = np.exp(-(((x - 115) ** 2 + (y - 138) ** 2) / (2 * 35**2)))
    frame1 += 0.65 * np.exp(-(((x - 182) ** 2 + (y - 95) ** 2) / (2 * 45**2)))

    frame0 = frame0 - np.min(frame0)
    frame0 = frame0 / (np.max(frame0) + 1e-8)

    frame1 = frame1 - np.min(frame1)
    frame1 = frame1 / (np.max(frame1) + 1e-8)

    return frame0.astype(np.float32), frame1.astype(np.float32)


def run_rife_demo():
    """
    Run a standalone RIFE inference demo.

    This confirms that:
    - PyTorch works
    - GPU works
    - RIFE repo is importable
    - RIFE weights are loaded
    - RIFE can generate an intermediate frame
    """
    print("CloudFlow-X M9 RIFE Standalone Demo Started")

    output_dir = Path("data/outputs")
    ensure_dir(output_dir)

    frame0, frame1 = create_rife_demo_frames(size=256)

    save_gray_image(frame0, output_dir / "m9_rife_demo_t0.png")
    save_gray_image(frame1, output_dir / "m9_rife_demo_t1.png")

    rife_mid = rife_interpolation(frame0, frame1, alpha=0.5)

    save_gray_image(rife_mid, output_dir / "m9_rife_demo_mid.png")

    print("\nRIFE demo output saved:")
    print(output_dir / "m9_rife_demo_t0.png")
    print(output_dir / "m9_rife_demo_t1.png")
    print(output_dir / "m9_rife_demo_mid.png")

    print("\nCloudFlow-X M9 RIFE Standalone Demo Completed Successfully")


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
    print(f"Expected files OK: {weight_status['expected_files_ok']}")
    print(f"Weights ready: {weight_status['ready']}")

    if weight_status["missing_expected_files"]:
        print("Missing expected files:")
        for path in weight_status["missing_expected_files"]:
            print(f"- {path}")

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
    else:
        print("RIFE repository is not ready.")


if __name__ == "__main__":
    rife_environment_report()

    if check_rife_repository()["required_files_ok"] and check_rife_weights()["ready"]:
        print("\nStarting standalone RIFE inference test...\n")
        run_rife_demo()