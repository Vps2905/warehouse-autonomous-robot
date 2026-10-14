from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    bbox: tuple[int, int, int, int]
    track_id: int | None = None
    distance_m: float | None = None
    occluded: bool = False


@dataclass(frozen=True)
class Telemetry:
    timestamp_s: float
    speed_mps: float
    yaw_rate_dps: float
    acceleration_mps2: float
    min_obstacle_m: float
    localization_confidence: float


@dataclass
class FrameRecord:
    frame_id: int
    image_path: Path
    telemetry: Telemetry
    detections: list[Detection] = field(default_factory=list)
    injected_event: str = "normal"


@dataclass
class ScoreBreakdown:
    frame_id: int
    total: float
    safety: float
    telemetry: float
    quality: float
    tracking: float
    novelty: float
    reasons: list[str]
    metrics: dict[str, Any]


@dataclass
class SelectedFrame:
    record: FrameRecord
    score: ScoreBreakdown
    episode_id: int

