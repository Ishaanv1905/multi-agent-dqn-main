from __future__ import annotations

from pathlib import Path
from statistics import mean


SERIES = {
    "reward_curve": ("reward", "Reward"),
    "latency_curve": ("latency_ms", "Latency ms"),
    "queue_curve": ("queue_size", "Queue size"),
    "cpu_usage": ("cpu_util", "CPU utilization"),
    "memory_usage": ("memory_util", "Memory utilization"),
    "replica_count": ("replica_count", "Replica count"),
    "traffic_load": ("request_rate", "Request rate"),
}


def write_run_artifacts(run_dir: Path, rows: list[dict[str, float]]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    for filename, (key, title) in SERIES.items():
        write_svg_chart(run_dir / f"{filename}.svg", rows, key, title)
    write_dashboard(run_dir / "dashboard.html", rows)
    write_summary(run_dir / "summary.txt", rows)


def write_comparison_artifacts(run_dir: Path, summary: dict[str, float]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    write_comparison_svg(run_dir / "rl_vs_threshold.svg", summary)
    write_comparison_dashboard(run_dir / "comparison_dashboard.html", summary)


def write_svg_chart(path: Path, rows: list[dict[str, float]], key: str, title: str) -> None:
    values = [float(row[key]) for row in rows]
    width, height = 920, 360
    pad = 42
    lo, hi = min(values), max(values)
    if hi == lo:
        hi = lo + 1.0
    points = []
    for i, value in enumerate(values):
        x = pad + (width - 2 * pad) * (i / max(1, len(values) - 1))
        y = height - pad - (height - 2 * pad) * ((value - lo) / (hi - lo))
        points.append(f"{x:.1f},{y:.1f}")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" fill="#f8fafc"/>
<text x="{pad}" y="28" font-family="Arial" font-size="20" fill="#111827">{title}</text>
<line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#94a3b8"/>
<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{height-pad}" stroke="#94a3b8"/>
<polyline fill="none" stroke="#0f766e" stroke-width="3" points="{' '.join(points)}"/>
<text x="{pad}" y="{height-10}" font-family="Arial" font-size="12" fill="#475569">min {lo:.2f}</text>
<text x="{width-pad-120}" y="{height-10}" font-family="Arial" font-size="12" fill="#475569">max {hi:.2f}</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")


def write_dashboard(path: Path, rows: list[dict[str, float]]) -> None:
    latest = rows[-1]
    avg_reward = mean(float(row["reward"]) for row in rows)
    cards = [
        ("Avg reward", f"{avg_reward:.2f}"),
        ("Latency", f"{latest['latency_ms']:.1f} ms"),
        ("Queue", f"{latest['queue_size']:.1f}"),
        ("Replicas", f"{latest['replica_count']:.0f}"),
        ("Traffic", f"{latest['request_rate']:.1f} rps"),
    ]
    card_html = "\n".join(f"<section><b>{label}</b><strong>{value}</strong></section>" for label, value in cards)
    image_html = "\n".join(
        f'<img src="{name}.svg" alt="{name}">' for name in SERIES
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Independent DQN Autoscaling Dashboard</title>
  <style>
    body {{ margin:0; font-family: Arial, sans-serif; background:#eef2f6; color:#111827; }}
    header {{ padding:24px 32px; background:#0f172a; color:white; }}
    h1 {{ margin:0; font-size:26px; font-weight:700; }}
    main {{ max-width:1180px; margin:0 auto; padding:24px; }}
    .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-bottom:22px; }}
    section {{ background:white; border:1px solid #d8dee8; border-radius:8px; padding:14px; }}
    b {{ display:block; color:#475569; font-size:13px; margin-bottom:8px; }}
    strong {{ font-size:24px; }}
    .charts {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(360px,1fr)); gap:16px; }}
    img {{ width:100%; background:white; border:1px solid #d8dee8; border-radius:8px; }}
  </style>
</head>
<body>
  <header><h1>Multi-Agent Independent DQN for Cloud Autoscaling</h1></header>
  <main>
    <div class="cards">{card_html}</div>
    <div class="charts">{image_html}</div>
  </main>
</body>
</html>"""
    path.write_text(html, encoding="utf-8")


def write_summary(path: Path, rows: list[dict[str, float]]) -> None:
    text = [
        "Multi-Agent Independent DQN Autoscaling Run",
        f"steps: {len(rows)}",
        f"average_reward: {mean(float(row['reward']) for row in rows):.3f}",
        f"average_latency_ms: {mean(float(row['latency_ms']) for row in rows):.3f}",
        f"average_queue_size: {mean(float(row['queue_size']) for row in rows):.3f}",
        f"average_replicas: {mean(float(row['replica_count']) for row in rows):.3f}",
    ]
    path.write_text("\n".join(text) + "\n", encoding="utf-8")


def write_comparison_svg(path: Path, summary: dict[str, float]) -> None:
    groups = [
        ("Avg reward", summary["rl_avg_reward"], summary["threshold_avg_reward"], True),
        ("Latency ms", summary["rl_avg_latency_ms"], summary["threshold_avg_latency_ms"], False),
        ("SLA violation", summary["rl_sla_violation_rate"], summary["threshold_sla_violation_rate"], False),
        ("Avg replicas", summary["rl_avg_replicas"], summary["threshold_avg_replicas"], False),
    ]
    width, height = 920, 420
    max_value = max(max(abs(rl), abs(base)) for _, rl, base, _ in groups) or 1.0
    bars = []
    for i, (label, rl, base, _) in enumerate(groups):
        x = 90 + i * 205
        rl_height = abs(rl) / max_value * 250
        base_height = abs(base) / max_value * 250
        bars.append(f'<text x="{x}" y="382" font-family="Arial" font-size="13" fill="#334155">{label}</text>')
        bars.append(f'<rect x="{x}" y="{330-rl_height:.1f}" width="52" height="{rl_height:.1f}" fill="#0f766e"/>')
        bars.append(f'<rect x="{x+62}" y="{330-base_height:.1f}" width="52" height="{base_height:.1f}" fill="#b45309"/>')
        bars.append(f'<text x="{x}" y="{315-rl_height:.1f}" font-family="Arial" font-size="12" fill="#0f766e">{rl:.2f}</text>')
        bars.append(f'<text x="{x+62}" y="{315-base_height:.1f}" font-family="Arial" font-size="12" fill="#b45309">{base:.2f}</text>')
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" fill="#f8fafc"/>
<text x="42" y="34" font-family="Arial" font-size="22" fill="#111827">RL vs Threshold Autoscaling</text>
<text x="42" y="62" font-family="Arial" font-size="13" fill="#0f766e">green: Independent DQN</text>
<text x="190" y="62" font-family="Arial" font-size="13" fill="#b45309">orange: threshold baseline</text>
<line x1="42" y1="330" x2="880" y2="330" stroke="#94a3b8"/>
{''.join(bars)}
</svg>"""
    path.write_text(svg, encoding="utf-8")


def write_comparison_dashboard(path: Path, summary: dict[str, float]) -> None:
    rows = "\n".join(
        f"<tr><td>{metric}</td><td>{value:.4f}</td></tr>"
        for metric, value in summary.items()
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>RL vs Threshold Comparison</title>
  <style>
    body {{ margin:0; font-family: Arial, sans-serif; background:#eef2f6; color:#111827; }}
    header {{ padding:24px 32px; background:#0f172a; color:white; }}
    main {{ max-width:1080px; margin:0 auto; padding:24px; }}
    img, table {{ width:100%; background:white; border:1px solid #d8dee8; border-radius:8px; }}
    table {{ border-collapse:collapse; margin-top:16px; overflow:hidden; }}
    td {{ padding:12px 14px; border-bottom:1px solid #e5e7eb; }}
    td:first-child {{ color:#475569; }}
  </style>
</head>
<body>
  <header><h1>Independent DQN vs Threshold Baseline</h1></header>
  <main>
    <img src="rl_vs_threshold.svg" alt="RL vs threshold comparison">
    <table>{rows}</table>
  </main>
</body>
</html>"""
    path.write_text(html, encoding="utf-8")
