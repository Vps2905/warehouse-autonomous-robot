from __future__ import annotations

import argparse
import json
import random
import shutil
from collections import defaultdict
from pathlib import Path


def convert_coco_to_imagefolder(
    coco_path: Path,
    images_dir: Path,
    output_dir: Path,
    validation_fraction: float = 0.25,
    seed: int = 2026,
) -> dict[str, object]:
    """Create Hugging Face ImageFolder metadata from a COCO detection export."""
    if not 0.0 <= validation_fraction < 1.0:
        raise ValueError("validation_fraction must be in [0, 1)")

    coco = json.loads(coco_path.read_text(encoding="utf-8"))
    category_ids = sorted(category["id"] for category in coco["categories"])
    category_to_zero_based = {category_id: index for index, category_id in enumerate(category_ids)}
    category_names = {
        category_to_zero_based[category["id"]]: category["name"]
        for category in coco["categories"]
    }

    annotations_by_image: dict[int, list[dict[str, object]]] = defaultdict(list)
    for annotation in coco["annotations"]:
        annotations_by_image[annotation["image_id"]].append(annotation)

    images = sorted(coco["images"], key=lambda item: item["id"])
    rng = random.Random(seed)
    shuffled = images[:]
    rng.shuffle(shuffled)
    validation_count = round(len(images) * validation_fraction)
    if validation_fraction > 0 and len(images) > 1:
        validation_count = max(1, min(validation_count, len(images) - 1))
    validation_ids = {item["id"] for item in shuffled[:validation_count]}

    split_counts = {"train": 0, "validation": 0}
    for image in images:
        split = "validation" if image["id"] in validation_ids else "train"
        split_dir = output_dir / split
        split_dir.mkdir(parents=True, exist_ok=True)
        source = images_dir / image["file_name"]
        if not source.is_file():
            raise FileNotFoundError(source)
        shutil.copy2(source, split_dir / source.name)

        items = annotations_by_image.get(image["id"], [])
        metadata = {
            "file_name": source.name,
            "image_id": image["id"],
            "objects": {
                "id": [annotation["id"] for annotation in items],
                "area": [annotation["area"] for annotation in items],
                "bbox": [annotation["bbox"] for annotation in items],
                "category": [
                    category_to_zero_based[annotation["category_id"]]
                    for annotation in items
                ],
            },
        }
        with (split_dir / "metadata.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(metadata) + "\n")
        split_counts[split] += 1

    (output_dir / "category_names.json").write_text(
        json.dumps(category_names, indent=2), encoding="utf-8"
    )
    summary = {
        "images": len(images),
        "annotations": len(coco["annotations"]),
        "categories": len(category_names),
        "splits": split_counts,
        "seed": seed,
        "note": "Use corrected Labellerr exports for real training; this demo export is synthetic.",
    }
    (output_dir / "conversion_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description="Convert a Labellerr/COCO export into Hugging Face ImageFolder metadata"
    )
    parser.add_argument(
        "--coco",
        type=Path,
        default=root / "output" / "labellerr_upload" / "preannotations_coco.json",
    )
    parser.add_argument(
        "--images",
        type=Path,
        default=root / "output" / "labellerr_upload" / "images",
    )
    parser.add_argument(
        "--output", type=Path, default=root / "output" / "hf_dataset"
    )
    parser.add_argument("--validation-fraction", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    if args.output.exists():
        shutil.rmtree(args.output)
    summary = convert_coco_to_imagefolder(
        args.coco,
        args.images,
        args.output,
        validation_fraction=args.validation_fraction,
        seed=args.seed,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
