from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from inspection_system.camera import SyntheticCamera
from inspection_system.detector import RedDefectDetector
from inspection_system.eventlog import JsonlLogger
from inspection_system.health import HealthMonitor
from inspection_system.pipeline import DeploymentPipeline
from inspection_system.plc import SimulatedPLC


def make_pipeline(root: Path, *, plc_fail_first: bool = False) -> DeploymentPipeline:
    return DeploymentPipeline(
        camera=SyntheticCamera(
            dropout_frames={2}, low_light_frames={5}, defect_frames={7, 8, 9}
        ),
        detector=RedDefectDetector(180, 60, 80),
        health=HealthMonitor(35.0, 2),
        plc=SimulatedPLC(fail_first_attempt=plc_fail_first),
        logger=JsonlLogger(root / "events.jsonl"),
        plc_retry_count=2,
    )


class PipelineTests(unittest.TestCase):
    def test_faults_are_counted_and_defect_episode_is_deduplicated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pipeline = make_pipeline(Path(tmp), plc_fail_first=True)
            report = pipeline.run(12)
            self.assertEqual(report["camera_timeouts"], 1)
            self.assertEqual(report["low_light_frames"], 1)
            self.assertEqual(report["defect_frames"], 3)
            self.assertEqual(report["reject_commands"], 1)
            self.assertEqual(report["plc_retries"], 1)
            self.assertEqual(len(report["plc_commands"]), 1)

    def test_log_contains_degrade_and_recovery_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pipeline = make_pipeline(root)
            pipeline.run(12)
            rows = [json.loads(line) for line in (root / "events.jsonl").read_text().splitlines()]
            transitions = [row for row in rows if row["event"] == "state_transition"]
            states = [row["new_state"] for row in transitions]
            self.assertIn("DEGRADED", states)
            self.assertIn("RECOVERING", states)
            self.assertIn("RUNNING", states)

    def test_detector_returns_bounding_box(self) -> None:
        camera = SyntheticCamera(defect_frames={0})
        detector = RedDefectDetector(180, 60, 80)
        detection = detector.infer(camera.read(0))
        self.assertEqual(detection.label, "visual_defect")
        self.assertEqual(detection.bbox_xyxy, (65, 45, 99, 69))


if __name__ == "__main__":
    unittest.main()

