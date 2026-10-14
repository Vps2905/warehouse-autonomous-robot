from __future__ import annotations

import numpy as np

from .models import Detection, FramePacket


class RedDefectDetector:
    """Simple real segmentation logic used in place of a downloaded ML model."""

    def __init__(self, red_threshold: int, dominance_margin: int, minimum_pixels: int) -> None:
        self.red_threshold = red_threshold
        self.dominance_margin = dominance_margin
        self.minimum_pixels = minimum_pixels

    def infer(self, packet: FramePacket) -> Detection:
        image = packet.image.astype(np.int16)
        red = image[:, :, 0]
        green = image[:, :, 1]
        blue = image[:, :, 2]
        mask = (
            (red >= self.red_threshold)
            & ((red - green) >= self.dominance_margin)
            & ((red - blue) >= self.dominance_margin)
        )
        ys, xs = np.nonzero(mask)
        pixels = int(mask.sum())
        if pixels < self.minimum_pixels:
            return Detection("normal", 1.0, pixels, None)

        bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        area_ratio = pixels / mask.size
        confidence = min(0.99, 0.70 + area_ratio * 6.0)
        return Detection("visual_defect", round(confidence, 3), pixels, bbox)

