from __future__ import annotations

import csv
import html
import json
import random
import shutil
from collections import Counter
from pathlib import Path

import cv2

from .models import FrameRecord, SelectedFrame


CATEGORIES = ["person", "forklift", "pallet", "unknown_obstacle"]


def _copy_assets(selected: list[SelectedFrame], output: Path) -> list[dict[str, object]]:
    image_dir = output / "labellerr_upload" / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    images: list[dict[str, object]] = []
    for item in selected:
        image = cv2.imread(str(item.record.image_path))
        if image is None:
            raise FileNotFoundError(item.record.image_path)
        height, width = image.shape[:2]
        destination = image_dir / item.record.image_path.name
        shutil.copy2(item.record.image_path, destination)
        images.append({
            "id": item.record.frame_id,
            "file_name": destination.name,
            "width": width,
            "height": height,
        })
    return images


def export_coco(selected: list[SelectedFrame], output: Path) -> None:
    images = _copy_assets(selected, output)
    categories = [{"id": index + 1, "name": name} for index, name in enumerate(CATEGORIES)]
    category_ids = {item["name"]: item["id"] for item in categories}
    annotations: list[dict[str, object]] = []
    annotation_id = 1
    for item in selected:
        for det in item.record.detections:
            if det.label not in category_ids:
                continue
            x1, y1, x2, y2 = det.bbox
            annotations.append({
                "id": annotation_id,
                "image_id": item.record.frame_id,
                "category_id": category_ids[det.label],
                "bbox": [x1, y1, x2 - x1, y2 - y1],
                "area": (x2 - x1) * (y2 - y1),
                "iscrowd": 0,
            })
            annotation_id += 1
    payload = {
        "info": {
            "description": "RobotTrace Labellerr pre-annotations",
            "version": "1.0",
            "note": "Model confidence and robot telemetry are stored in frame_metadata.jsonl.",
        },
        "images": images,
        "annotations": annotations,
        "categories": categories,
    }
    upload_dir = output / "labellerr_upload"
    (upload_dir / "preannotations_coco.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (upload_dir / "label_schema.json").write_text(json.dumps({
        "object_labels": CATEGORIES,
        "frame_classifications": ["near_collision", "track_occlusion", "motion_blur", "low_light", "localization_failure", "normal"],
        "review_questions": ["Is this event useful for model improvement?", "Would this event require a safety intervention?"],
    }, indent=2), encoding="utf-8")

    # Keep robot-specific metadata outside standard COCO so the pre-annotation
    # file remains accepted by importers that enforce the canonical schema.
    with (upload_dir / "frame_metadata.jsonl").open("w", encoding="utf-8") as handle:
        for item in selected:
            record = item.record
            handle.write(json.dumps({
                "frame_id": record.frame_id,
                "file_name": record.image_path.name,
                "episode_id": item.episode_id,
                "priority_score": item.score.total,
                "score_breakdown": {
                    "safety": item.score.safety,
                    "telemetry": item.score.telemetry,
                    "quality": item.score.quality,
                    "tracking": item.score.tracking,
                    "novelty": item.score.novelty,
                },
                "reasons": item.score.reasons,
                "telemetry": record.telemetry.__dict__,
                "detections": [det.__dict__ for det in record.detections],
            }) + "\n")


