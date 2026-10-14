from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output" / "pdf" / "RobotTrace_Labellerr_Submission.pdf"
METRICS = json.loads((ROOT / "output" / "metrics.json").read_text(encoding="utf-8"))
MANIFEST = ROOT / "output" / "selection_manifest.csv"

NAVY = colors.HexColor("#081018")
PANEL = colors.HexColor("#11212E")
TEAL = colors.HexColor("#21C7A8")
BLUE = colors.HexColor("#4CA6FF")
MUTED = colors.HexColor("#536A78")
PALE = colors.HexColor("#EAF6F4")
LIGHT = colors.HexColor("#F5F8FA")


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 16 * mm, A4[0], 16 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.drawString(16 * mm, A4[1] - 10 * mm, "ROBOTTRACE  /  PHYSICAL-AI DATA TRIAGE")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Vijay P S  |  Page {doc.page}")
    canvas.restoreState()


def build() -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=29, textColor=NAVY, alignment=TA_LEFT, spaceAfter=8)
    kicker = ParagraphStyle("kicker", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=TEAL, spaceAfter=5)
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=5, spaceAfter=8)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=7, spaceAfter=5)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2, leading=13.2, textColor=colors.HexColor("#243640"), spaceAfter=6)
    small = ParagraphStyle("small", parent=body, fontSize=7.6, leading=10, textColor=MUTED)
    card_num = ParagraphStyle("card_num", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=18, leading=20, textColor=TEAL, alignment=TA_CENTER)
    card_label = ParagraphStyle("card_label", parent=styles["Normal"], fontName="Helvetica", fontSize=7.5, leading=9, textColor=NAVY, alignment=TA_CENTER)
    white_h = ParagraphStyle("white_h", parent=h2, textColor=colors.white, alignment=TA_CENTER)
    white_b = ParagraphStyle("white_b", parent=body, fontSize=8, leading=11, textColor=colors.HexColor("#DCE9EF"), alignment=TA_CENTER)

    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm,
        topMargin=23 * mm, bottomMargin=16 * mm, title="RobotTrace - Labellerr Submission",
        author="Vijay P S",
    )
    story = []

    story += [
        p("TAKE-HOME PROJECT - VIJAY P S", kicker),
        p("RobotTrace", title),
        p("My proof of concept for finding the few robot frames that are actually worth reviewing and sending to Labellerr.", ParagraphStyle("sub", parent=body, fontSize=12, leading=17, textColor=MUTED, spaceAfter=13)),
    ]

    metric_cards = [
        (str(METRICS["total_frames"]), "INPUT FRAMES"),
        (str(METRICS["selected_frames"]), "REVIEW FRAMES"),
        (f'{METRICS["annotation_reduction_pct"]:.1f}%', "VOLUME REDUCTION"),
        (f'{METRICS["event_recall_pct"]:.0f}%', "EVENT-TYPE RECALL"),
    ]
    metrics_table = Table(
        [[p(n, card_num) for n, _ in metric_cards], [p(label, card_label) for _, label in metric_cards]],
        colWidths=[43 * mm] * 4,
        rowHeights=[10 * mm, 9 * mm],
    )
    metrics_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#C9E4DF")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [metrics_table, Spacer(1, 10 * mm)]

    story += [
        p("What I noticed", h1),
        p("When a robot records a mission, most frames are normal and nearly identical. The useful training examples are usually short moments: a person enters the path, a forklift becomes occluded, the image blurs, or localization confidence drops. If a team uploads everything, reviewers spend time on repetition. If it samples every few seconds, it can miss the failure entirely.", body),
        p("Who I designed it for", h2),
        p("I designed this for a perception or data engineer working with AMRs, delivery robots, UAVs, or industrial robots. The aim is not to make the safety decision on the robot. It is to help the engineer find the incidents that deserve labeling and model debugging.", body),
        p("Why I did not build another annotation UI", h2),
        p("Labellerr already handles annotation, pre-annotations, review, tracking, QA, and export. Rebuilding those screens would not add much. I therefore worked on the step before annotation: selecting useful episodes, keeping the existing boxes, and recording why each frame was selected.", body),
        Spacer(1, 4 * mm),
    ]

    flow = Table([[p("1. ROBOT DATA", white_h), p("2. RISK SCORING", white_h), p("3. EPISODE MINING", white_h), p("4. LABELLERR", white_h)],
                  [p("Camera frames<br/>Detections<br/>Telemetry", white_b), p("Safety<br/>Quality<br/>Novelty", white_b), p("Remove repeats<br/>Pick key frames", white_b), p("Human correction<br/>QA and export", white_b)]], colWidths=[43 * mm] * 4, rowHeights=[12 * mm, 23 * mm])
    flow.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL),
        ("INNERGRID", (0, 0), (-1, -1), 1, NAVY),
        ("BOX", (0, 0), (-1, -1), 1, NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [flow, PageBreak()]

    story += [p("WHAT I TESTED", kicker), p("A small reproducible experiment", title)]
    images_dir = ROOT / "output" / "labellerr_upload" / "images"
    image_names = ["frame_0047.jpg", "frame_0066.jpg", "frame_0078.jpg", "frame_0096.jpg"]
    labels = [
        "Near collision / low clearance",
        "Forklift track occlusion",
        "Motion blur / rapid yaw",
        "Low light / localization drop",
    ]
    cells = []
    for name, label in zip(image_names, labels):
        img = Image(str(images_dir / name), width=78 * mm, height=43.9 * mm)
        cells.append([img, p(label, ParagraphStyle("caption", parent=small, alignment=TA_CENTER, fontName="Helvetica-Bold", textColor=NAVY))])
    grid = Table([[cells[0], cells[1]], [cells[2], cells[3]]], colWidths=[86 * mm, 86 * mm], rowHeights=[59 * mm, 59 * mm])
    grid.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#D8E1E6")),
        ("INNERGRID", (0, 0), (-1, -1), 5, colors.white),
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("LEFTPADDING", (0, 0), (-1, -1), 4 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 3 * mm),
    ]))
    story += [grid, Spacer(1, 4 * mm)]
    story += [
        p("How I tested it", h2),
        p("I generated a repeatable 120-frame warehouse sequence and inserted four known event types. The selector never reads those event labels; they are only used afterward to measure recall. Each frame is scored from path proximity, telemetry, image quality, tracking stability, and visual novelty. I then merge nearby alerts and keep one representative frame per episode.", body),
        p("What the result means", h2),
        p(f"The selector kept 4 of 120 frames and retained all four inserted event types. With the same four-frame budget, uniform sampling recovered {METRICS['baselines']['uniform_event_recall_pct']:.0f}% and seeded random sampling averaged {METRICS['baselines']['random_mean_event_recall_pct']:.1f}% over {METRICS['baselines']['random_trials']} trials. This tells me the selection logic is worth testing on real logs. It does <b>not</b> prove production accuracy.", body),
        PageBreak(),
    ]

    story += [p("MY NEXT STEPS", kicker), p("What I would test next", title)]
    validation_rows = [
        ("1", "Customer discovery", "Interview 3 robotics data leads: is the bigger pain pre-upload triage, post-upload search, or the correction feedback loop?"),
        ("2", "Real-data trial", "Run on 30-60 minutes of a ROS bag or UAV log with synchronized camera and telemetry."),
        ("3", "Baseline comparison", "Compare random sampling, uniform sampling, and RobotTrace using useful events found per 100 reviewed frames."),
        ("4", "Labellerr integration", "Create a project, upload selected frames and COCO pre-annotations, then route uncertain cases through review."),
        ("5", "Learning loop", "Use corrected labels to calibrate risk weights and detector confidence for each robot and operating domain."),
    ]
    vr = [[p("STEP", small), p("ACTION", small), p("SUCCESS SIGNAL", small)]]
    for num, action, signal in validation_rows:
        vr.append([p(num, card_num), p(action, ParagraphStyle("rowh", parent=body, fontName="Helvetica-Bold", textColor=NAVY)), p(signal, body)])
    table = Table(vr, colWidths=[18 * mm, 42 * mm, 112 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D3DEE4")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
    ]))
    story += [table, Spacer(1, 6 * mm)]
    story += [
        p("What I included", h2),
        p("The bundle contains the runnable selector, data generator, four automated tests, selected images, a CSV manifest, COCO pre-annotations, robot metadata, an HTML report, a safe Labellerr SDK bridge, and the documentation needed to reproduce the run.", body),
        p("A correction I made during integration", h2),
        p("My first COCO export stored confidence and telemetry in an attributes object. Labellerr's documentation expects template-matched attributes as an array. Because these fields are robot metadata rather than annotation answers, I removed them from COCO and placed them in frame_metadata.jsonl. The COCO file now stays standard and the metadata is still available.", body),
        p("What is still missing", h2),
        p("The demo uses synthetic detections and telemetry. A real version needs detector/tracker outputs plus synchronized depth or LiDAR. The risk weights also need calibration for each robot and site. I would validate the workflow with a customer before building a full integration.", body),
        p("Time spent", h2),
        p("The project was completed from September 18 to September 21, 2026, covering platform research, problem framing, implementation, deterministic testing, analysis, and documentation.", body),
        Spacer(1, 4 * mm),
        p("Labellerr capabilities reviewed", h2),
        p("Official documentation reviewed for datasets, project creation, COCO pre-annotation upload, and active-learning workflows. Sources: docs.labellerr.com/sdk/create-dataset-sdk, /sdk/create-project-sdk, /sdk/upload-preannotation-sdk, and /features/auto-label-jobs (accessed September 21, 2026).", small),
        PageBreak(),
    ]

    story += [p("HOW I WOULD EXTEND IT", kicker), p("Closing the learning loop", title)]
    model_flow = Table(
        [[
            p("1. LABELLERR", white_h),
            p("2. HF DATASET", white_h),
            p("3. FINE-TUNE", white_h),
            p("4. NVIDIA EDGE", white_h),
        ], [
            p("Human-corrected<br/>COCO labels", white_b),
            p("ImageFolder<br/>objects schema", white_b),
            p("D-FINE /<br/>RT-DETR", white_b),
            p("ONNX / TensorRT<br/>DeepStream", white_b),
        ]],
        colWidths=[43 * mm] * 4,
        rowHeights=[12 * mm, 23 * mm],
    )
    model_flow.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL),
        ("INNERGRID", (0, 0), (-1, -1), 1, NAVY),
        ("BOX", (0, 0), (-1, -1), 1, NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [model_flow, Spacer(1, 7 * mm)]
    story += [
        p("The handoff I implemented", h1),
        p("I added <b>prepare_hf_dataset.py</b> so a corrected Labellerr COCO export can become Hugging Face ImageFolder metadata. It creates deterministic train and validation folders with image IDs, boxes, areas, and zero-based categories. The fourth automated test checks this output.", body),
        p("My first real-data experiment", h2),
        p("I would start with several hundred human-corrected frames. D-FINE Small would be my compact baseline and RT-DETR v2 R18 the real-time comparison. I would split by mission or site instead of mixing neighboring frames, then report per-class mAP/mAR and manually review missed people and obstacles.", body),
        p("How I would take it to NVIDIA edge hardware", h2),
        p("After the model passes the real validation set, I would export it to ONNX/TensorRT and benchmark it in DeepStream on the target Jetson. I would measure p50/p95 latency, FPS, memory, power, and thermals before considering INT8 quantization.", body),
        p("Production gates", h2),
    ]
    gates = [
        ("Data", "Real corrected labels; mission-level train/validation separation"),
        ("Model", "Per-class mAP/mAR and safety-critical false-negative review"),
        ("Export", "Source and TensorRT outputs agree within an accepted tolerance"),
        ("Edge", "Stable p95 latency, memory, power, and thermals in a mission-length soak test"),
    ]
    gate_table = Table(
        [[p("GATE", small), p("REQUIRED EVIDENCE", small)]]
        + [[p(name, ParagraphStyle("gate", parent=body, fontName="Helvetica-Bold", textColor=NAVY)), p(evidence, body)] for name, evidence in gates],
        colWidths=[35 * mm, 137 * mm],
        repeatRows=1,
    )
    gate_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D3DEE4")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
    ]))
    story += [gate_table, Spacer(1, 6 * mm)]
    story += [
        p("What I have not claimed", h2),
        p("I did not run a paid Hugging Face training job or a Jetson/DeepStream benchmark. Those steps need a reviewed real dataset, account credentials, compute approval, and the target hardware. The repository provides the tested data handoff and the checks I would use next.", body),
        p("Sources", h2),
        p("Hugging Face Transformers object-detection guidance and the live NVIDIA skills catalog were reviewed on September 21, 2026. Detailed commands, safety checks, and model/deployment choices are documented in docs/MODEL_FLYWHEEL.md.", small),
    ]

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    return OUT


if __name__ == "__main__":
    print(build())
