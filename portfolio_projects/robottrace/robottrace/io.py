from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import Detection, FrameRecord, Telemetry


def load_records(root: Path) -> list[FrameRecord]:
    with (root / "detections.json").open(encoding="utf-8") as handle:
        detections_by_frame = {int(item["frame_id"]): item["detections"] for item in json.load(handle)}

    records: list[FrameRecord] = []
    with (root / "telemetry.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            frame_id = int(row["frame_id"])
            telemetry = Telemetry(
                timestamp_s=float(row["timestamp_s"]),
                speed_mps=float(row["speed_mps"]),
                yaw_rate_dps=float(row["yaw_rate_dps"]),
                acceleration_mps2=float(row["acceleration_mps2"]),
                min_obstacle_m=float(row["min_obstacle_m"]),
                localization_confidence=float(row["localization_confidence"]),
            )
            detections = [
                Detection(
                    label=item["label"],
                    confidence=float(item["confidence"]),
                    bbox=tuple(int(v) for v in item["bbox"]),
                    track_id=item.get("track_id"),
                    distance_m=item.get("distance_m"),
                    occluded=bool(item.get("occluded", False)),
                )
                for item in detections_by_frame.get(frame_id, [])
            ]
            records.append(
                FrameRecord(
                    frame_id=frame_id,
                    image_path=root / "frames" / f"frame_{frame_id:04d}.jpg",
                    telemetry=telemetry,
                    detections=detections,
                    injected_event=row["injected_event"],
                )
            )
    return records

