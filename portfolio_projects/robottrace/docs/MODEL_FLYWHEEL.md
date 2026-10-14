# Hugging Face to NVIDIA model flywheel

RobotTrace should become a closed data engine, not only a frame selector:

1. RobotTrace selects risky or novel episodes.
2. Labellerr reviewers correct boxes and labels.
3. `prepare_hf_dataset.py` converts the corrected COCO export into Hugging Face ImageFolder metadata with `image`, `image_id`, and `objects` fields.
4. A detector is fine-tuned and evaluated on a separate real validation set.
5. The approved model is exported to ONNX/TensorRT and deployed on Jetson or a GPU video pipeline.
6. New uncertain or risky episodes return to Labellerr.

## Hugging Face training route

The first model to test is `ustc-community/dfine-small-coco`: the Hugging Face vision-training guidance recommends it as a compact object-detection starting point. `PekingU/rtdetr_v2_r18vd` is the second baseline when real-time behavior is more important.

Before a paid GPU run:

- replace the synthetic demo with corrected real Labellerr exports;
- collect at least several hundred representative frames;
- separate missions/sites between train and validation to prevent leakage;
- inspect the dataset schema;
- record per-class mAP, mAR, latency, and false negatives for people/obstacles.

Example preparation:

```bash
python prepare_hf_dataset.py \
  --coco /path/to/labellerr_corrected_coco.json \
  --images /path/to/exported_images \
  --output output/hf_dataset
```

No cloud training job is launched by this repository. A real job requires a user-owned Hugging Face account/token, a reviewed dataset on the Hub, explicit hardware choice, and cost approval.

## NVIDIA deployment route

The live NVIDIA skills catalog identifies these strong matches:

1. `deepstream-import-vision-model` - imports a Hugging Face or NGC object detector, exports/builds TensorRT, integrates an `nvinfer` parser, and benchmarks multiple streams.
2. `deepstream-profile-pipeline` - measures throughput/latency with Nsight Systems and tunes the pipeline from evidence.
3. `tao-train-rtdetr` - an alternative NVIDIA-native RT-DETR route supporting training, quantization, export, and inference.

Recommended production sequence:

- prove model quality first on the held-out real dataset;
- export only the approved checkpoint;
- benchmark FP16 first, then INT8 with a representative calibration set;
- compare accuracy before and after quantization;
- measure p50/p95 end-to-end latency, FPS, GPU memory, power, and thermal behavior on the target Jetson;
- fall back safely when inference, camera, or telemetry data is unavailable.

These NVIDIA skills were identified but not installed or executed. Installation changes the agent environment and should be done only with explicit approval and access to the intended NVIDIA hardware/runtime.

## Acceptance gates

| Stage | Minimum evidence |
| --- | --- |
| Data | Real corrected labels; mission-level train/validation separation |
| Model | Per-class mAP/mAR and safety-critical false-negative review |
| Export | ONNX/TensorRT output agrees with the source checkpoint within an agreed tolerance |
| Edge | Stable p95 latency and memory across a full mission-length soak test |
| Loop | Corrected Labellerr labels measurably improve the next model version |
