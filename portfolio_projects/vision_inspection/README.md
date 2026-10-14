# Vision-Guided Robotics Deployment Demo

This is a small, simulation-only deployment project built to demonstrate the engineering workflow behind an industrial AI/robotics installation:

`camera -> validation -> vision inference -> decision -> PLC/robot command -> logs/metrics`

It deliberately injects realistic faults: camera dropouts, low light and a detectable defect. The pipeline degrades safely, retries the simulated PLC command, recovers after healthy frames and writes evidence for acceptance testing.

## Why this project matters

- RoshAI: camera setup, inspection logic, edge deployment, commissioning, SAT evidence and troubleshooting.
- Neural Foundry: device integration, command/state design, failure recovery, ROS2 wrapper and reproducible logs.

No physical camera, PLC or robot is claimed. `SyntheticCamera` and `SimulatedPLC` are replaceable adapters.
The reported loop rate is only a synthetic software-loop measurement and is not a camera or model benchmark.

## Run

```bash
python3 demo.py --frames 30 --output evidence
python3 -m unittest discover -s tests -v
```

## Expected scenario

- Frames 0-7: healthy, no defect.
- Frame 8: simulated camera timeout; system enters `DEGRADED`.
- Frames 9-10: two healthy frames; system returns to `RUNNING`.
- Frame 12: low-light frame; rejected before inference.
- Frames 17-20: red defect appears; exactly one `REJECT_PART` command is issued for the detection episode.

## Architecture

1. `SyntheticCamera` supplies deterministic RGB frames and fault injection.
2. `RedDefectDetector` performs a real NumPy-based segmentation and bounding-box calculation.
3. `HealthMonitor` validates brightness and consecutive healthy-frame recovery.
4. `DeploymentPipeline` owns system state and deduplicates actions.
5. `SimulatedPLC` models retryable shop-floor commands.
6. `JsonlLogger` records events for root-cause analysis and SAT/UAT evidence.
7. `ros2_wrapper.py` shows how the same pipeline is exposed as a ROS2 node when `rclpy` is available.

## Production replacement plan

- Replace `SyntheticCamera` with USB/GigE/RTSP acquisition.
- Replace `RedDefectDetector` with exported YOLO/TensorRT inference.
- Replace `SimulatedPLC` with Modbus TCP, OPC UA or vendor robot protocol.
- Store calibration, thresholds and model versions in a controlled configuration.
- Add watchdog/systemd or container health checks and persist logs centrally.
- Validate with a labelled dataset and record precision, recall, latency and false-reject rate against agreed acceptance criteria.

## Interview-safe summary

“I built this as a deployment-focused simulation. It validates camera input, detects a visual defect, sends a deduplicated reject command, monitors low light and frame loss, recovers only after consecutive healthy frames, and records JSONL evidence. The adapters are intentionally replaceable, so the same control flow can connect to an RTSP/industrial camera, YOLO/TensorRT and a Modbus or OPC UA PLC.”


## Restored public package (14 October 2026)

Install `pip install -r requirements.txt`. Run `python3 web_demo.py` and open http://127.0.0.1:8081/ for a local factory illustration backed by the actual Python pipeline. The viewer offers baseline, disconnected-PLC and high-threshold scenarios.

A permanent PLC fault is now latched, healthy images cannot clear it, and new defect episodes cannot issue additional actuation while latched. Command IDs are idempotent in the simulator. `plc_retries` counts additional attempts; `plc_attempt_failures` counts all failed attempts. Initial + two retries therefore produces two retries and three failures. Recreate/reset the simulation after diagnosis; no real PLC reconnect handshake is implemented.

The complete local test suite includes actual HTTP endpoint checks. This is a restored, AI-assisted demonstration with synthetic inputs, not the original code of an industrial installation.
