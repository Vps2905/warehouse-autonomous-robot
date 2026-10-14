# Labellerr integration

RobotTrace produces a conservative COCO package so it can be inspected locally before any external action.

## Local validation

```bash
python run_demo.py
python labellerr_bridge.py
```

The validator checks that image names match exactly, image and category references are valid, bounding boxes are positive, and each selected image has one robot-metadata record. The command is a dry run by default.

## Optional SDK upload

Install Labellerr's official SDK and configure credentials without placing secrets in source code:

```bash
pip install git+https://github.com/Labellerr/SDKPython.git
export LABELLERR_API_KEY="..."
export LABELLERR_API_SECRET="..."
export LABELLERR_CLIENT_ID="..."
python labellerr_bridge.py --execute
```

The bridge then creates an image dataset, waits for it to become ready, creates an object-detection template and project, and submits the COCO pre-annotations. A real upload was intentionally not executed in this proof of concept because no Labellerr workspace credentials were supplied.

## Why metadata is separate

Labellerr supports annotation attributes, but their names and allowed values must match the project's template metadata. RobotTrace therefore keeps its changing telemetry, confidence, and score explanations in `frame_metadata.jsonl` rather than placing an incompatible dictionary in the COCO `attributes` field. The annotation file remains standard COCO; customer-specific attributes can be mapped after the target template is confirmed.

## References

- https://docs.labellerr.com/sdk/create-dataset-sdk
- https://docs.labellerr.com/sdk/create-project-sdk
- https://docs.labellerr.com/sdk/upload-preannotation-sdk
