from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

import numpy as np


class SystemState(str, Enum):
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    DEGRADED = "DEGRADED"
    RECOVERING = "RECOVERING"
    STOPPED = "STOPPED"


@dataclass(frozen=True)
class FramePacket:
    frame_id: int
    timestamp_s: float
    image: np.ndarray


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    pixel_count: int
    bbox_xyxy: Optional[tuple[int, int, int, int]]


@dataclass(frozen=True)
class HealthResult:
    healthy: bool
    code: str
    brightness: float | None = None

