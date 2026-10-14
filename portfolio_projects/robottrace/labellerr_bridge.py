from __future__ import annotations

import argparse
import json
import os
import uuid
from pathlib import Path


def validate_bundle(bundle: Path) -> dict[str, int]:
    """Validate image names and the conservative COCO subset used by Labellerr."""
    images_dir = bundle / "images"
    coco_path = bundle / "preannotations_coco.json"
    metadata_path = bundle / "frame_metadata.jsonl"
    schema_path = bundle / "label_schema.json"

    for required in (images_dir, coco_path, metadata_path, schema_path):
        if not required.exists():
            raise FileNotFoundError(f"Missing required bundle item: {required}")

    payload = json.loads(coco_path.read_text(encoding="utf-8"))
    images = payload.get("images", [])
    annotations = payload.get("annotations", [])
    categories = payload.get("categories", [])
    if not images or not categories:
        raise ValueError("COCO export must include at least one image and category")

    image_ids = {item["id"] for item in images}
    category_ids = {item["id"] for item in categories}
    coco_names = {item["file_name"] for item in images}
    disk_names = {path.name for path in images_dir.glob("*") if path.is_file()}
    if coco_names != disk_names:
        raise ValueError("COCO filenames must exactly match uploaded image filenames")

    for item in images:
        if item.get("width", 0) <= 0 or item.get("height", 0) <= 0:
            raise ValueError(f"Invalid image dimensions: {item}")
    for annotation in annotations:
        if annotation.get("image_id") not in image_ids:
            raise ValueError(f"Unknown image_id in annotation: {annotation}")
        if annotation.get("category_id") not in category_ids:
            raise ValueError(f"Unknown category_id in annotation: {annotation}")
        bbox = annotation.get("bbox", [])
        if len(bbox) != 4 or bbox[2] <= 0 or bbox[3] <= 0:
            raise ValueError(f"Invalid COCO bbox: {annotation}")
        attributes = annotation.get("attributes")
        if attributes is not None and not isinstance(attributes, list):
            raise ValueError("Labellerr COCO attributes must be an array, not an object")

    metadata_rows = [
        json.loads(line)
        for line in metadata_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if {row["file_name"] for row in metadata_rows} != coco_names:
        raise ValueError("Metadata filenames must exactly match COCO filenames")

    return {
        "images": len(images),
        "annotations": len(annotations),
        "categories": len(categories),
        "metadata_rows": len(metadata_rows),
    }


def _require_environment() -> None:
    missing = [
        name
        for name in ("LABELLERR_API_KEY", "LABELLERR_API_SECRET", "LABELLERR_CLIENT_ID")
        if not os.getenv(name)
    ]
    if missing:
        raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")


def upload(bundle: Path, project_name: str) -> None:
    """Create a Labellerr dataset/project and upload COCO pre-annotations."""
    _require_environment()
    try:
        from labellerr.client import LabellerrClient
        from labellerr.core.annotation_templates import create_template
        from labellerr.core.datasets import create_dataset_from_local
        from labellerr.core.projects import LabellerrProject, create_project
        from labellerr.core.schemas import (
            AnnotationQuestion,
            CreateProjectParams,
            CreateTemplateParams,
            DatasetConfig,
            DatasetDataType,
            QuestionType,
            RotationConfig,
        )
    except ImportError as exc:
        raise RuntimeError(
            "Install Labellerr's official SDK first: "
            "pip install git+https://github.com/Labellerr/SDKPython.git"
        ) from exc

    client = LabellerrClient(
        api_key=os.environ["LABELLERR_API_KEY"],
        api_secret=os.environ["LABELLERR_API_SECRET"],
        client_id=os.environ["LABELLERR_CLIENT_ID"],
    )
    dataset = create_dataset_from_local(
        client=client,
        dataset_config=DatasetConfig(
            dataset_name=f"{project_name} selected frames",
            dataset_description="Risk-weighted robot frames selected by RobotTrace",
            data_type="image",
        ),
        folder_to_upload=str(bundle / "images"),
    )
    dataset.status()

    colors = ["#00A86B", "#FF8C00", "#377DFF", "#B455FF"]
    schema = json.loads((bundle / "label_schema.json").read_text(encoding="utf-8"))
    questions = [
        AnnotationQuestion(
            question_number=index + 1,
            question=label,
            question_id=str(uuid.uuid4()),
            question_type=QuestionType.bounding_box,
            required=True,
            color=colors[index % len(colors)],
        )
        for index, label in enumerate(schema["object_labels"])
    ]
    template = create_template(
        client=client,
        params=CreateTemplateParams(
            template_name=f"{project_name} objects",
            data_type=DatasetDataType.image,
            questions=questions,
        ),
    )
    project = create_project(
        client=client,
        params=CreateProjectParams(
            project_name=project_name,
            data_type=DatasetDataType.image,
            rotations=RotationConfig(
                annotation_rotation_count=1,
                review_rotation_count=1,
                client_review_rotation_count=1,
            ),
            use_ai=False,
        ),
        datasets=[dataset],
        annotation_template=template,
    )
    LabellerrProject(client=client, project_id=project.project_id).upload_preannotations(
        annotation_format="coco_json",
        annotation_file=str(bundle / "preannotations_coco.json"),
    )
    print(json.dumps({
        "dataset_id": dataset.dataset_id,
        "template_id": template.annotation_template_id,
        "project_id": project.project_id,
        "status": "uploaded",
    }, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate or upload the RobotTrace package to Labellerr"
    )
    parser.add_argument(
        "--bundle",
        type=Path,
        default=Path(__file__).resolve().parent / "output" / "labellerr_upload",
    )
    parser.add_argument("--project-name", default="RobotTrace Safety Review")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Perform the remote upload. Without this flag, only validate locally.",
    )
    args = parser.parse_args()

    summary = validate_bundle(args.bundle)
    print(json.dumps({"bundle": str(args.bundle), "validation": summary}, indent=2))
    if args.execute:
        upload(args.bundle, args.project_name)
    else:
        print("Dry run complete. Add --execute only after configuring Labellerr credentials.")


if __name__ == "__main__":
    main()
