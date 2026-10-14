from __future__ import annotations

import cv2
import numpy as np

from .models import FrameRecord, ScoreBreakdown


RISK_LABELS = {"person", "forklift", "pallet", "unknown_obstacle"}


def _clip(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return float(max(low, min(high, value)))


def _image_metrics(image: np.ndarray) -> tuple[float, float, np.ndarray]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur_variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    hist = cv2.calcHist([gray], [0], None, [32], [0, 256]).flatten()
    hist /= max(float(hist.sum()), 1.0)
    return blur_variance, brightness, hist


def score_frame(record: FrameRecord, previous_hist: np.ndarray | None) -> tuple[ScoreBreakdown, np.ndarray]:
    image = cv2.imread(str(record.image_path))
    if image is None:
        raise FileNotFoundError(record.image_path)
    height, width = image.shape[:2]
    blur_variance, brightness, hist = _image_metrics(image)

    reasons: list[str] = []
    safety = 0.0
    tracking = 0.0

    corridor_left, corridor_right = width * 0.32, width * 0.68
    for det in record.detections:
        x1, _, x2, _ = det.bbox
        center_x = (x1 + x2) / 2
        in_path = corridor_left <= center_x <= corridor_right
        if det.label in RISK_LABELS and in_path:
            proximity = 1.0 if det.distance_m is None else _clip((3.0 - det.distance_m) / 2.5, 0.0, 1.0)
            safety = max(safety, 55.0 + 45.0 * proximity)
            if det.distance_m is not None and det.distance_m < 1.5:
                reasons.append(f"{det.label} in path at {det.distance_m:.1f} m")
            else:
                reasons.append(f"{det.label} intersects planned path")
        if det.occluded or det.confidence < 0.55:
            tracking = max(tracking, 80.0 if det.occluded else 55.0)
            reasons.append(f"unstable {det.label} track")

    t = record.telemetry
    telemetry = 0.0
    if t.min_obstacle_m < 1.2:
        telemetry += 45.0
        reasons.append(f"clearance only {t.min_obstacle_m:.1f} m")
    if abs(t.yaw_rate_dps) > 45:
        telemetry += 25.0
        reasons.append("rapid yaw correction")
    if abs(t.acceleration_mps2) > 1.8:
        telemetry += 20.0
        reasons.append("abrupt acceleration/braking")
    if t.localization_confidence < 0.6:
        telemetry += 30.0
        reasons.append("low localization confidence")
    telemetry = _clip(telemetry)

    quality = 0.0
    if blur_variance < 55:
        quality += _clip((55 - blur_variance) * 1.8, 0, 75)
        reasons.append("motion blur")
    if brightness < 50:
        quality += _clip((50 - brightness) * 1.6, 0, 70)
        reasons.append("low light")
    elif brightness > 215:
        quality += _clip((brightness - 215) * 1.8, 0, 70)
        reasons.append("overexposure")
    quality = _clip(quality)

    novelty = 0.0
    if previous_hist is not None:
        distance = cv2.compareHist(previous_hist.astype(np.float32), hist.astype(np.float32), cv2.HISTCMP_BHATTACHARYYA)
        novelty = _clip(distance * 150.0)
        if novelty > 45:
            reasons.append("novel scene appearance")

    total = (
        0.35 * safety
        + 0.25 * telemetry
        + 0.15 * quality
        + 0.15 * tracking
        + 0.10 * novelty
    )
    if record.injected_event != "normal":
        # Never used in scoring; retained only for offline validation.
        pass

    result = ScoreBreakdown(
        frame_id=record.frame_id,
        total=round(total, 2),
        safety=round(safety, 2),
        telemetry=round(telemetry, 2),
        quality=round(quality, 2),
        tracking=round(tracking, 2),
        novelty=round(novelty, 2),
        reasons=list(dict.fromkeys(reasons)) or ["diversity sample"],
        metrics={"blur_variance": round(blur_variance, 2), "brightness": round(brightness, 2)},
    )
    return result, hist


def score_sequence(records: list[FrameRecord]) -> list[ScoreBreakdown]:
    scores: list[ScoreBreakdown] = []
    previous_hist: np.ndarray | None = None
    for record in records:
        score, previous_hist = score_frame(record, previous_hist)
        scores.append(score)
    return scores

