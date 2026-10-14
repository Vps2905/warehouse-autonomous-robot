from __future__ import annotations

from .models import FrameRecord, ScoreBreakdown, SelectedFrame


def select_episodes(
    records: list[FrameRecord],
    scores: list[ScoreBreakdown],
    threshold: float = 17.0,
    episode_gap: int = 4,
    max_frames: int = 24,
) -> list[SelectedFrame]:
    candidates = [(r, s) for r, s in zip(records, scores) if s.total >= threshold]

    episodes: list[list[tuple[FrameRecord, ScoreBreakdown]]] = []
    for item in candidates:
        if not episodes or item[0].frame_id - episodes[-1][-1][0].frame_id > episode_gap:
            episodes.append([item])
        else:
            episodes[-1].append(item)

    representatives: list[SelectedFrame] = []
    for episode_id, episode in enumerate(episodes, start=1):
        record, score = max(episode, key=lambda item: item[1].total)
        representatives.append(SelectedFrame(record=record, score=score, episode_id=episode_id))

    representatives.sort(key=lambda item: item.score.total, reverse=True)
    selected = representatives[:max_frames]

    # Add diverse class coverage if a class exists but was lost during episode compression.
    covered = {d.label for item in selected for d in item.record.detections}
    all_labels = {d.label for record in records for d in record.detections}
    for label in sorted(all_labels - covered):
        options = [
            (r, s)
            for r, s in zip(records, scores)
            if any(d.label == label for d in r.detections)
        ]
        if options and len(selected) < max_frames:
            record, score = max(options, key=lambda item: item[1].total)
            selected.append(SelectedFrame(record=record, score=score, episode_id=len(episodes) + 1))

    return sorted(selected, key=lambda item: item.record.frame_id)
