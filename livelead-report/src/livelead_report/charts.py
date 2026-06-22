from __future__ import annotations

import html
import math
from typing import Any

from .months import month_label
from .tonmanna import chart_colors, load_tonmanna

FONT = "'Noto Sans JP', 'Noto Sans', sans-serif"
FISCAL_CHART_WIDTH = 880
FISCAL_CHART_HEIGHT = 200
CHART_ACTUAL_COLOR = "#2563EB"
CHART_TARGET_COLOR = "#DC2626"


def _esc(text: str) -> str:
    return html.escape(str(text))


def _fmt_num(value: float | None, unit: str = "") -> str:
    if value is None:
        return "未入力"
    if unit == "円":
        return f"{int(value):,}円"
    if unit == "%":
        return f"{value:g}%"
    if unit in ("人", "件", "冊", "回"):
        return f"{int(value):,}{unit}"
    return f"{value:g}{unit}"


def _fmt_pct(rate: float | None) -> str:
    if rate is None:
        return "—"
    return f"{rate * 100:.1f}%"


def _fmt_roas(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.2f}"


def progress_bar_svg(
    label: str,
    actual: float | None,
    target: float | None,
    bar_color: str | None = None,
    width: int = 240,
    height: int = 22,
    sublabel: str = "",
) -> str:
    c = chart_colors()
    fill = bar_color or c["accent"]
    if actual is None or target is None or target == 0:
        pct = 0
        display = "未入力"
    else:
        pct = min(actual / target, 1.0)
        display = f"{int(actual):,} / {int(target):,}（{_fmt_pct(pct)}）"

    bar_w = int((width - 16) * pct)
    total_h = height + 20 + (18 if sublabel else 0)
    value_y = height + 32
    sub_y = height + 48
    sub = (
        f'<text x="0" y="{sub_y}" font-family="{FONT}" font-size="9" fill="{c["muted"]}">{_esc(sublabel)}</text>'
        if sublabel
        else ""
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{total_h}" role="img" aria-label="{_esc(label)}">
  <text x="0" y="12" font-family="{FONT}" font-size="11" font-weight="700" fill="{c['text']}">{_esc(label)}</text>
  <rect x="0" y="18" width="{width - 16}" height="{height}" rx="4" fill="{c['budget']}"/>
  <rect x="0" y="18" width="{bar_w}" height="{height}" rx="4" fill="{fill}"/>
  <text x="0" y="{value_y}" font-family="{FONT}" font-size="10" fill="{c['muted']}">{_esc(display)}</text>
  {sub}
</svg>"""


def _fmt_axis_val(value: float) -> str:
    if abs(value) >= 1000:
        return f"{int(round(value)):,}"
    if float(value).is_integer():
        return str(int(value))
    return f"{value:g}"


def _fmt_member_count(value: float) -> str:
    """会員数グラフ用（常に整数表示）。"""
    n = int(round(value))
    if abs(n) >= 1000:
        return f"{n:,}"
    return str(n)


def _y_scale_members(series: list[dict[str, Any]]) -> tuple[int, int]:
    vals: list[float] = []
    for pt in series:
        if pt.get("actual") is not None:
            vals.append(float(pt["actual"]))
        if pt.get("budget") is not None:
            vals.append(float(pt["budget"]))
    if not vals:
        return 0, 1
    vmin, vmax = min(vals), max(vals)
    if vmax <= vmin:
        vmax = vmin + 1
    pad = max((vmax - vmin) * 0.08, 1)
    lo = int(math.floor(vmin - pad))
    hi = int(math.ceil(vmax + pad))
    if hi <= lo:
        hi = lo + 1
    return lo, hi


def _y_ticks_members(lo: int, hi: int, count: int = 5) -> list[int]:
    if hi <= lo:
        return [lo, hi]
    span = hi - lo
    step = max(1, int(round(span / max(count - 1, 1))))
    ticks: list[int] = []
    v = lo
    while v < hi:
        ticks.append(v)
        v += step
    if not ticks or ticks[-1] != hi:
        ticks.append(hi)
    return ticks


def _y_scale(series: list[dict[str, Any]]) -> tuple[float, float]:
    vals: list[float] = []
    for pt in series:
        if pt.get("actual") is not None:
            vals.append(float(pt["actual"]))
        if pt.get("budget") is not None:
            vals.append(float(pt["budget"]))
    if not vals:
        return 0.0, 1.0
    vmin, vmax = min(vals), max(vals)
    if vmax <= vmin:
        vmax = vmin + max(abs(vmin) * 0.1, 1)
    pad = (vmax - vmin) * 0.1
    return vmin - pad, vmax + pad


def _y_ticks(vmin: float, vmax: float, count: int = 5) -> list[float]:
    step = (vmax - vmin) / max(count - 1, 1)
    return [vmin + step * i for i in range(count)]


def _draw_series_line(
    parts: list[str],
    points: list[tuple[float, float]],
    color: str,
    *,
    dot_r: float = 4.5,
    stroke_w: float = 2.5,
    white: str,
) -> None:
    if len(points) >= 2:
        poly = " ".join(f"{ax:.1f},{ay:.1f}" for ax, ay in points)
        parts.append(
            f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="{stroke_w}"/>'
        )
    for ax, ay in points:
        parts.append(
            f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{dot_r}" fill="{color}" stroke="{white}" stroke-width="1.5"/>'
        )


def fiscal_year_svg(
    title: str,
    series: list[dict[str, Any]],
    review_month: str,
    annual_target: float | None,
    line_color: str | None = None,
    *,
    unit: str = "人",
    metric_name: str = "会員数",
    width: int = FISCAL_CHART_WIDTH,
    height: int = FISCAL_CHART_HEIGHT,
) -> str:
    del line_color  # 通期グラフは青=実績・赤=目標で固定
    c = chart_colors()
    if not series:
        return f'<p class="chart-note">{_esc(title)}: データなし</p>'

    has_values = any(
        pt.get("actual") is not None or pt.get("budget") is not None for pt in series
    )
    if not has_values:
        return f'<p class="chart-note">{_esc(title)}: 数値なし</p>'

    label_h = 22
    legend_h = 28
    header_h = 28
    pad_l, pad_r, pad_t, pad_b = 52, 16, header_h + 4, 8
    plot_h = height
    inner_w = width - pad_l - pad_r
    inner_h = plot_h - pad_t - pad_b

    vmin, vmax = _y_scale_members(series)
    span = vmax - vmin or 1
    n = len(series)

    def y_pos(v: float) -> float:
        return pad_t + inner_h * (1 - (v - vmin) / span)

    def x_pos(i: int) -> float:
        return pad_l + inner_w * i / max(n - 1, 1)

    svg_h = plot_h + label_h + legend_h
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {svg_h}" width="100%" height="{svg_h}" role="img" aria-label="{_esc(title)}" class="fiscal-chart-svg" preserveAspectRatio="xMidYMid meet">',
        f'<text x="{pad_l}" y="18" font-family="{FONT}" font-size="13" font-weight="700" fill="{c["text"]}">{_esc(title)}</text>',
    ]
    if annual_target is not None:
        target_hdr = f"年間{metric_name}目標 {_fmt_member_count(float(annual_target))}{unit}"
        parts.append(
            f'<text x="{width - pad_r}" y="18" text-anchor="end" font-family="{FONT}" font-size="11" font-weight="700" fill="{c["muted"]}">{_esc(target_hdr)}</text>'
        )

    plot_bottom = pad_t + inner_h
    for tick in _y_ticks_members(vmin, vmax):
        ty = y_pos(tick)
        parts.append(
            f'<line x1="{pad_l}" y1="{ty:.1f}" x2="{width - pad_r}" y2="{ty:.1f}" stroke="{c["budget"]}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{pad_l - 6}" y="{ty + 3.5:.1f}" text-anchor="end" font-family="{FONT}" font-size="10" fill="{c["muted"]}">{_esc(_fmt_member_count(float(tick)))}</text>'
        )

    parts.append(
        f'<text x="{pad_l - 6}" y="{pad_t - 2}" text-anchor="end" font-family="{FONT}" font-size="9" fill="{c["muted"]}">({unit})</text>'
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{plot_bottom:.1f}" stroke="{c["muted"]}" stroke-width="1"/>'
        f'<line x1="{pad_l}" y1="{plot_bottom:.1f}" x2="{width - pad_r}" y2="{plot_bottom:.1f}" stroke="{c["muted"]}" stroke-width="1"/>'
    )

    target_pts: list[tuple[float, float]] = []
    for i, pt in enumerate(series):
        b = pt.get("budget")
        if b is not None:
            target_pts.append((x_pos(i), y_pos(float(b))))
    _draw_series_line(
        parts, target_pts, CHART_TARGET_COLOR, dot_r=4, stroke_w=2.5, white=c["white"]
    )

    actual_pts: list[tuple[float, float]] = []
    for i, pt in enumerate(series):
        ym = pt["month"]
        a = pt.get("actual")
        if a is None or ym > review_month:
            continue
        ax, ay = x_pos(i), y_pos(float(a))
        actual_pts.append((ax, ay))
        if ym == review_month:
            val_lbl = f"{_fmt_member_count(float(a))}{unit}"
            parts.append(
                f'<text x="{ax:.1f}" y="{ay - 10:.1f}" text-anchor="middle" font-family="{FONT}" font-size="10" font-weight="700" fill="{CHART_ACTUAL_COLOR}">{_esc(val_lbl)}</text>'
            )
    _draw_series_line(
        parts,
        actual_pts,
        CHART_ACTUAL_COLOR,
        dot_r=5 if actual_pts else 4.5,
        stroke_w=3,
        white=c["white"],
    )

    for i, pt in enumerate(series):
        is_review = pt["month"] == review_month
        weight = ' font-weight="700"' if is_review else ""
        fill = CHART_ACTUAL_COLOR if is_review else c["text"]
        parts.append(
            f'<text x="{x_pos(i):.1f}" y="{plot_h + 16}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{fill}"{weight}>{_esc(month_label(pt["month"]))}</text>'
        )

    ly = svg_h - 8
    legend_x = pad_l
    parts.append(
        f'<line x1="{legend_x}" y1="{ly - 16}" x2="{legend_x + 20}" y2="{ly - 16}" stroke="{CHART_TARGET_COLOR}" stroke-width="2.5"/>'
        f'<circle cx="{legend_x + 10:.1f}" cy="{ly - 16}" r="3.5" fill="{CHART_TARGET_COLOR}"/>'
        f'<text x="{legend_x + 26}" y="{ly - 12}" font-family="{FONT}" font-size="10" fill="{c["text"]}">{_esc(f"目標（{metric_name}）")}</text>'
        f'<line x1="{legend_x + 108}" y1="{ly - 16}" x2="{legend_x + 128}" y2="{ly - 16}" stroke="{CHART_ACTUAL_COLOR}" stroke-width="3"/>'
        f'<circle cx="{legend_x + 118:.1f}" cy="{ly - 16}" r="3.5" fill="{CHART_ACTUAL_COLOR}"/>'
        f'<text x="{legend_x + 134}" y="{ly - 12}" font-family="{FONT}" font-size="10" fill="{c["text"]}">{_esc(f"実績（{metric_name}）")}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def budget_actual_bars_svg(
    title: str,
    items: list[dict[str, Any]],
    actual_color: str | None = None,
    width: int = 280,
    bar_height: int = 14,
    gap: int = 28,
) -> str:
    if not items:
        return ""

    c = chart_colors()
    actual_fill = actual_color or c["accent"]
    max_val = max(
        (max(i.get("budget") or 0, i.get("actual") or 0) for i in items),
        default=1,
    )
    if max_val == 0:
        max_val = 1

    legend_h = 16
    h = 22 + len(items) * gap + legend_h
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" role="img" aria-label="{_esc(title)}" style="display:block;max-width:100%;">',
        f'<text x="0" y="12" font-family="{FONT}" font-size="11" font-weight="700" fill="{c["text"]}">{_esc(title)}</text>',
    ]

    chart_left = 72
    chart_width = width - chart_left - 8

    for idx, item in enumerate(items):
        y = 22 + idx * gap
        label = item.get("label", "")[:6]
        budget = item.get("budget") or 0
        actual = item.get("actual") or 0
        bw = int(chart_width * budget / max_val)
        aw = int(chart_width * actual / max_val)

        parts.append(
            f'<text x="0" y="{y + 11}" font-family="{FONT}" font-size="10" fill="{c["text"]}">{_esc(label)}</text>'
        )
        parts.append(
            f'<rect x="{chart_left}" y="{y}" width="{bw}" height="{bar_height}" rx="3" fill="{c["budget"]}"/>'
        )
        parts.append(
            f'<rect x="{chart_left}" y="{y + bar_height + 2}" width="{aw}" height="{bar_height}" rx="3" fill="{actual_fill}"/>'
        )

    parts.append(
        f'<rect x="{chart_left}" y="{h - 10}" width="10" height="6" fill="{c["budget"]}"/>'
        f'<text x="{chart_left + 14}" y="{h - 4}" font-size="9" fill="{c["muted"]}">予算</text>'
        f'<rect x="{chart_left + 48}" y="{h - 10}" width="10" height="6" fill="{actual_fill}"/>'
        f'<text x="{chart_left + 62}" y="{h - 4}" font-size="9" fill="{c["muted"]}">実績</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def funnel_svg(
    sessions: float | None,
    cv: float | None,
    deals: float | None,
) -> str:
    c = chart_colors()
    steps = [
        ("セッション", sessions, c["muted"]),
        ("CV", cv, c["rental"]),
        ("成約", deals, c["accent"]),
    ]
    width = 270
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="96" role="img" aria-label="レンタルファネル">',
        f'<text x="0" y="12" font-family="{FONT}" font-size="11" font-weight="700" fill="{c["text"]}">レンタルファネル</text>',
    ]
    for i, (name, val, color) in enumerate(steps):
        x = 8 + i * 86
        w = 72
        display = _fmt_num(val, "件" if name == "成約" else "回")
        parts.append(
            f'<rect x="{x}" y="22" width="{w}" height="44" rx="4" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{x + w/2}" y="40" text-anchor="middle" font-size="9" fill="{c["white"]}">{_esc(name)}</text>'
        )
        parts.append(
            f'<text x="{x + w/2}" y="56" text-anchor="middle" font-size="10" font-weight="700" fill="{c["white"]}">{_esc(display)}</text>'
        )
        if i < len(steps) - 1:
            parts.append(
                f'<text x="{x + w + 4}" y="48" font-size="12" fill="{c["muted"]}">→</text>'
            )
    parts.append("</svg>")
    return "\n".join(parts)


def build_charts(context: dict[str, Any]) -> dict[str, str]:
    c = chart_colors()
    meta = context["meta"]
    review_label = meta["review_label"]
    toy = context["toy"]
    ehon = context["ehon"]
    rental = context["rental"]

    def gap_label(card: dict[str, Any]) -> str:
        g = card.get("budget_gap")
        if g is None:
            return ""
        sign = "+" if g > 0 else ""
        return f"予算差 {sign}{int(g)}人"

    charts = {
        "fiscal_toy": fiscal_year_svg(
            "おもちゃ 会員数（通期）",
            toy["fiscal_series"],
            meta["review_month"],
            toy["card"]["active"]["annual_target"],
            line_color=c["toy"],
            metric_name="会員数",
        ),
        "fiscal_ehon": fiscal_year_svg(
            "絵本 会員数（通期）",
            ehon["fiscal_series"],
            meta["review_month"],
            ehon["card"]["active"]["annual_target"],
            line_color=c["ehon"],
            metric_name="会員数",
        ),
        "fiscal_rental": fiscal_year_svg(
            "レンタル 利用者数（通期）",
            rental["fiscal_series"],
            meta["review_month"],
            rental["card"]["active"]["annual_target"],
            line_color=c["rental"],
            metric_name="利用者数",
        ),
        "toy_progress": progress_bar_svg(
            f"おもちゃ 期末目標",
            toy["card"]["active"]["actual"],
            toy["card"]["active"]["annual_target"],
            bar_color=c["toy"],
            sublabel=gap_label(toy["card"]),
        ),
        "ehon_progress": progress_bar_svg(
            f"絵本 期末目標",
            ehon["card"]["active"]["actual"],
            ehon["card"]["active"]["annual_target"],
            bar_color=c["ehon"],
            sublabel=gap_label(ehon["card"]),
        ),
        "rental_progress": progress_bar_svg(
            f"レンタル 期末目標",
            rental["card"]["active"]["actual"],
            rental["card"]["active"]["annual_target"],
            bar_color=c["rental"],
            sublabel=gap_label(rental["card"]),
        ),
        "toy_budget_actual": budget_actual_bars_svg(
            f"おもちゃ 予実（{review_label}）",
            [
                {
                    "label": "新規",
                    "budget": toy["card"]["new_signups"]["budget"],
                    "actual": toy["card"]["new_signups"]["actual"],
                },
                {
                    "label": "会員",
                    "budget": toy["card"]["active"]["budget"],
                    "actual": toy["card"]["active"]["actual"],
                },
            ],
            actual_color=c["toy"],
        ),
        "ehon_budget_actual": budget_actual_bars_svg(
            f"絵本 予実（{review_label}）",
            [
                {
                    "label": "新規",
                    "budget": ehon["card"]["new_signups"]["budget"],
                    "actual": ehon["card"]["new_signups"]["actual"],
                },
                {
                    "label": "会員",
                    "budget": ehon["card"]["active"]["budget"],
                    "actual": ehon["card"]["active"]["actual"],
                },
            ],
            actual_color=c["ehon"],
        ),
        "rental_budget_actual": budget_actual_bars_svg(
            f"レンタル 予実（{review_label}）",
            [
                {
                    "label": "新規",
                    "budget": rental["card"]["new_signups"]["budget"],
                    "actual": rental["card"]["new_signups"]["actual"],
                },
                {
                    "label": "利用者",
                    "budget": rental["card"]["active"]["budget"],
                    "actual": rental["card"]["active"]["actual"],
                },
            ],
            actual_color=c["rental"],
        ),
        "rental_funnel": funnel_svg(
            rental["funnel"]["sessions"],
            rental["funnel"]["cv"],
            rental["funnel"]["deals"],
        ),
    }

    return charts


def format_helpers() -> dict[str, Any]:
    return {
        "fmt_num": _fmt_num,
        "fmt_pct": _fmt_pct,
        "fmt_roas": _fmt_roas,
        "tm": load_tonmanna(),
    }
