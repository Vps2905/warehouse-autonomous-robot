# Traffic vision — public reference implementation

Vijay's résumé and LinkedIn describe his Kakinada traffic-monitoring work. This package is a new, shareable reconstruction of the event-processing boundaries, created on 14 October 2026 with AI development assistance. It does **not** contain the original police deployment, footage, trained violation model, plate database or client source.

The runnable replay takes tracked observations, filters confidence, identifies line crossings and wrong-direction candidates, deduplicates events and writes a SQLite store and JSON review packet. Coordinates and velocities are image pixels, not calibrated vehicle speed. Every event requires human review; no FIR is filed automatically. Helmet, triple-riding and signal-jump classifiers are not supplied.

```bash
python3 demo.py
python3 -m pytest tests -q
pip install -r requirements.txt
python3 app.py
# Review API: http://127.0.0.1:8082/api/events
```

Optional real acquisition/tracking requires operator-supplied, licensed local weights and a permitted camera/video source:

```bash
pip install -r requirements-live.txt
python3 live.py --weights /absolute/path/your_model.pt --source /absolute/path/video.mp4 --line-y 100
```

The optional adapter uses YOLO's documented tracking API with `botsort.yaml` selected explicitly. See https://docs.ultralytics.com/modes/track/. It was syntax-checked, but model inference and RTSP acquisition were not executed in this restoration run. The replay core was executed and tested.

Architecture: video/model adapter → tracked observations → event rules → idempotent SQLite store → human review API. Replace and calibrate each boundary before field use.
