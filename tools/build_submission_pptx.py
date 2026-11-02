from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape
import shutil
import zipfile

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "outputs" / "manual-20260512-ppt" / "presentations" / "autoscaling-submission"
ASSETS = WORK / "assets"
OUT = WORK / "output" / "Intelligent_Cloud_Autoscaling_Submission_Deck.pptx"
PROJECT_OUT = ROOT / "Intelligent_Cloud_Autoscaling_Submission_Deck.pptx"

SLIDE_W = 12192000
SLIDE_H = 6858000


def emu(inches: float) -> int:
    return int(inches * 914400)


def xml(text: str) -> str:
    return escape(text, {'"': "&quot;"})


def color(hex_value: str) -> str:
    return hex_value.replace("#", "").upper()


@dataclass
class Slide:
    title: str
    subtitle: str = ""
    elements: list[str] = field(default_factory=list)
    rels: list[tuple[str, str]] = field(default_factory=list)


class DeckBuilder:
    def __init__(self) -> None:
        self.slides: list[Slide] = []
        self.image_counter = 0
        self.media_map: dict[Path, str] = {}

    def add_slide(self, title: str, subtitle: str = "") -> Slide:
        slide = Slide(title, subtitle)
        self.slides.append(slide)
        return slide

    def add_image_rel(self, slide: Slide, image_path: Path) -> tuple[str, str]:
        image_path = image_path.resolve()
        if image_path not in self.media_map:
            self.image_counter += 1
            self.media_map[image_path] = f"image{self.image_counter}{image_path.suffix.lower()}"
        rid = f"rId{len(slide.rels) + 2}"
        slide.rels.append((rid, f"../media/{self.media_map[image_path]}"))
        return rid, self.media_map[image_path]


def textbox(x, y, w, h, text, size=24, bold=False, fill=None, line=None, font_color="#111827", align="l", name="Text"):
    fill_xml = f'<a:solidFill><a:srgbClr val="{color(fill)}"/></a:solidFill>' if fill else '<a:noFill/>'
    line_xml = f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{color(line)}"/></a:solidFill></a:ln>' if line else '<a:ln><a:noFill/></a:ln>'
    paragraphs = []
    for part in text.split("\n"):
        paragraphs.append(
            f'''<a:p><a:pPr algn="{align}"/><a:r><a:rPr lang="en-US" sz="{int(size*100)}" b="{1 if bold else 0}"><a:solidFill><a:srgbClr val="{color(font_color)}"/></a:solidFill><a:latin typeface="Aptos"/></a:rPr><a:t>{xml(part)}</a:t></a:r><a:endParaRPr lang="en-US" sz="{int(size*100)}"/></a:p>'''
        )
    return f'''
<p:sp>
  <p:nvSpPr><p:cNvPr id="{next_id()}" name="{xml(name)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
  <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill_xml}{line_xml}</p:spPr>
  <p:txBody><a:bodyPr wrap="square" lIns="91440" tIns="45720" rIns="91440" bIns="45720"/><a:lstStyle/>{''.join(paragraphs)}</p:txBody>
</p:sp>'''


def rect(x, y, w, h, fill="#FFFFFF", line="#D1D5DB", radius=False, name="Shape"):
    geom = "roundRect" if radius else "rect"
    return f'''
<p:sp>
  <p:nvSpPr><p:cNvPr id="{next_id()}" name="{xml(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
  <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{color(fill)}"/></a:solidFill><a:ln w="9525"><a:solidFill><a:srgbClr val="{color(line)}"/></a:solidFill></a:ln></p:spPr>
  <p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>
</p:sp>'''


def line(x1, y1, x2, y2, stroke="#0F766E", width=2):
    return f'''
<p:cxnSp>
  <p:nvCxnSpPr><p:cNvPr id="{next_id()}" name="Connector"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>
  <p:spPr><a:xfrm><a:off x="{min(x1,x2)}" y="{min(y1,y2)}"/><a:ext cx="{abs(x2-x1)}" cy="{abs(y2-y1)}"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="{int(width*12700)}"><a:solidFill><a:srgbClr val="{color(stroke)}"/></a:solidFill><a:tailEnd type="triangle"/></a:ln></p:spPr>
</p:cxnSp>'''


