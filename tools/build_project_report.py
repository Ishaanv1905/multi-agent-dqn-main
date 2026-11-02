from __future__ import annotations

from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Multi-Agent_Independent_DQN_Cloud_Autoscaling_Report.docx"

BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
INK = RGBColor(17, 24, 39)
MUTED = RGBColor(75, 85, 99)
LIGHT_FILL = "F2F4F7"
CALLOUT_FILL = "F4F6F9"


def set_cell_fill(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, width_in: float) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:type"), "dxa")
    tc_w.set(qn("w:w"), str(int(width_in * 1440)))


def set_table_grid(table, widths: list[float]) -> None:
    table.autofit = False
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(int(sum(widths) * 1440)))
    for row in table.rows:
        for idx, width in enumerate(widths):
            set_cell_width(row.cells[idx], width)
            row.cells[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_font(run, size=None, bold=None, color=None, italic=None) -> None:
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    if italic is not None:
        run.italic = italic


def add_para(doc, text: str, style: str | None = None, bold: bool = False, color=None, italic: bool = False):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.10
    run = p.add_run(text)
    set_font(run, bold=bold, color=color or INK, italic=italic)
    return p


def add_bullets(doc, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        run = p.add_run(item)
        set_font(run, color=INK)


def add_numbered(doc, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        run = p.add_run(item)
        set_font(run, color=INK)


def heading(doc, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    if level == 1:
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(8)
        size, color = 16, BLUE
    elif level == 2:
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        size, color = 13, BLUE
    else:
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        size, color = 12, DARK_BLUE
    for run in p.runs:
        set_font(run, size=size, bold=True, color=color)


def add_callout(doc, title: str, body: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_grid(table, [6.5])
    cell = table.cell(0, 0)
    set_cell_fill(cell, CALLOUT_FILL)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(title)
    set_font(r, bold=True, color=DARK_BLUE)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    r2 = p2.add_run(body)
    set_font(r2, color=INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_table(doc, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        set_cell_fill(cell, LIGHT_FILL)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(header)
        set_font(r, bold=True, color=INK)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(value)
            set_font(r, color=INK)
    set_table_grid(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def configure_document(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for style_name in ("Heading 1", "Heading 2", "Heading 3"):
        styles[style_name].font.name = "Calibri"
        styles[style_name]._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        styles[style_name]._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = footer.add_run("Multi-Agent Independent DQN for Cloud Autoscaling | Technical Report")
    set_font(r, size=9, color=MUTED)


def build() -> None:
    doc = Document()
    configure_document(doc)

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(2)
    r = title.add_run("Multi-Agent Independent DQN for Cloud Autoscaling")
    set_font(r, size=23, bold=True, color=INK)

    subtitle = doc.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(14)
    r = subtitle.add_run("Technical Project Report and Product Requirements Document")
    set_font(r, size=14, color=MUTED)

    metadata = [
        ("Project Type", "Reinforcement learning based cloud autoscaling system"),
        ("Primary Method", "Multi-Agent Independent Deep Q-Networks"),
        ("Extended Scope", "Live Docker metrics, 100k dataset, LSTM-style prediction, baseline comparison, cloud simulation"),
        ("Prepared Date", date.today().strftime("%B %d, %Y")),
        ("Repository", "C:\\Users\\Sid Grey\\Documents\\New project"),
    ]
    add_table(doc, ["Field", "Detail"], metadata, [1.65, 4.85])

    add_callout(
        doc,
        "Executive Summary",
        "The project implements a reinforcement learning autoscaler that replaces static threshold-only scaling with four independent DQN agents. The final build includes dataset-backed training, strict Docker live-metric execution, workload prediction, rule-based baseline comparison, automated artifacts, and dry-run cloud scaling adapters.",
    )

    heading(doc, "1. Project Purpose", 1)
    add_para(
        doc,
        "The project is designed to demonstrate how reinforcement learning can make autoscaling decisions for a cloud-style service under changing traffic. Instead of relying only on fixed CPU or latency thresholds, the system observes workload and performance metrics, chooses scaling actions, receives a reward based on operational quality, and improves its policy over time."
    )
    add_para(
        doc,
        "The final implementation is intentionally demo-ready: it supports offline repeatable training, live Docker traffic, strict no-fallback live metrics, comparison against a threshold baseline, and dashboard artifacts suitable for project evaluation."
    )

    heading(doc, "2. Objectives", 1)
    add_bullets(
        doc,
        [
            "Maintain low latency under variable request load.",
            "Reduce queue growth during spikes and bursty traffic.",
            "Scale replicas upward when demand rises and downward when demand falls.",
            "Avoid resource waste caused by unnecessary over-scaling.",
            "Compare learned autoscaling against a conventional threshold-based autoscaler.",
            "Support live Docker execution using real request and container metrics.",
            "Provide reportable artifacts: metrics CSVs, charts, dashboards, model checkpoints, and comparison summaries.",
        ],
    )

    heading(doc, "3. Extended Scope Compliance", 1)
    add_table(
        doc,
        ["Requirement", "Implemented Component", "Status"],
        [
            ["RL vs rule-based comparison", "baseline/threshold_policy.py and simulation/compare_policies.py", "Implemented"],
            ["Improved training and tuning", "Configurable 60-episode, 360-step defaults with DQN replay, target sync, epsilon decay", "Implemented"],
            ["Advanced prediction", "prediction/LSTMWorkloadPredictor adds predicted_request_rate to the state vector", "Implemented"],
            ["System optimization", "Reward shaping uses latency, queue, utilization, SLA, replica waste, and action pressure", "Implemented"],
            ["Cloud platform simulation", "cloud_sim adapters generate Kubernetes and AWS ECS dry-run scaling commands", "Implemented"],
            ["100k dataset", "data/borg_like_cloud_workload_100000.csv", "Implemented"],
            ["No silent mock fallback", "--strict-live mode fails if live Docker/app metrics are unavailable", "Implemented"],
        ],
        [2.05, 3.55, 0.9],
    )

    heading(doc, "4. System Architecture", 1)
    add_para(
        doc,
        "The architecture has six functional layers: workload data, live traffic, metrics collection, reinforcement learning environment, independent DQN agents, and visualization/reporting. These layers separate concerns so the same learning core can run against an offline workload dataset or live Docker metrics."
    )
    add_table(
        doc,
        ["Layer", "Responsibility"],
        [
            ["Historical workload data", "Provides repeatable offline training data through the 100,000-row CSV."],
            ["Docker live load", "Runs a Node.js app and k6 load generator to create real request traffic."],
            ["Metrics collection", "Combines Docker stats and Node /metrics output; strict live mode disables fallback."],
            ["Prediction", "Estimates near-future request rate and adds it to the observation vector."],
            ["Multi-agent environment", "Normalizes state, applies actions, updates replica count, and returns rewards."],
            ["Independent DQN agents", "Four agents learn separate Q-functions for CPU, memory, network, and scheduler control."],
            ["Visualization", "Exports metrics CSVs, SVG charts, dashboards, and comparison summaries."],
        ],
        [1.8, 4.7],
    )

    heading(doc, "5. Functional Components", 1)
    add_table(
        doc,
        ["Folder/File", "Technical Role"],
        [
            ["agents/", "DQN agent, Q-network, replay buffer, and multi-agent controller."],
            ["environment/", "Autoscaling environment, state conversion, action resolution, and reward engine."],
            ["metrics/", "Historical, hybrid, Docker, app, and strict live metric providers."],
            ["prediction/", "LSTM-style recurrent predictor for short-term workload forecasting."],
            ["baseline/", "Threshold autoscaling policy for rule-based comparison."],
            ["training/", "Training entry point and checkpoint generation."],
            ["simulation/", "Evaluation, policy comparison, and cloud scale dry-run scripts."],
            ["visualization/", "Dashboard, SVG chart, summary, and comparison artifact generation."],
            ["docker/", "Node.js service, Dockerfile, Docker Compose, and k6 load profile."],
            ["cloud_sim/", "Kubernetes and AWS ECS dry-run scale command adapters."],
            ["config.py", "Central hyperparameters, thresholds, dataset path, replica limits, and runtime settings."],
        ],
        [1.65, 4.85],
    )

    heading(doc, "6. Reinforcement Learning Design", 1)
    heading(doc, "6.1 Agent Model", 2)
    add_para(
        doc,
        "The autoscaler uses Multi-Agent Independent DQN. Each agent maintains its own Q-function and replay memory while sharing the same environment feedback. The four agents correspond to CPU, memory, network, and scheduler control concerns."
    )
    heading(doc, "6.2 Observation State", 2)
    add_bullets(
        doc,
        [
            "CPU utilization",
            "Memory utilization",
            "Network utilization",
            "Request rate",
            "Queue size",
            "Latency in milliseconds",
            "Replica count",
            "Predicted request rate",
        ],
    )
    heading(doc, "6.3 Action Space", 2)
    add_table(
        doc,
        ["Action", "Meaning"],
        [
            ["0", "Decrease capacity"],
            ["1", "Maintain current capacity"],
            ["2", "Increase capacity"],
        ],
        [1.1, 5.4],
    )
    heading(doc, "6.4 DQN Training Mechanics", 2)
    add_bullets(
        doc,
        [
            "Replay buffer stores state transitions for stable learning.",
            "Epsilon-greedy exploration balances exploration and exploitation.",
            "Target networks are synchronized periodically to reduce unstable updates.",
            "Model checkpoints are saved under timestamped model directories.",
            "Training defaults are tuned for extended runs while still allowing quick smoke tests.",
        ],
    )

    heading(doc, "7. Reward and Optimization Strategy", 1)
    add_para(
        doc,
        "The reward function measures operational quality rather than prediction correctness alone. It rewards low latency, stable queues, efficient utilization, and appropriate scaling. It penalizes SLA violations, queue buildup, over-scaling, and unsafe down-scaling under load."
    )
    add_table(
        doc,
        ["Reward Signal", "Purpose"],
        [
            ["Latency improvement", "Encourages actions that reduce user-facing response time."],
            ["Queue reduction", "Encourages early scaling before backlog grows."],
            ["SLA compliance", "Penalizes latency above the configured threshold."],
            ["Utilization efficiency", "Discourages idle over-provisioning."],
            ["Action pressure shaping", "Rewards scale-up under pressure and scale-down during low demand."],
        ],
        [2.0, 4.5],
    )

    heading(doc, "8. Dataset and Live Data Policy", 1)
    add_para(
        doc,
        "The project includes a 100,000-row workload dataset for offline training and repeatable evaluation. In live mode, the system reads Docker container resource data and Node application metrics. For strict client demonstrations, --strict-live disables dataset fallback and stops execution if live metrics are unavailable."
    )
    add_callout(
        doc,
        "Data Authenticity Note",
        "The DQN model generates scaling decisions. Metrics are supplied by either the workload CSV or live Docker/app telemetry. Strict live mode is the recommended path when a demonstration must avoid fallback or synthetic workload inputs.",
    )

    heading(doc, "9. Docker and Live Metrics Integration", 1)
    add_para(
        doc,
        "The Docker layer runs a Node.js service and a k6 load generator. The Node service exposes a /metrics endpoint with request rate, queue depth, and average latency. Docker stats provide CPU, memory, and network utilization for the running container."
    )
    add_numbered(
        doc,
        [
            "Start Docker Desktop and verify docker and docker compose are available.",
            "Run docker compose up --build from the docker folder.",
            "Run training or comparison with --live to use live metrics when available.",
            "Use --strict-live to require live telemetry and prevent fallback.",
        ],
    )

    heading(doc, "10. Evaluation and Comparison", 1)
    add_para(
        doc,
        "The final report workflow evaluates the learned policy and compares it with a threshold baseline. The comparison records average reward, average latency, SLA violation rate, and average replica usage. These metrics are written into CSV files and rendered into a comparison dashboard."
    )
    add_table(
        doc,
        ["Artifact", "Description"],
        [
            ["metrics.csv", "Step-level reward and system metrics for a run."],
            ["dashboard.html", "Run-level dashboard with reward, latency, queue, CPU, memory, replica, and traffic charts."],
            ["comparison_summary.csv", "Aggregated RL-vs-threshold comparison metrics."],
            ["comparison_dashboard.html", "Visual comparison dashboard for client or evaluator review."],
            ["models/run_*/*.npz", "Saved DQN checkpoint files for each independent agent."],
        ],
        [2.1, 4.4],
    )

    heading(doc, "11. Execution Workflow", 1)
    add_numbered(
        doc,
        [
            "Run the smoke test to confirm imports, environment behavior, baseline policy, and cloud adapters.",
            "Train DQN agents offline for a quick check or extended report-quality run.",
            "Start Docker and run strict live training when real-time telemetry is required.",
            "Evaluate the trained checkpoint using simulation/evaluate.py.",
            "Run simulation/compare_policies.py to compare DQN against threshold-based scaling.",
            "Open generated dashboards from the results directory and attach relevant screenshots to the submission if required.",
        ],
    )

    heading(doc, "12. Key Commands", 1)
    add_table(
        doc,
        ["Command", "Use"],
        [
            ["python tests/test_smoke.py", "Verify that the project components load and run."],
            ["python training/train_dqn.py --episodes 60 --steps 360", "Run extended offline DQN training."],
            ["docker compose up --build", "Start the live Node service and k6 load generator."],
            ["python training/train_dqn.py --episodes 5 --steps 120 --live --strict-live", "Train using live metrics only."],
            ["python simulation/evaluate.py run_YYYY_MM_DD_HHMMSS --steps 180", "Evaluate a trained model checkpoint."],
            ["python simulation/compare_policies.py run_YYYY_MM_DD_HHMMSS --steps 240", "Compare RL against the threshold baseline."],
            ["python simulation/cloud_scale_demo.py --platform kubernetes --replicas 4", "Show Kubernetes dry-run scale mapping."],
        ],
        [3.25, 3.25],
    )

    heading(doc, "13. Validation Summary", 1)
    add_bullets(
        doc,
        [
            "Offline smoke test passed after the extended-scope additions.",
            "A short DQN training run completed using the new state vector with predicted request rate.",
            "RL-vs-threshold comparison completed and generated comparison artifacts.",
            "Kubernetes and AWS ECS dry-run scaling commands were generated successfully.",
            "Docker live execution is ready for local verification once Docker Desktop is installed and running.",
        ],
    )

    heading(doc, "14. Limitations and Assumptions", 1)
    add_bullets(
        doc,
        [
            "The local environment used to build the project did not have Docker installed, so live container execution must be verified on a Docker-enabled machine.",
            "Offline mode is intended for repeatable training and does not claim to be production telemetry.",
            "Strict live mode should be used for client demonstrations that require live metrics only.",
            "Cloud platform integrations are dry-run simulations; they show command mapping but do not modify Kubernetes or AWS resources by default.",
            "The DQN implementation is pure NumPy for portability and explanation clarity rather than maximum training throughput.",
        ],
    )

    heading(doc, "15. Conclusion", 1)
    add_para(
        doc,
        "The project satisfies the final extended scope by combining Independent DQN autoscaling, workload prediction, live Docker metric support, strict no-fallback execution, baseline comparison, and cloud scaling simulation. It is suitable for demonstration as a practical reinforcement learning autoscaling prototype with clear technical artifacts and reproducible execution steps."
    )

    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
