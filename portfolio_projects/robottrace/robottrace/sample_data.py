from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import cv2
import numpy as np


WIDTH, HEIGHT = 960, 540


def _box(x: int, y: int, w: int, h: int) -> list[int]:
    return [x, y, x + w, y + h]


def generate_sample_dataset(root: Path, count: int = 120) -> None:
    frames_dir = root / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    telemetry_rows: list[dict[str, object]] = []
    detection_rows: list[dict[str, object]] = []

    for frame_id in range(count):
        rng = np.random.default_rng(frame_id + 11)
        image = np.full((HEIGHT, WIDTH, 3), (68, 72, 78), dtype=np.uint8)

        # Warehouse floor and perspective lanes.
        cv2.rectangle(image, (0, 300), (WIDTH, HEIGHT), (105, 105, 100), -1)
        cv2.line(image, (WIDTH // 2, 290), (230, HEIGHT), (220, 220, 190), 4)
        cv2.line(image, (WIDTH // 2, 290), (730, HEIGHT), (220, 220, 190), 4)
        for x in (70, 185, 780, 895):
            cv2.rectangle(image, (x - 28, 100), (x + 28, 380), (42, 65, 98), -1)
            for y in range(140, 360, 55):
                cv2.line(image, (x - 28, y), (x + 28, y), (120, 150, 175), 3)

        event = "normal"
        detections: list[dict[str, object]] = []
        min_obstacle = 3.8
        yaw_rate = 4.0 * math.sin(frame_id / 9)
        acceleration = 0.15 * math.sin(frame_id / 6)
        localization = 0.94
        speed = 0.75

        # Ordinary pallet present in most frames, outside the path.
        pallet = _box(125 + int(8 * math.sin(frame_id / 7)), 330, 120, 80)
        cv2.rectangle(image, (pallet[0], pallet[1]), (pallet[2], pallet[3]), (45, 140, 190), -1)
        detections.append({"label": "pallet", "confidence": 0.91, "bbox": pallet, "track_id": 10, "distance_m": 3.2, "occluded": False})

        # Injected near-collision episode.
        if 42 <= frame_id <= 52:
            event = "near_collision"
            offset = abs(47 - frame_id) * 12
            person = _box(440 + offset, 235, 72, 190)
            cv2.circle(image, (person[0] + 36, person[1] + 28), 25, (30, 190, 240), -1)
            cv2.rectangle(image, (person[0] + 12, person[1] + 55), (person[2] - 12, person[3]), (35, 155, 220), -1)
            distance = 0.65 + abs(47 - frame_id) * 0.12
            detections.append({"label": "person", "confidence": 0.95, "bbox": person, "track_id": 21, "distance_m": distance, "occluded": False})
            min_obstacle = distance
            acceleration = -2.6 if frame_id >= 47 else -0.6

        # Injected tracking/occlusion episode.
        if 66 <= frame_id <= 72:
            event = "track_occlusion"
            forklift = _box(405 + (frame_id - 66) * 15, 285, 170, 115)
            cv2.rectangle(image, (forklift[0], forklift[1]), (forklift[2], forklift[3]), (80, 80, 230), -1)
            cv2.circle(image, (forklift[0] + 35, forklift[3]), 24, (25, 25, 25), -1)
            cv2.circle(image, (forklift[2] - 35, forklift[3]), 24, (25, 25, 25), -1)
            detections.append({"label": "forklift", "confidence": 0.43, "bbox": forklift, "track_id": 31, "distance_m": 1.8, "occluded": True})

        # Injected motion blur episode.
        if 78 <= frame_id <= 84:
            event = "motion_blur"
            image = cv2.GaussianBlur(image, (31, 31), 12)
            yaw_rate = 68.0

        # Injected low-light/localization episode.
        if 96 <= frame_id <= 103:
            event = "low_light_localization"
            image = (image.astype(np.float32) * 0.26).astype(np.uint8)
            localization = 0.38
            yaw_rate = 51.0

        noise = rng.normal(0, 2.2, image.shape).astype(np.int16)
        image = np.clip(image.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        filename = f"frame_{frame_id:04d}.jpg"
        cv2.imwrite(str(frames_dir / filename), image)

        telemetry_rows.append({
            "frame_id": frame_id,
            "timestamp_s": round(frame_id / 10, 2),
            "speed_mps": speed,
            "yaw_rate_dps": round(yaw_rate, 3),
            "acceleration_mps2": round(acceleration, 3),
            "min_obstacle_m": round(min_obstacle, 3),
            "localization_confidence": localization,
            "injected_event": event,
        })
        detection_rows.append({"frame_id": frame_id, "detections": detections})

    with (root / "telemetry.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(telemetry_rows[0]))
        writer.writeheader()
        writer.writerows(telemetry_rows)
    (root / "detections.json").write_text(json.dumps(detection_rows, indent=2), encoding="utf-8")

