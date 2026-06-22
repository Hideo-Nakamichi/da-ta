from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .charts import build_charts, format_helpers


def _package_root() -> Path:
    return Path(__file__).resolve().parents[2]


def render_html(context: dict[str, Any]) -> str:
    charts = build_charts(context)
    env = Environment(
        loader=FileSystemLoader(_package_root() / "templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("monthly-report.html.j2")
    return template.render(
        ctx=context,
        charts=charts,
        **format_helpers(),
    )


def write_report(context: dict[str, Any], output_path: Path) -> Path:
    html = render_html(context)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path
