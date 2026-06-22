from __future__ import annotations


def shift_month(ym: str, delta: int) -> str:
    y, m = (int(p) for p in ym.split("-"))
    m += delta
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    return f"{y:04d}-{m:02d}"


def review_month(action_month: str) -> str:
    """報告書ラベル月（アクション月）の前月 = 振り返り月。"""
    return shift_month(action_month, -1)


def month_label(ym: str) -> str:
    return f"{int(ym.split('-')[1])}月"


def report_title(review_ym: str, action_ym: str) -> str:
    return (
        f"月次報告書｜{month_label(review_ym)}振り返り・"
        f"{month_label(action_ym)}アクション"
    )


def fiscal_month_list(start_date: str, end_date: str) -> list[str]:
    """会計期の YYYY-MM 一覧（4月〜3月）。"""
    start_ym = start_date[:7]
    end_ym = end_date[:7]
    months: list[str] = []
    cur = start_ym
    while True:
        months.append(cur)
        if cur == end_ym:
            break
        cur = shift_month(cur, 1)
    return months


def is_first_fiscal_report(action_month: str, fiscal_start: str) -> bool:
    return action_month == fiscal_start[:7]
