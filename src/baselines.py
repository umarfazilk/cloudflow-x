import cv2
import numpy as np

from src.utils import normalize_to_uint8


def linear_interpolation(frame0, frame1, alpha=0.5):
    """
    Simple baseline interpolation.

    alpha = 0.5 gives the middle frame.
    """
    frame0 = np.asarray(frame0, dtype=np.float32)
    frame1 = np.asarray(frame1, dtype=np.float32)

    return (1.0 - alpha) * frame0 + alpha * frame1


def estimate_farneback_flow(frame0, frame1):
    """
    Estimate optical flow from frame0 to frame1 using OpenCV Farneback method.
    """
    img0 = normalize_to_uint8(frame0)
    img1 = normalize_to_uint8(frame1)

    flow = cv2.calcOpticalFlowFarneback(
        img0,
        img1,
        None,
        pyr_scale=0.5,
        levels=4,
        winsize=25,
        iterations=5,
        poly_n=7,
        poly_sigma=1.5,
        flags=0,
    )

    return flow.astype(np.float32)


def warp_frame(frame, flow, scale):
    """
    Warp a frame using optical flow.

    This is a practical baseline warping method for our first prototype.
    """
    frame = np.asarray(frame, dtype=np.float32)
    height, width = frame.shape

    grid_x, grid_y = np.meshgrid(
        np.arange(width, dtype=np.float32),
        np.arange(height, dtype=np.float32),
    )

    map_x = grid_x - scale * flow[..., 0]
    map_y = grid_y - scale * flow[..., 1]

    warped = cv2.remap(
        frame,
        map_x,
        map_y,
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT,
    )

    return warped


def optical_flow_interpolation(frame0, frame1, alpha=0.5, return_flow=False):
    """
    Optical-flow-based middle frame generation.

    Steps:
    1. Estimate motion from frame0 to frame1.
    2. Estimate motion from frame1 to frame0.
    3. Warp both frames toward the middle.
    4. Blend both warped frames.
    """
    frame0 = np.asarray(frame0, dtype=np.float32)
    frame1 = np.asarray(frame1, dtype=np.float32)

    flow_0_to_1 = estimate_farneback_flow(frame0, frame1)
    flow_1_to_0 = estimate_farneback_flow(frame1, frame0)

    middle_from_0 = warp_frame(frame0, flow_0_to_1, alpha)
    middle_from_1 = warp_frame(frame1, flow_1_to_0, 1.0 - alpha)

    middle = (1.0 - alpha) * middle_from_0 + alpha * middle_from_1

    if return_flow:
        return middle, flow_0_to_1

    return middle