# Validation — public restoration, 14 October 2026

Actual checks run in this update, using Python 3.12 and an isolated test environment:

| Component | Executed checks |
|---|---|
| Vision inspection | 8 tests, including actual HTTP scenarios; 6 unit tests: bounding box, timeout/low-light recovery, episode deduplication, idempotent command ID, permanent PLC latch/new episode inhibition and invalid retry count |
| RobotTrace | 4 tests: injected event recovery, export completeness, deterministic baselines and COCO→ImageFolder conversion; full synthetic demo regenerated |
| Traffic reference | 5 event tests: replay/deduplication, camera isolation, stale-track handling, invalid/order handling and SQLite idempotency; replay and Flask review endpoints |
| Desk reference | 5 supervisor tests plus deterministic command demo and mock voice path |
| UAV prototype | Optical-flow/Kalman and motion-unit/clearance tests, described in its repository |
| Embedded references | Shared C++ controller compiled with C++17 warnings as errors; controller test executable passed |
| ROS files | Python syntax and XML/YAML/package/resource checks; no ROS runtime installed here |

Fresh RobotTrace generation selected 4 of 120 synthetic frames, retaining the four intentionally injected event types. Its 96.7% reduction is a property of that controlled demonstration, not measured customer performance.

The vision baseline requests 30 frames, rejects one timeout and one low-light input, sees four defect frames and acknowledges one reject after one retry. The disconnected-PLC scenario reports three failed attempts/two retries, latches the fault and continues diagnostic inference without restoring RUNNING from healthy camera input.

Not executed here: full ROS2/Gazebo simulation or DDS exchange, Arduino board compilation/flashing, physical motor/PLC/camera operation, YOLO model inference/RTSP, microphone capture, real Whisper/Qwen/Kokoro inference, remote Labellerr uploads or company production deployment. Browser appearance of the local factory viewer was not visually tested; its HTTP scenarios were exercised.