def picture(slide: Slide, builder: DeckBuilder, path: Path, x, y, w, h, name="Image"):
    rid, _ = builder.add_image_rel(slide, path)
    return f'''
<p:pic>
  <p:nvPicPr><p:cNvPr id="{next_id()}" name="{xml(name)}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>
  <p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
  <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:ln><a:noFill/></a:ln></p:spPr>
</p:pic>'''


_id = 100


def next_id() -> int:
    global _id
    _id += 1
    return _id


def fit_image(path: Path, box_x, box_y, box_w, box_h) -> tuple[int, int, int, int]:
    im = Image.open(path)
    iw, ih = im.size
    scale = min(box_w / iw, box_h / ih)
    w = int(iw * scale)
    h = int(ih * scale)
    return int(box_x + (box_w - w) / 2), int(box_y + (box_h - h) / 2), w, h


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def title_block(slide: Slide, eyebrow: str = "Technical Project Submission") -> None:
    slide.elements.append(textbox(emu(0.42), emu(0.22), emu(4.2), emu(0.26), eyebrow.upper(), 8.5, True, font_color="#0F766E"))
    slide.elements.append(textbox(emu(0.42), emu(0.48), emu(8.8), emu(0.58), slide.title, 21, True, font_color="#0F172A"))
    if slide.subtitle:
        slide.elements.append(textbox(emu(0.45), emu(1.03), emu(9.2), emu(0.42), slide.subtitle, 9.8, False, font_color="#475569"))
    slide.elements.append(line(emu(0.45), emu(1.43), emu(12.9), emu(1.43), "#CBD5E1", 1))


def metric_card(label: str, value: str, x: float, y: float, accent="#0F766E") -> list[str]:
    return [
        rect(emu(x), emu(y), emu(2.25), emu(0.95), "#FFFFFF", "#D7DEE8", True),
        textbox(emu(x + 0.08), emu(y + 0.08), emu(2.05), emu(0.24), label.upper(), 7.8, True, font_color="#64748B"),
        textbox(emu(x + 0.08), emu(y + 0.37), emu(2.05), emu(0.43), value, 20, True, font_color=accent),
    ]


