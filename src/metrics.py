import numpy as np
from scipy.ndimage import sobel
from skimage.metrics import structural_similarity as ssim


def calculate_mse(prediction, ground_truth):
    """Mean Squared Error. Lower is better."""
    prediction = np.asarray(prediction, dtype=np.float32)
    ground_truth = np.asarray(ground_truth, dtype=np.float32)
    return float(np.mean((prediction - ground_truth) ** 2))


def calculate_rmse(prediction, ground_truth):
    """Root Mean Squared Error. Lower is better."""
    return float(np.sqrt(calculate_mse(prediction, ground_truth)))


def calculate_mae(prediction, ground_truth):
    """Mean Absolute Error. Lower is better."""
    prediction = np.asarray(prediction, dtype=np.float32)
    ground_truth = np.asarray(ground_truth, dtype=np.float32)
    return float(np.mean(np.abs(prediction - ground_truth)))


def calculate_psnr(prediction, ground_truth):
    """Peak Signal-to-Noise Ratio. Higher is better."""
    mse = calculate_mse(prediction, ground_truth)

    if mse == 0:
        return float("inf")

    ground_truth = np.asarray(ground_truth, dtype=np.float32)
    data_range = float(np.max(ground_truth) - np.min(ground_truth))

    if data_range == 0:
        data_range = 1.0

    psnr = 20 * np.log10(data_range / np.sqrt(mse))
    return float(psnr)


def calculate_ssim(prediction, ground_truth):
    """Structural Similarity Index. Higher is better."""
    prediction = np.asarray(prediction, dtype=np.float32)
    ground_truth = np.asarray(ground_truth, dtype=np.float32)

    data_range = float(np.max(ground_truth) - np.min(ground_truth))

    if data_range == 0:
        data_range = 1.0

    score = ssim(ground_truth, prediction, data_range=data_range)
    return float(score)


def gradient_magnitude(frame):
    """Calculate edge strength using Sobel gradients."""
    frame = np.asarray(frame, dtype=np.float32)

    grad_x = sobel(frame, axis=1)
    grad_y = sobel(frame, axis=0)

    return np.sqrt(grad_x ** 2 + grad_y ** 2)


def calculate_gradient_error(prediction, ground_truth):
    """
    Edge/gradient error.

    Useful for satellite imagery because cloud boundaries matter in
    cyclones, thunderstorms and fast-moving cloud systems.
    Lower is better.
    """
    pred_grad = gradient_magnitude(prediction)
    gt_grad = gradient_magnitude(ground_truth)

    return float(np.mean(np.abs(pred_grad - gt_grad)))


def calculate_edge_ssim(prediction, ground_truth):
    """
    SSIM applied on Sobel edge maps.

    This checks whether cloud boundaries are preserved.
    Higher is better.
    """
    pred_edges = gradient_magnitude(prediction)
    gt_edges = gradient_magnitude(ground_truth)

    data_range = float(np.max(gt_edges) - np.min(gt_edges))

    if data_range == 0:
        data_range = 1.0

    score = ssim(gt_edges, pred_edges, data_range=data_range)
    return float(score)


def absolute_error_map(prediction, ground_truth):
    """Pixel-wise absolute error map."""
    prediction = np.asarray(prediction, dtype=np.float32)
    ground_truth = np.asarray(ground_truth, dtype=np.float32)

    return np.abs(prediction - ground_truth)


def calculate_all_metrics(prediction, ground_truth):
    """Calculate all M6 evaluation metrics."""
    return {
        "mse": calculate_mse(prediction, ground_truth),
        "rmse": calculate_rmse(prediction, ground_truth),
        "mae": calculate_mae(prediction, ground_truth),
        "psnr": calculate_psnr(prediction, ground_truth),
        "ssim": calculate_ssim(prediction, ground_truth),
        "gradient_error": calculate_gradient_error(prediction, ground_truth),
        "edge_ssim": calculate_edge_ssim(prediction, ground_truth),
    }