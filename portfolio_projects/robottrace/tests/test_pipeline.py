import json
from pathlib import Path

from labellerr_bridge import validate_bundle
from prepare_hf_dataset import convert_coco_to_imagefolder
from robottrace.export import compute_metrics, export_coco, export_manifest, export_report
from robottrace.io import load_records
from robottrace.sample_data import generate_sample_dataset
from robottrace.scoring import score_sequence
from robottrace.selection import select_episodes


def test_demo_recovers_all_injected_event_types(tmp_path: Path) -> None:
    generate_sample_dataset(tmp_path)
    records = load_records(tmp_path)
    scores = score_sequence(records)
    selected = select_episodes(records, scores)
    metrics = compute_metrics(records, selected)

    assert metrics["event_recall_pct"] == 100.0
    assert metrics["annotation_reduction_pct"] >= 90.0
    assert metrics["selected_frames"] <= 12
    assert metrics["event_recall_pct"] > metrics["baselines"]["uniform_event_recall_pct"]
    assert metrics["event_recall_pct"] > metrics["baselines"]["random_mean_event_recall_pct"]


def test_labellerr_export_bundle_is_complete(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    generate_sample_dataset(data_dir)
    records = load_records(data_dir)
    selected = select_episodes(records, score_sequence(records))
    metrics = compute_metrics(records, selected)

    export_coco(selected, output_dir)
    export_manifest(selected, output_dir)
    export_report(selected, metrics, output_dir)

    assert len(list((output_dir / "labellerr_upload" / "images").glob("*.jpg"))) == len(selected)
    assert (output_dir / "labellerr_upload" / "preannotations_coco.json").is_file()
    assert (output_dir / "labellerr_upload" / "label_schema.json").is_file()
    assert (output_dir / "labellerr_upload" / "frame_metadata.jsonl").is_file()
    assert (output_dir / "selection_manifest.csv").is_file()
    assert (output_dir / "report.html").is_file()

    summary = validate_bundle(output_dir / "labellerr_upload")
    assert summary["images"] == len(selected)
    assert summary["metadata_rows"] == len(selected)

    coco = json.loads(
        (output_dir / "labellerr_upload" / "preannotations_coco.json").read_text()
    )
    assert all("attributes" not in annotation for annotation in coco["annotations"])
    assert {item["file_name"] for item in coco["images"]} == {
        path.name for path in (output_dir / "labellerr_upload" / "images").glob("*.jpg")
    }


def test_baselines_are_deterministic(tmp_path: Path) -> None:
    generate_sample_dataset(tmp_path)
    records = load_records(tmp_path)
    selected = select_episodes(records, score_sequence(records))
    first = compute_metrics(records, selected)["baselines"]
    second = compute_metrics(records, selected)["baselines"]
    assert first == second


def test_hugging_face_dataset_conversion(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    generate_sample_dataset(data_dir)
    records = load_records(data_dir)
    selected = select_episodes(records, score_sequence(records))
    export_coco(selected, output_dir)

    hf_dir = output_dir / "hf_dataset"
    summary = convert_coco_to_imagefolder(
        output_dir / "labellerr_upload" / "preannotations_coco.json",
        output_dir / "labellerr_upload" / "images",
        hf_dir,
    )
    assert summary["images"] == len(selected)
    assert summary["splits"] == {"train": 3, "validation": 1}

    rows = []
    for split in ("train", "validation"):
        rows.extend(
            json.loads(line)
            for line in (hf_dir / split / "metadata.jsonl").read_text().splitlines()
        )
    assert len(rows) == len(selected)
    assert all(set(row["objects"]) == {"id", "area", "bbox", "category"} for row in rows)
    assert all(min(row["objects"]["category"], default=0) >= 0 for row in rows)
