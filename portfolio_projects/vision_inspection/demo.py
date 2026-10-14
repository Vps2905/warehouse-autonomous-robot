from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from inspection_system.camera import SyntheticCamera
from inspection_system.detector import RedDefectDetector
from inspection_system.eventlog import JsonlLogger
from inspection_system.health import HealthMonitor
from inspection_system.pipeline import DeploymentPipeline
from inspection_system.plc import SimulatedPLC


def build_pipeline(config: dict, output: Path) -> DeploymentPipeline:
    camera = SyntheticCamera(
        dropout_frames={8},
        low_light_frames={12},
        defect_frames={17, 18, 19, 20},
    )
    detector = RedDefectDetector(
        red_threshold=config["red_threshold"],
        dominance_margin=config["red_dominance_margin"],
        minimum_pixels=config["minimum_defect_pixels"],
    )
    health = HealthMonitor(
        brightness_min=config["brightness_min"],
        recovery_good_frames=config["recovery_good_frames"],
    )
    plc = SimulatedPLC(fail_first_attempt=True)
    return DeploymentPipeline(
        camera=camera,
        detector=detector,
        health=health,
        plc=plc,
        logger=JsonlLogger(output / "events.jsonl"),
        plc_retry_count=config["plc_retry_count"],
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=30)
    parser.add_argument("--output", default="evidence")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    config = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
    output = root / args.output
    output.mkdir(parents=True, exist_ok=True)
    report = build_pipeline(config, output).run(args.frames)
    (output / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

