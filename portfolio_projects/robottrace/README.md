# RobotTrace — Physical-AI Edge-Case Miner for Labellerr

RobotTrace turns long robot or UAV recordings into a small, review-ready set of high-value safety events. It scores frames using visual quality, navigation telemetry, object proximity, tracking instability, and scene novelty; groups adjacent frames into episodes; and exports the result as images, a manifest, COCO pre-annotations, and an HTML review report.

## Customer and problem

**Primary user:** Robotics perception/data lead at an AMR, delivery-robot, UAV, or industrial-robot company.

Robots generate thousands of near-duplicate frames, but the useful training data is concentrated in rare events: near collisions, poor lighting, motion blur, occlusion, unusual obstacles, and unstable localization. Uploading everything creates unnecessary storage and annotation cost, while uniform sampling can miss the safety-critical frames.

RobotTrace sits before Labellerr:

1. Ingest robot images/video frames, detections, and telemetry.
2. Score each frame for safety risk, data quality, novelty, and sensor anomalies.
3. Merge nearby high-scoring frames into episodes to remove repetition.
4. Export only the most useful frames and COCO pre-annotations.
5. Use Labellerr for human review, correction, QA, and dataset versioning.

## Why this belongs with Labellerr

Labellerr already provides the strong human-in-the-loop layer: image/video annotation, pre-annotation upload, object tracking, interpolation, review workflows, analytics, and COCO/YOLO export. RobotTrace improves what arrives at that layer: a smaller, more diverse, risk-weighted dataset with an explanation for every selected frame.

## Run the proof of concept

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_demo.py
```

Open `output/report.html` in a browser.

Generated Labellerr-ready assets:

- `output/labellerr_upload/images/` — selected frames
- `output/labellerr_upload/preannotations_coco.json` — COCO boxes
- `output/labellerr_upload/label_schema.json` — proposed label ontology
- `output/labellerr_upload/frame_metadata.jsonl` — explainability, telemetry, and model metadata
- `output/selection_manifest.csv` — risk score and explanation per selected frame
- `output/metrics.json` — validation results

Validate the upload bundle without making any network request:

```bash
python labellerr_bridge.py
```

The bridge follows Labellerr's official dataset, project, and pre-annotation SDK flow. It only performs a remote upload when `--execute` is supplied and the three documented credential environment variables are present. See `docs/LABELLERR_INTEGRATION.md`.

Convert a corrected COCO export into Hugging Face ImageFolder metadata:

```bash
python prepare_hf_dataset.py
```

This creates deterministic `train` and `validation` folders under `output/hf_dataset/`. The included conversion demonstrates schema compatibility only; real training must use human-corrected, non-synthetic data. See `docs/MODEL_FLYWHEEL.md` for the Hugging Face fine-tuning and NVIDIA edge-deployment plan.

## Scoring model

Each frame receives a score from 0–100:

| Signal | Examples | Weight |
| --- | --- | ---: |
| Safety proximity | person/forklift/obstacle inside robot path | 35% |
| Telemetry anomaly | low clearance, yaw spike, acceleration spike | 25% |
| Image quality | blur, darkness, overexposure | 15% |
| Tracking instability | occlusion, identity uncertainty | 15% |
| Novelty | scene differs from recent history | 10% |

Adjacent selected frames are grouped into one episode. The highest-scoring key frame represents the episode, preventing repeated annotation of nearly identical frames.

## Demo validation

The synthetic warehouse sequence contains intentionally injected events with known ground truth. `run_demo.py` reports:

- annotation reduction percentage;
- event recall (did selection preserve each injected event?);
- selected-frame precision;
- selected class coverage;
- the top reasons for selection.

Current deterministic demo result:

| Metric | Result |
| --- | ---: |
| Input frames | 120 |
| Frames selected for review | 4 |
| Annotation-volume reduction | 96.7% |
| Injected event types recovered | 4 of 4 |
| Event-type recall | 100% |
| Selected-frame precision | 100% |

With the same four-frame review budget, uniform sampling recovered 25% of the event types and seeded random sampling averaged 25.1% over 1,000 trials. The event labels are used only for offline evaluation and never enter the RobotTrace score.

These figures are from synthetic validation and must not be interpreted as production performance.

The next validation should use 30–60 minutes of real robot/UAV data and repeat the comparison:

1. random sampling;
2. uniform interval sampling;
3. RobotTrace selection.

Two reviewers should label whether each sample contains a useful or safety-relevant event. The decision metric is **useful events found per 100 reviewed frames**, with rare-event recall as a guardrail.

## Product roadmap

1. **Customer discovery:** Interview 3 robotics data leads about their current upload, triage, and labeling workflow.
2. **Real-data trial:** Run on one ROS bag or UAV flight log with synchronized camera and telemetry.
3. **Labellerr integration:** Use the Python SDK/API to create a project, upload selected frames, import pre-annotations, and trigger review.
4. **Active-learning loop:** Pull corrected labels back from Labellerr and update event-scoring thresholds/model confidence calibration.
5. **Model flywheel:** Convert corrected COCO labels to a Hugging Face object-detection dataset and fine-tune D-FINE or RT-DETR.
6. **NVIDIA edge path:** Export the approved model to ONNX/TensorRT, benchmark with DeepStream on the target Jetson, and publish selected ROS2 episodes after each mission.

## Honest limitations

- The included demo uses deterministic synthetic detections and telemetry so the experiment is reproducible.
- Production use needs detector/tracker outputs from YOLO, RT-DETR, SAM, or the customer’s perception stack.
- Monocular proximity is only an approximation; depth/LiDAR should be used when available.
- Risk weights require calibration for each robot and operating domain.
- A customer call should validate whether teams prefer pre-upload triage, post-upload smart filtering, or both.

## Project period

Completed from **September 18 to September 21, 2026**, covering product research, problem framing, implementation, deterministic testing, analysis, and documentation.

## Official Labellerr references

- [Introduction](https://docs.labellerr.com/getting-started/introduction)
- [Create datasets with the Python SDK](https://docs.labellerr.com/sdk/create-dataset-sdk)
- [Create projects with the Python SDK](https://docs.labellerr.com/sdk/create-project-sdk)
- [Upload COCO pre-annotations](https://docs.labellerr.com/sdk/upload-preannotation-sdk)
- [Auto-label jobs and active learning](https://docs.labellerr.com/features/auto-label-jobs)
- [Hugging Face object-detection guide](https://huggingface.co/docs/transformers/tasks/object_detection)
