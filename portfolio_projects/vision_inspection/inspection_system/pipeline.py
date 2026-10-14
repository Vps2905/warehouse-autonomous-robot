from __future__ import annotations

import time
from dataclasses import asdict

from .camera import CameraTimeout, SyntheticCamera
from .detector import RedDefectDetector
from .eventlog import JsonlLogger
from .health import HealthMonitor
from .models import SystemState
from .plc import SimulatedPLC, TransientPLCError


class DeploymentPipeline:
    def __init__(
        self,
        camera: SyntheticCamera,
        detector: RedDefectDetector,
        health: HealthMonitor,
        plc: SimulatedPLC,
        logger: JsonlLogger,
        plc_retry_count: int = 2,
    ) -> None:
        self.camera = camera
        self.detector = detector
        self.health = health
        self.plc = plc
        self.logger = logger
        if plc_retry_count < 0:
            raise ValueError("plc_retry_count must be nonnegative")
        self.plc_retry_count = plc_retry_count
        self.state = SystemState.STARTING
        self.last_label = "normal"
        self.plc_fault_latched = False
        self.metrics = {
            "frames_requested": 0,
            "frames_processed": 0,
            "camera_timeouts": 0,
            "low_light_frames": 0,
            "defect_frames": 0,
            "reject_commands": 0,
            "plc_retries": 0,
            "plc_attempt_failures": 0,
        }

    def _transition(self, new_state: SystemState, reason: str, frame_id: int) -> None:
        if new_state != self.state:
            old = self.state
            self.state = new_state
            self.logger.write(
                "state_transition",
                frame_id=frame_id,
                old_state=old.value,
                new_state=new_state.value,
                reason=reason,
            )

    def _send_reject(self, frame_id: int) -> None:
        if self.plc_fault_latched:
            self.logger.write("plc_command_inhibited", frame_id=frame_id, reason="PLC_FAULT_LATCHED")
            return
        correlation_id = f"reject-frame-{frame_id}"
        for attempt in range(1, self.plc_retry_count + 2):
            if attempt > 1:
                self.metrics["plc_retries"] += 1
                self.logger.write("plc_retry", frame_id=frame_id, attempt=attempt)
            try:
                self.plc.send("REJECT_PART", correlation_id)
                self.metrics["reject_commands"] += 1
                self.logger.write(
                    "plc_command",
                    frame_id=frame_id,
                    command="REJECT_PART",
                    correlation_id=correlation_id,
                    attempt=attempt,
                    acknowledged=True,
                )
                return
            except TransientPLCError as exc:
                self.metrics["plc_attempt_failures"] += 1
                self.logger.write(
                    "plc_attempt_failed",
                    frame_id=frame_id,
                    attempt=attempt,
                    error=str(exc),
                )
        self.plc_fault_latched = True
        self.logger.write("plc_fault_latched", frame_id=frame_id, reason="ALL_PLC_ATTEMPTS_FAILED")
        self._transition(SystemState.DEGRADED, "PLC_COMMAND_FAILED", frame_id)

    def process_frame(self, frame_id: int) -> None:
        self.metrics["frames_requested"] += 1
        try:
            packet = self.camera.read(frame_id)
        except CameraTimeout as exc:
            self.metrics["camera_timeouts"] += 1
            self.health.record_failure("CAMERA_TIMEOUT")
            self._transition(SystemState.DEGRADED, "CAMERA_TIMEOUT", frame_id)
            self.logger.write("camera_error", frame_id=frame_id, error=str(exc))
            return

        health = self.health.validate(packet)
        if not health.healthy:
            if health.code == "LOW_LIGHT":
                self.metrics["low_light_frames"] += 1
            self._transition(SystemState.DEGRADED, health.code, frame_id)
            self.logger.write("frame_rejected", frame_id=frame_id, **asdict(health))
            return

        if self.plc_fault_latched:
            pass  # Healthy camera input cannot clear an actuation fault.
        elif self.state == SystemState.STARTING:
            self._transition(SystemState.RUNNING, "FIRST_HEALTHY_FRAME", frame_id)
        elif self.state == SystemState.DEGRADED:
            self._transition(SystemState.RECOVERING, "HEALTHY_FRAME_RECEIVED", frame_id)
        elif self.state == SystemState.RECOVERING and self.health.recovery_ready:
            self._transition(SystemState.RUNNING, "RECOVERY_CONFIRMED", frame_id)

        detection = self.detector.infer(packet)
        self.metrics["frames_processed"] += 1
        if detection.label == "visual_defect":
            self.metrics["defect_frames"] += 1
            # Trigger only on the rising edge of a defect episode.
            if self.last_label != "visual_defect":
                self._send_reject(frame_id)
        self.last_label = detection.label
        self.logger.write(
            "inference",
            frame_id=frame_id,
            latency_ms=round((time.time() - packet.timestamp_s) * 1000.0, 3),
            health=asdict(health),
            detection=asdict(detection),
            state=self.state.value,
        )

    def run(self, frame_count: int) -> dict:
        started = time.perf_counter()
        for frame_id in range(frame_count):
            self.process_frame(frame_id)
        elapsed = max(time.perf_counter() - started, 1e-9)
        self._transition(SystemState.STOPPED, "DEMO_COMPLETE", frame_count)
        return {
            "mode": "simulation_only",
            **self.metrics,
            "elapsed_s": round(elapsed, 6),
            "simulation_loop_fps": round(self.metrics["frames_requested"] / elapsed, 2),
            "final_state": self.state.value,
            "plc_fault_latched": self.plc_fault_latched,
            "plc_commands": list(self.plc.commands),
        }

