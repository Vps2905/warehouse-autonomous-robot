from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from robottrace.export import compute_metrics, export_coco, export_manifest, export_report
from robottrace.io import load_records
from robottrace.sample_data import generate_sample_dataset
from robottrace.scoring import score_sequence
from robottrace.selection import select_episodes


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the RobotTrace Physical-AI edge-case demo")
    parser.add_argument("--threshold", type=float, default=17.0)
    parser.add_argument("--max-frames", type=int, default=24)
    parser.add_argument("--keep", action="store_true", help="Keep existing generated data")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    data_dir = root / "sample_data"
    output_dir = root / "output"
    if not args.keep:
        shutil.rmtree(data_dir, ignore_errors=True)
        shutil.rmtree(output_dir, ignore_errors=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    generate_sample_dataset(data_dir)
    records = load_records(data_dir)
    scores = score_sequence(records)
    selected = select_episodes(records, scores, threshold=args.threshold, max_frames=args.max_frames)

    export_coco(selected, output_dir)
    export_manifest(selected, output_dir)
    metrics = compute_metrics(records, selected)
    (output_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    export_report(selected, metrics, output_dir)

    print(json.dumps(metrics, indent=2))
    print(f"\nOpen: {output_dir / 'report.html'}")


if __name__ == "__main__":
    main()