def build_deck() -> DeckBuilder:
    b = DeckBuilder()
    fig = lambda n: next(ASSETS.glob(f"fig_{n:02d}.*"))

    s = b.add_slide("Intelligent Cloud Resource Allocation", "Multi-Agent Reinforcement Learning with real-time containerized scaling")
    s.elements += [
        rect(0, 0, SLIDE_W, SLIDE_H, "#F8FAFC", "#F8FAFC"),
        textbox(emu(0.62), emu(0.52), emu(2.6), emu(0.34), "BITS ZG628T DISSERTATION", 9, True, font_color="#0F766E"),
        textbox(emu(0.58), emu(1.13), emu(7.3), emu(1.55), "Intelligent Cloud\nResource Allocation", 37, True, font_color="#0F172A"),
        textbox(emu(0.62), emu(2.75), emu(5.9), emu(0.58), "Using Multi-Agent Reinforcement Learning, Independent DQN, PPO/MAPPO, live Docker traffic, and workload prediction.", 15, False, font_color="#334155"),
        rect(emu(8.0), emu(0.0), emu(5.33), emu(7.5), "#0F172A", "#0F172A"),
    ]
    ix, iy, iw, ih = fit_image(fig(8), emu(8.18), emu(1.0), emu(4.85), emu(3.2))
    s.elements.append(picture(s, b, fig(8), ix, iy, iw, ih, "Architecture preview"))
    s.elements += [
        textbox(emu(8.25), emu(4.65), emu(4.45), emu(0.6), "Submission-ready technical deck", 18, True, font_color="#FFFFFF"),
        textbox(emu(8.25), emu(5.22), emu(4.3), emu(0.74), "A compact presentation of problem, design, algorithms, experiments, and extended-scope validation.", 11, False, font_color="#CBD5E1"),
    ]
    s.elements += metric_card("Dataset", "100k rows", 0.62, 5.82)
    s.elements += metric_card("Agents", "4 MARL", 3.05, 5.82)
    s.elements += metric_card("Action Space", "3 actions", 5.48, 5.82)

    s = b.add_slide("The autoscaling gap", "Static thresholds react after pressure appears; the project reframes autoscaling as a learning problem.")
    title_block(s)
    s.elements += [
        textbox(emu(0.7), emu(1.75), emu(4.1), emu(0.75), "Operational problem", 24, True, font_color="#0F172A"),
        textbox(emu(0.74), emu(2.5), emu(4.5), emu(2.7), bullets(["Workloads change continuously", "CPU-only rules miss queue and latency pressure", "Late scaling causes SLA risk", "Over-scaling wastes replicas and cost"]), 15, False, font_color="#334155"),
        textbox(emu(6.0), emu(1.75), emu(4.4), emu(0.75), "Project response", 24, True, font_color="#0F172A"),
        textbox(emu(6.04), emu(2.5), emu(5.2), emu(2.7), bullets(["Observe multi-resource state", "Forecast near-future demand", "Train independent DQN agents", "Compare against PPO/MAPPO and thresholds", "Validate through Docker-generated traffic"]), 15, False, font_color="#334155"),
        rect(emu(0.67), emu(5.62), emu(11.9), emu(0.72), "#ECFDF5", "#99F6E4", True),
        textbox(emu(0.82), emu(5.76), emu(11.4), emu(0.35), "Thesis: a reward-driven multi-agent policy can make scaling decisions earlier and more efficiently than fixed threshold control.", 14, True, font_color="#0F766E"),
    ]

    s = b.add_slide("Extended scope is fully represented", "The final build goes beyond simulation by adding live metrics, prediction, comparison, and cloud adapters.")
    title_block(s)
    headers = ["Requirement", "Implementation", "Proof"]
    rows = [
        ("RL vs threshold", "Independent DQN and PPO/MAPPO compared with rule-based baselines", "comparison dashboards"),
        ("Training depth", "Replay buffer, target network, epsilon decay, longer tuned runs", "reward curves"),
        ("Prediction", "LSTM-style request-rate feature in state vector", "prediction module"),
        ("Live metrics", "Docker stats + Node /metrics + k6 traffic", "runtime screenshots"),
        ("Cloud simulation", "Kubernetes and AWS ECS dry-run scale commands", "cloud_sim adapters"),
    ]
    y = 1.72
    for i, h in enumerate(headers):
        s.elements.append(textbox(emu([0.75, 4.0, 8.9][i]), emu(y), emu([3.0, 4.45, 2.55][i]), emu(0.38), h, 11, True, fill="#E2E8F0", line="#CBD5E1", font_color="#0F172A"))
    y += 0.46
    for r, row in enumerate(rows):
        fill = "#FFFFFF" if r % 2 == 0 else "#F8FAFC"
        for i, val in enumerate(row):
            s.elements.append(textbox(emu([0.75, 4.0, 8.9][i]), emu(y), emu([3.0, 4.45, 2.55][i]), emu(0.72), val, 9.5, i == 0, fill=fill, line="#E5E7EB", font_color="#111827"))
        y += 0.78

    s = b.add_slide("System architecture", "A modular pipeline connects traffic, metrics, prediction, multi-agent decisioning, and scaling actions.")
    title_block(s)
    ix, iy, iw, ih = fit_image(fig(8), emu(0.65), emu(1.65), emu(8.4), emu(4.72))
    s.elements.append(picture(s, b, fig(8), ix, iy, iw, ih, "Architecture"))
    s.elements.append(textbox(emu(9.25), emu(1.8), emu(3.35), emu(3.9), bullets(["User requests enter through load balancing", "Docker services expose runtime metrics", "LSTM-style predictor adds demand context", "MARL agents vote on resource actions", "Scaling commands map to Docker, Kubernetes, or AWS ECS"]), 13.2, False, font_color="#334155"))

    s = b.add_slide("Reinforcement learning environment", "The environment transforms telemetry into observations and returns rewards tied to autoscaling quality.")
    title_block(s)
    ix, iy, iw, ih = fit_image(fig(9), emu(0.55), emu(1.65), emu(7.45), emu(4.78))
    s.elements.append(picture(s, b, fig(9), ix, iy, iw, ih, "RL environment"))
    s.elements += [
        textbox(emu(8.25), emu(1.7), emu(3.9), emu(0.42), "Environment contract", 18, True, font_color="#0F172A"),
        textbox(emu(8.25), emu(2.25), emu(3.9), emu(2.6), bullets(["State: CPU, memory, network, request rate, queue, latency, replicas, predicted rate", "Actions: decrease, maintain, increase", "Reward: latency + queue + SLA + utilization + cost shaping"]), 12.2, False, font_color="#334155"),
        rect(emu(8.25), emu(5.15), emu(3.65), emu(0.75), "#F0FDFA", "#99F6E4", True),
        textbox(emu(8.38), emu(5.3), emu(3.35), emu(0.36), "Goal: stable service with efficient replicas", 12.2, True, font_color="#0F766E"),
    ]

    s = b.add_slide("Agent design and reward logic", "Four independent agents specialize by resource dimension while sharing the same system consequence signal.")
    title_block(s)
    agents = [("CPU Agent", "utilization pressure"), ("Memory Agent", "memory pressure"), ("Network Agent", "bandwidth pressure"), ("Scheduler", "replica count")]
    for i, (a, d) in enumerate(agents):
        x = 0.75 + i * 3.05
        s.elements += [
            rect(emu(x), emu(1.82), emu(2.55), emu(1.12), "#FFFFFF", "#CBD5E1", True),
            textbox(emu(x + 0.13), emu(1.98), emu(2.25), emu(0.3), a, 14, True, font_color="#0F172A"),
            textbox(emu(x + 0.13), emu(2.34), emu(2.25), emu(0.28), d, 9.5, False, font_color="#64748B"),
        ]
    s.elements += [
        textbox(emu(0.85), emu(3.58), emu(4.6), emu(0.42), "DQN mechanics", 17, True, font_color="#0F172A"),
        textbox(emu(0.86), emu(4.08), emu(4.5), emu(1.45), bullets(["Replay buffer", "Epsilon-greedy exploration", "Target network synchronization", "Per-agent Q-network checkpoints"]), 12.5, False, font_color="#334155"),
        textbox(emu(6.6), emu(3.58), emu(4.8), emu(0.42), "Reward shaping", 17, True, font_color="#0F172A"),
        textbox(emu(6.62), emu(4.08), emu(4.85), emu(1.45), bullets(["Positive: lower latency, shrinking queue, efficient utilization", "Penalty: SLA breach, queue explosion, idle over-scaling", "Action shaping: scale up under pressure, scale down during idle"]), 12.5, False, font_color="#334155"),
    ]

    s = b.add_slide("Prediction and dataset strategy", "The state includes a near-future request-rate signal trained from a 100,000-record workload history.")
    title_block(s)
    s.elements += metric_card("Workload history", "100,000", 0.75, 1.75)
    s.elements += metric_card("State features", "8", 3.18, 1.75)
    s.elements += metric_card("Control actions", "3", 5.61, 1.75)
    s.elements += [
        textbox(emu(0.8), emu(3.15), emu(5.1), emu(0.46), "Why prediction matters", 18, True, font_color="#0F172A"),
        textbox(emu(0.82), emu(3.68), emu(5.25), emu(1.55), "The predictor helps the autoscaler react before latency and queue pressure become visible. This is especially important during traffic ramps and burst windows.", 15, False, font_color="#334155"),
        textbox(emu(7.2), emu(1.75), emu(4.5), emu(3.5), bullets(["Offline mode: reproducible 100k-row training", "Live mode: Docker/application telemetry", "Strict live mode: no silent CSV fallback", "Prediction feature: predicted_request_rate"]), 14, False, font_color="#334155"),
    ]

    s = b.add_slide("Docker live execution path", "The project can train and compare policies against live traffic from a containerized Node service.")
    title_block(s)
    ix, iy, iw, ih = fit_image(fig(1), emu(0.65), emu(1.75), emu(5.75), emu(3.35))
    s.elements.append(picture(s, b, fig(1), ix, iy, iw, ih, "Docker logs"))
    s.elements += [
        textbox(emu(6.75), emu(1.75), emu(4.95), emu(0.45), "Live metric sources", 18, True, font_color="#0F172A"),
        textbox(emu(6.78), emu(2.35), emu(5.05), emu(1.9), bullets(["Docker stats: CPU, memory, network", "Node /metrics: request rate, queue depth, average latency", "k6: changing traffic profile", "strict-live: fails if live telemetry is unavailable"]), 12.7, False, font_color="#334155"),
        rect(emu(6.75), emu(4.75), emu(4.9), emu(0.82), "#EFF6FF", "#BFDBFE", True),
        textbox(emu(6.9), emu(4.92), emu(4.55), emu(0.36), "This keeps the demo defensible: live-only means live-only.", 12.5, True, font_color="#1D4ED8"),
    ]

    s = b.add_slide("DQN training evidence", "The DQN run produces measurable latency, reward, queue, and utilization traces.")
    title_block(s)
    for idx, n in enumerate([10, 11, 12, 13]):
        x = 0.62 + (idx % 2) * 6.25
        y = 1.66 + (idx // 2) * 2.38
        ix, iy, iw, ih = fit_image(fig(n), emu(x), emu(y), emu(5.65), emu(1.9))
        s.elements.append(rect(emu(x - 0.03), emu(y - 0.03), emu(5.71), emu(1.96), "#FFFFFF", "#E5E7EB"))
        s.elements.append(picture(s, b, fig(n), ix, iy, iw, ih, f"DQN chart {n}"))

    s = b.add_slide("DQN scaling behavior", "Replica and traffic curves show whether the learned policy adapts when demand changes.")
    title_block(s)
    for idx, n in enumerate([14, 15, 16]):
        x = 0.62 + idx * 4.18
        ix, iy, iw, ih = fit_image(fig(n), emu(x), emu(1.8), emu(3.75), emu(2.15))
        s.elements.append(rect(emu(x - 0.03), emu(1.77), emu(3.81), emu(2.21), "#FFFFFF", "#E5E7EB"))
        s.elements.append(picture(s, b, fig(n), ix, iy, iw, ih, f"DQN scaling {n}"))
    s.elements += [
        textbox(emu(0.72), emu(4.58), emu(11.6), emu(1.15), "Interpretation: queue and latency are the most direct service-quality indicators, while replica count and utilization show whether the policy is achieving that quality efficiently rather than simply over-provisioning.", 16, False, font_color="#334155"),
    ]

    s = b.add_slide("PPO/MAPPO training evidence", "PPO/MAPPO provides a stability-oriented comparison against value-based DQN.")
    title_block(s)
    for idx, n in enumerate([17, 18, 19, 20]):
        x = 0.72 + (idx % 4) * 3.05
        ix, iy, iw, ih = fit_image(fig(n), emu(x), emu(1.9), emu(2.7), emu(2.0))
        s.elements.append(rect(emu(x - 0.03), emu(1.87), emu(2.76), emu(2.06), "#FFFFFF", "#E5E7EB"))
        s.elements.append(picture(s, b, fig(n), ix, iy, iw, ih, f"PPO chart {n}"))
    s.elements += [
        textbox(emu(0.85), emu(4.62), emu(5.5), emu(0.42), "Observed strength", 17, True, font_color="#0F172A"),
        textbox(emu(0.86), emu(5.12), emu(5.65), emu(0.9), "PPO/MAPPO is expected to preserve SLA more smoothly because clipped policy updates reduce unstable policy jumps.", 13.5, False, font_color="#334155"),
        textbox(emu(7.05), emu(4.62), emu(4.2), emu(0.42), "Trade-off", 17, True, font_color="#0F172A"),
        textbox(emu(7.06), emu(5.12), emu(4.55), emu(0.9), "Independent DQN remains easier to explain for the three-action scaling decision.", 13.5, False, font_color="#334155"),
    ]

    s = b.add_slide("Algorithm comparison", "The final report compares learning families and baseline policies using operational metrics.")
    title_block(s)
    ix, iy, iw, ih = fit_image(fig(21), emu(0.7), emu(1.8), emu(5.9), emu(3.0))
    s.elements.append(picture(s, b, fig(21), ix, iy, iw, ih, "Comparison table"))
    s.elements += [
        textbox(emu(7.0), emu(1.86), emu(4.9), emu(0.46), "Comparison dimensions", 18, True, font_color="#0F172A"),
        textbox(emu(7.03), emu(2.42), emu(4.8), emu(2.15), bullets(["Learning type", "Training stability", "SLA preservation", "Latency control", "Workload adaptation", "Resource optimization"]), 13.5, False, font_color="#334155"),
        rect(emu(0.72), emu(5.25), emu(11.5), emu(0.82), "#F8FAFC", "#CBD5E1", True),
        textbox(emu(0.92), emu(5.44), emu(11.0), emu(0.33), "The deck evaluates not only reward, but also whether the autoscaler protects latency while avoiding wasteful replica growth.", 12.6, True, font_color="#0F172A"),
    ]

    s = b.add_slide("Independent DQN vs threshold baseline", "Baseline comparison makes the learned policy defensible against conventional cloud autoscaling.")
    title_block(s)
    ix, iy, iw, ih = fit_image(fig(22), emu(0.68), emu(1.72), emu(7.0), emu(4.5))
    s.elements.append(picture(s, b, fig(22), ix, iy, iw, ih, "DQN baseline comparison"))
    s.elements += [
        textbox(emu(8.02), emu(1.84), emu(3.9), emu(0.42), "Why this matters", 18, True, font_color="#0F172A"),
        textbox(emu(8.04), emu(2.38), emu(4.0), emu(2.15), bullets(["Threshold rules are the practical baseline", "RL can learn from queue and latency consequences", "Replica efficiency is evaluated alongside SLA behaviour"]), 13, False, font_color="#334155"),
    ]

    s = b.add_slide("MAPPO vs threshold baseline", "The policy-gradient baseline validates stability and SLA-oriented scaling behaviour.")
    title_block(s)
    ix, iy, iw, ih = fit_image(fig(23), emu(0.72), emu(1.72), emu(7.2), emu(4.45))
    s.elements.append(picture(s, b, fig(23), ix, iy, iw, ih, "MAPPO baseline comparison"))
    s.elements += [
        textbox(emu(8.28), emu(1.85), emu(3.7), emu(0.42), "Result framing", 18, True, font_color="#0F172A"),
        textbox(emu(8.3), emu(2.38), emu(3.8), emu(2.1), "PPO/MAPPO is positioned as the stable policy-learning path, while Independent DQN is positioned as the simpler discrete-action path. Both are evaluated against threshold control.", 13, False, font_color="#334155"),
    ]

    s = b.add_slide("Real-time proof objects", "Screenshots from the running project demonstrate Docker traffic generation and monitoring artifacts.")
    title_block(s)
    for idx, n in enumerate([24, 2, 1]):
        x = 0.62 + idx * 4.2
        ix, iy, iw, ih = fit_image(fig(n), emu(x), emu(1.72), emu(3.75), emu(2.2))
        s.elements.append(rect(emu(x - 0.03), emu(1.69), emu(3.81), emu(2.26), "#FFFFFF", "#E5E7EB"))
        s.elements.append(picture(s, b, fig(n), ix, iy, iw, ih, f"runtime proof {n}"))
    s.elements.append(textbox(emu(0.75), emu(4.58), emu(11.5), emu(1.0), "The real-time path uses a Node.js service inside Docker and k6 load generation. Metrics from the service and container runtime feed the same environment used by the learning agents.", 15, False, font_color="#334155"))

    s = b.add_slide("Execution artifacts and reproducibility", "Every major run produces checkpoints, metrics, charts, dashboards, and comparison summaries.")
    title_block(s)
    cols = [("Training", ["models/run_*", "results/run_*", "reward and latency curves"]), ("Evaluation", ["simulation/evaluate.py", "dashboard.html", "metrics.csv"]), ("Comparison", ["rl_metrics.csv", "threshold_metrics.csv", "comparison_dashboard.html"]), ("Cloud dry-run", ["kubectl scale", "aws ecs update-service", "no production mutation"])]
    for i, (h, items) in enumerate(cols):
        x = 0.72 + i * 3.05
        s.elements += [
            rect(emu(x), emu(1.92), emu(2.6), emu(3.55), "#FFFFFF", "#CBD5E1", True),
            textbox(emu(x + 0.15), emu(2.12), emu(2.3), emu(0.34), h, 14, True, font_color="#0F172A"),
            textbox(emu(x + 0.17), emu(2.72), emu(2.25), emu(1.8), bullets(items), 10.5, False, font_color="#334155"),
        ]

    s = b.add_slide("Submission-level findings", "The project demonstrates that learning-based autoscaling can be evaluated as an operational control system.")
    title_block(s)
    s.elements += [
        textbox(emu(0.8), emu(1.82), emu(5.3), emu(0.46), "Key technical findings", 19, True, font_color="#0F172A"),
        textbox(emu(0.82), emu(2.44), emu(5.5), emu(2.5), bullets(["Multi-resource state is more informative than CPU-only rules", "Prediction helps agents reason about near-future demand", "Reward shaping must balance latency, queue, utilization, and replica cost", "PPO/MAPPO is smoother; DQN is simpler and discrete-action friendly"]), 13.5, False, font_color="#334155"),
        textbox(emu(7.1), emu(1.82), emu(4.8), emu(0.46), "Conclusion", 19, True, font_color="#0F172A"),
        textbox(emu(7.12), emu(2.44), emu(4.8), emu(2.4), "The final system satisfies the extended project scope: Independent DQN, PPO/MAPPO comparison, strict live Docker metric support, LSTM-style forecasting, baseline evaluation, dashboards, and cloud-adapter simulation.", 15, False, font_color="#334155"),
        rect(emu(0.78), emu(5.55), emu(11.3), emu(0.72), "#ECFDF5", "#99F6E4", True),
        textbox(emu(0.95), emu(5.72), emu(10.85), emu(0.3), "Final message: the project is a practical, defensible reinforcement-learning autoscaling prototype.", 13, True, font_color="#0F766E"),
    ]

    s = b.add_slide("Future work", "The prototype is ready for extension from local Docker proof-of-concept to production-style orchestration.")
    title_block(s)
    future = [
        ("Kubernetes deployment", "Connect scheduler decisions to HPA or deployment replica APIs with safety limits."),
        ("Cloud API integration", "Extend dry-run AWS ECS adapter into authenticated controlled updates."),
        ("Monitoring stack", "Add Prometheus, Grafana, and alerting around SLA and scaling events."),
        ("Algorithm upgrades", "Evaluate Double DQN, Dueling DQN, SAC, A3C, or centralized-training multi-agent variants."),
        ("Prediction validation", "Track predictor error and compare with transformer or statistical forecasting methods."),
    ]
    for i, (h, body) in enumerate(future):
        y = 1.65 + i * 0.86
        s.elements.append(textbox(emu(0.95), emu(y), emu(3.1), emu(0.35), h, 13, True, font_color="#0F172A"))
        s.elements.append(textbox(emu(4.05), emu(y), emu(7.8), emu(0.42), body, 11.5, False, font_color="#334155"))
        s.elements.append(line(emu(0.95), emu(y + 0.62), emu(12.0), emu(y + 0.62), "#E5E7EB", 1))

    s = b.add_slide("Thank you", "Questions and discussion")
    s.elements += [
        rect(0, 0, SLIDE_W, SLIDE_H, "#0F172A", "#0F172A"),
        textbox(emu(0.75), emu(0.72), emu(7.8), emu(1.0), "Multi-Agent Independent DQN\nfor Cloud Autoscaling", 31, True, font_color="#FFFFFF"),
        textbox(emu(0.78), emu(2.55), emu(6.25), emu(0.68), "A reinforcement-learning resource allocation system with workload prediction, live Docker traffic, and baseline comparison.", 15, False, font_color="#CBD5E1"),
        textbox(emu(0.8), emu(5.75), emu(4.8), emu(0.32), "Prepared for final dissertation project submission", 10.5, True, font_color="#5EEAD4"),
    ]
    ix, iy, iw, ih = fit_image(fig(22), emu(7.15), emu(2.05), emu(5.45), emu(3.5))
    s.elements.append(picture(s, b, fig(22), ix, iy, iw, ih, "final evidence"))

    return b


def slide_xml(slide: Slide, idx: int) -> str:
    global _id
    _id = 100 + idx * 1000
    bg = '<p:bg><p:bgPr><a:solidFill><a:srgbClr val="F8FAFC"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
    footer = textbox(emu(0.48), emu(7.08), emu(9.5), emu(0.22), "Multi-Agent Reinforcement Learning for Cloud Autoscaling", 7.5, False, font_color="#64748B")
    page = textbox(emu(12.05), emu(7.08), emu(0.55), emu(0.22), f"{idx}", 7.5, False, font_color="#64748B", align="r")
    elements = "".join(slide.elements + [footer, page])
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>{bg}<p:spTree>
    <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
    <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{SLIDE_W}" cy="{SLIDE_H}"/><a:chOff x="0" y="0"/><a:chExt cx="{SLIDE_W}" cy="{SLIDE_H}"/></a:xfrm></p:grpSpPr>
    {elements}
  </p:spTree></p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>'''


def slide_rels_xml(slide: Slide) -> str:
    rels = ['<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>']
    for rid, target in slide.rels:
        rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{xml(target)}"/>')
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(rels) + "</Relationships>"


def content_types(slide_count: int, media_files: list[str]) -> str:
    defaults = {
        "rels": "application/vnd.openxmlformats-package.relationships+xml",
        "xml": "application/xml",
        "png": "image/png",
        "jpeg": "image/jpeg",
        "jpg": "image/jpeg",
    }
    default_xml = "".join(f'<Default Extension="{ext}" ContentType="{ct}"/>' for ext, ct in defaults.items())
    overrides = [
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>',
    ]
    overrides += [f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(1, slide_count + 1)]
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + default_xml + "".join(overrides) + "</Types>"


def presentation_xml(slide_count: int) -> str:
    sld_ids = "".join(f'<p:sldId id="{255+i}" r:id="rId{i}"/>' for i in range(1, slide_count + 1))
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId{slide_count+1}"/></p:sldMasterIdLst>
  <p:sldIdLst>{sld_ids}</p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}" type="wide"/>
  <p:notesSz cx="6858000" cy="9144000"/>
  <p:defaultTextStyle/>
</p:presentation>'''


def presentation_rels(slide_count: int) -> str:
    rels = [f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>' for i in range(1, slide_count + 1)]
    rels += [
        f'<Relationship Id="rId{slide_count+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
        f'<Relationship Id="rId{slide_count+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>',
    ]
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(rels) + "</Relationships>"


def static_parts() -> dict[str, str]:
    return {
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>',
        "docProps/core.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Intelligent Cloud Autoscaling Submission Deck</dc:title><dc:creator>Codex</dc:creator><cp:lastModifiedBy>Codex</cp:lastModifiedBy></cp:coreProperties>',
        "docProps/app.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Microsoft PowerPoint</Application><PresentationFormat>On-screen Show (16:9)</PresentationFormat></Properties>',
        "ppt/theme/theme1.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="AutoscalingTheme"><a:themeElements><a:clrScheme name="Office"><a:dk1><a:srgbClr val="0F172A"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="334155"/></a:dk2><a:lt2><a:srgbClr val="F8FAFC"/></a:lt2><a:accent1><a:srgbClr val="0F766E"/></a:accent1><a:accent2><a:srgbClr val="1D4ED8"/></a:accent2><a:accent3><a:srgbClr val="B45309"/></a:accent3><a:accent4><a:srgbClr val="7C3AED"/></a:accent4><a:accent5><a:srgbClr val="64748B"/></a:accent5><a:accent6><a:srgbClr val="DC2626"/></a:accent6><a:hlink><a:srgbClr val="1D4ED8"/></a:hlink><a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink></a:clrScheme><a:fontScheme name="Aptos"><a:majorFont><a:latin typeface="Aptos Display"/></a:majorFont><a:minorFont><a:latin typeface="Aptos"/></a:minorFont></a:fontScheme><a:fmtScheme name="Default"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>',
        "ppt/slideMasters/slideMaster1.xml": f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{SLIDE_W}" cy="{SLIDE_H}"/><a:chOff x="0" y="0"/><a:chExt cx="{SLIDE_W}" cy="{SLIDE_H}"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>''',
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/></Relationships>',
        "ppt/slideLayouts/slideLayout1.xml": f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1"><p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{SLIDE_W}" cy="{SLIDE_H}"/><a:chOff x="0" y="0"/><a:chExt cx="{SLIDE_W}" cy="{SLIDE_H}"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>''',
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/></Relationships>',
    }


def write_pptx(builder: DeckBuilder) -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    media_files = list(builder.media_map.values())
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types(len(builder.slides), media_files))
        for name, content in static_parts().items():
            z.writestr(name, content)
        z.writestr("ppt/presentation.xml", presentation_xml(len(builder.slides)))
        z.writestr("ppt/_rels/presentation.xml.rels", presentation_rels(len(builder.slides)))
        for i, slide in enumerate(builder.slides, 1):
            z.writestr(f"ppt/slides/slide{i}.xml", slide_xml(slide, i))
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", slide_rels_xml(slide))
        for src, dest in builder.media_map.items():
            z.write(src, f"ppt/media/{dest}")
    shutil.copyfile(OUT, PROJECT_OUT)
    return PROJECT_OUT


if __name__ == "__main__":
    deck = build_deck()
    print(write_pptx(deck))
