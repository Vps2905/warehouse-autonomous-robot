from __future__ import annotations

import time

import numpy as np

from .models import FramePacket


class CameraTimeout(RuntimeError):
    pass


class SyntheticCamera:
    """Deterministic camera simulator with dropout, low-light and defect injection."""

    def __init__(
        self,
        width: int = 160,
        height: int = 120,
        dropout_frames: set[int] | None = None,
        low_light_frames: set[int] | None = None,
        defect_frames: set[int] | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.dropout_frames = dropout_frames or set()
        self.low_light_frames = low_light_frames or set()
        self.defect_frames = defect_frames or set()

    def read(self, frame_id: int) -> FramePacket:
        if frame_id in self.dropout_frames:
            raise CameraTimeout(f"camera timeout at frame {frame_id}")

        level = 18 if frame_id in self.low_light_frames else 105
        image = np.full((self.height, self.width, 3), level, dtype=np.uint8)

        # Add a stable reference patch to make the frame non-uniform.
        image[8:20, 8:36] = np.array([80, 110, 140], dtype=np.uint8)

        if frame_id in self.defect_frames:
            image[45:70, 65:100] = np.array([240, 25, 20], dtype=np.uint8)

        return FramePacket(frame_id=frame_id, timestamp_s=time.time(), image=image)

