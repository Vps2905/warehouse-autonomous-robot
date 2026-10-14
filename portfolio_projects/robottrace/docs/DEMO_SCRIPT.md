# Three-minute demo script

## 0:00–0:30 — Problem

“Robots create long recordings dominated by normal, near-duplicate frames. The failures we need for model improvement—near collisions, occlusions, blur, low light, and localization instability—are rare. RobotTrace identifies those episodes before human review.”

## 0:30–1:15 — Run

```bash
python run_demo.py
python labellerr_bridge.py
```

Explain that the first command generates a deterministic 120-frame warehouse sequence, scores each frame, merges adjacent alerts into episodes, and exports four representative frames. The second command validates the Labellerr bundle without uploading anything.

## 1:15–2:10 — Inspect results

Open `output/report.html`. Show the four selected episodes and their human-readable reasons. Open `output/selection_manifest.csv`, then show the selected images and `preannotations_coco.json` inside `output/labellerr_upload/`.

## 2:10–2:40 — Evidence

“At an equal four-frame budget, RobotTrace recovered all four synthetic event types. Uniform sampling recovered 25%, while seeded random sampling averaged 25.1% over 1,000 trials. These are controlled synthetic results, not production claims.”

## 2:40–3:00 — Next decision

“I would next validate the integration point with three robotics data leads, then repeat the equal-budget experiment on a real ROS bag or UAV log. The decision metric is useful events discovered per 100 reviewed frames.”