def export_manifest(selected: list[SelectedFrame], output: Path) -> None:
    fields = ["frame_id", "episode_id", "score", "synthetic_ground_truth_event", "reasons", "image"]
    with (output / "selection_manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in selected:
            writer.writerow({
                "frame_id": item.record.frame_id,
                "episode_id": item.episode_id,
                "score": item.score.total,
                "synthetic_ground_truth_event": item.record.injected_event,
                "reasons": "; ".join(item.score.reasons),
                "image": f"labellerr_upload/images/{item.record.image_path.name}",
            })


def _event_type_recall(records: list[FrameRecord], frame_ids: set[int]) -> float:
    all_events = {record.injected_event for record in records if record.injected_event != "normal"}
    recovered = {
        record.injected_event
        for record in records
        if record.frame_id in frame_ids and record.injected_event != "normal"
    }
    return 100.0 * len(recovered) / max(len(all_events), 1)


def compute_baselines(
    records: list[FrameRecord], selected_count: int, random_trials: int = 1000
) -> dict[str, object]:
    """Evaluate random and uniform sampling on synthetic labels only."""
    count = min(max(selected_count, 1), len(records))
    if count == 1:
        uniform_ids = {records[len(records) // 2].frame_id}
    else:
        uniform_ids = {
            records[round(index * (len(records) - 1) / (count - 1))].frame_id
            for index in range(count)
        }

    rng = random.Random(2026)
    all_ids = [record.frame_id for record in records]
    random_recalls = [
        _event_type_recall(records, set(rng.sample(all_ids, count)))
        for _ in range(random_trials)
    ]
    return {
        "sample_size": count,
        "uniform_event_recall_pct": round(_event_type_recall(records, uniform_ids), 1),
        "random_mean_event_recall_pct": round(sum(random_recalls) / len(random_recalls), 1),
        "random_trials": random_trials,
        "random_seed": 2026,
    }


def compute_metrics(records: list[FrameRecord], selected: list[SelectedFrame]) -> dict[str, object]:
    selected_events = Counter(item.record.injected_event for item in selected)
    ground_truth_events = sorted({r.injected_event for r in records if r.injected_event != "normal"})
    recovered = [event for event in ground_truth_events if selected_events[event] > 0]
    useful_count = sum(1 for item in selected if item.record.injected_event != "normal")
    classes = sorted({d.label for item in selected for d in item.record.detections})
    return {
        "total_frames": len(records),
        "selected_frames": len(selected),
        "annotation_reduction_pct": round(100 * (1 - len(selected) / len(records)), 1),
        "injected_event_types": ground_truth_events,
        "recovered_event_types": recovered,
        "event_recall_pct": round(100 * len(recovered) / max(len(ground_truth_events), 1), 1),
        "selected_frame_precision_pct": round(100 * useful_count / max(len(selected), 1), 1),
        "selected_class_coverage": classes,
        "selection_by_event": dict(selected_events),
        "baselines": compute_baselines(records, len(selected)),
    }


def export_report(selected: list[SelectedFrame], metrics: dict[str, object], output: Path) -> None:
    cards = []
    for item in selected:
        reasons = ", ".join(item.score.reasons)
        cards.append(f"""
        <article class="card">
          <img src="labellerr_upload/images/{html.escape(item.record.image_path.name)}" alt="Selected robot frame {item.record.frame_id}">
          <div class="body">
            <div><span class="score">{item.score.total:.1f}</span> <strong>Frame {item.record.frame_id}</strong></div>
            <div class="event">{html.escape(item.record.injected_event.replace('_', ' '))}</div>
            <p>{html.escape(reasons)}</p>
            <small>Safety {item.score.safety:.0f} · Telemetry {item.score.telemetry:.0f} · Quality {item.score.quality:.0f} · Tracking {item.score.tracking:.0f}</small>
          </div>
        </article>""")
    report = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RobotTrace Demo Report</title>
<style>
:root{{--bg:#081018;--panel:#111d28;--text:#edf7ff;--muted:#94aabe;--accent:#45e0b7;--warn:#ffca62}}
*{{box-sizing:border-box}} body{{margin:0;background:linear-gradient(140deg,#071019,#132432);color:var(--text);font-family:Inter,system-ui,sans-serif}}
main{{max-width:1180px;margin:auto;padding:42px 22px}} h1{{font-size:42px;margin:0 0 8px}} .lead{{color:var(--muted);max-width:780px}}
.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin:28px 0}}
.metric,.card{{background:rgba(17,29,40,.94);border:1px solid #274052;border-radius:16px;box-shadow:0 12px 35px #0005}}
.metric{{padding:18px}} .metric b{{display:block;font-size:28px;color:var(--accent)}} .metric span{{color:var(--muted)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}} .card{{overflow:hidden}} .card img{{width:100%;display:block;aspect-ratio:16/9;object-fit:cover}}
.body{{padding:14px}} .score{{display:inline-grid;place-items:center;width:55px;height:32px;border-radius:10px;background:#173f3b;color:var(--accent);font-weight:800;margin-right:8px}}
.event{{display:inline-block;margin:10px 0 0;padding:5px 9px;background:#46391d;color:var(--warn);border-radius:999px;text-transform:capitalize;font-size:12px}} p,small{{color:var(--muted)}}
</style></head><body><main>
<h1>RobotTrace</h1><p class="lead">Physical-AI Edge-Case Miner — prioritizing rare robot safety events before human review in Labellerr.</p>
<section class="metrics">
  <div class="metric"><b>{metrics['total_frames']}</b><span>input frames</span></div>
  <div class="metric"><b>{metrics['selected_frames']}</b><span>review frames</span></div>
  <div class="metric"><b>{metrics['annotation_reduction_pct']}%</b><span>volume reduction</span></div>
  <div class="metric"><b>{metrics['event_recall_pct']}%</b><span>event-type recall</span></div>
</section>
<p class="lead"><strong>Equal-budget baseline:</strong> uniform sampling recovered {metrics['baselines']['uniform_event_recall_pct']}% of event types; random sampling averaged {metrics['baselines']['random_mean_event_recall_pct']}% across {metrics['baselines']['random_trials']} seeded trials.</p>
<h2>Prioritized review queue</h2><section class="grid">{''.join(cards)}</section>
</main></body></html>"""
    (output / "report.html").write_text(report, encoding="utf-8")
