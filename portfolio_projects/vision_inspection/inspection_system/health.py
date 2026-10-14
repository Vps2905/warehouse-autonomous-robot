from __future__ import annotations

import numpy as np

from .models import FramePacket, HealthResult


class HealthMonitor:
    def __init__(self, brightness_min: float, recovery_good_frames: int) -> None:
        self.brightness_min = brightness_min
        self.recovery_good_frames = recovery_good_frames
        self.consecutive_good_frames = 0

    def record_failure(self, code: str) -> HealthResult:
        self.consecutive_good_frames = 0
        return HealthResult(False, code)

    def validate(self, packet: FramePacket) -> HealthResult:
        brightness = float(np.mean(packet.image))
        if brightness < self.brightness_min:
            self.consecutive_good_frames = 0
            return HealthResult(False, "LOW_LIGHT", round(brightness, 2))
        self.consecutive_good_frames += 1
        return HealthResult(True, "OK", round(brightness, 2))

    @property
    def recovery_ready(self) -> bool:
        return self.consecutive_good_frames >= self.recovery_good_frames

