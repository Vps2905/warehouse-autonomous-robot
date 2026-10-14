# Desk assistant and local voice — public reference demos

Vijay's original desk-assistant robot is described on LinkedIn and his résumé. Its complete original hardware/face-recognition source was not recovered. This reconstruction supplies a small, executable supervisor, an optional ROS2/Nav2 adapter and an optional local voice pipeline. It was created with AI development assistance on 14 October 2026. These files are not represented as the original Mobius deployment.

```bash
python3 demo.py
python3 local_voice.py --mock
python3 -m pytest tests -q
```

The supervisor accepts only mapped goals (`go dock`, `go reception`), stop and status. Missing/invalid/nearby range data blocks or cancels motion. The ROS2 adapter subscribes to `assistant/command` (String) and `range` (Range), publishes `assistant/status`, checks a one-second proximity watchdog and uses `NavigateToPose`. The Nav2 robot, map, TF, odometry and range publisher must already exist. Coordinates in `core.py` are demonstration values that must be configured for a real map.

```bash
source /opt/ros/jazzy/setup.bash
python3 ros2_node.py
# A separate simulation publishes fresh /range values and runs Nav2.
ros2 topic pub --once /assistant/command std_msgs/msg/String '{data: "go reception"}'
ros2 topic pub --once /assistant/command std_msgs/msg/String '{data: "stop"}'
```

The optional voice path is prerecorded audio → local Whisper → local Ollama/Qwen → Kokoro WAV. Model weights, ffmpeg and system TTS dependencies must be installed and cached separately. The LLM response is never automatically converted into a robot command.

```bash
pip install -r requirements-voice.txt
# Start Ollama with your chosen local model; replace this example model name if needed.
python3 local_voice.py --text "Introduce yourself" --model qwen2.5:3b
python3 local_voice.py --audio speech.wav --whisper-weights /absolute/path/base.en.pt --model qwen2.5:3b --speak
```

Executed here: deterministic supervisor tests and mock voice path. Not executed here: ROS2/DDS/Nav2, microphone capture, real Qwen inference, Whisper inference, Kokoro audio or hardware motion. Facial recognition, SLAM, object fetching, wake-word detection and cloud synchronization from the historical robot are not implemented by this small reference package. The README states the exact scope so a reviewer can assess the code fairly.
