"""Google スプレッドシートへの書き込み（所見・履歴）。"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Any

from .archive import (
    HISTORY_HEADER,
    NARRATIVE_HISTORY_HEADER,
    upsert_metric_history,
    upsert_narrative_history,
)
from .sheets import SheetData


def _google_client(*, readonly: bool = False):
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError as e:
        raise RuntimeError(
            "Google Sheets 連携には pip install -e '.[google]' が必要です"
        ) from e

    creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if not creds_path:
        raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS が未設定です")

    scopes = (
        [
            "https://www.googleapis.com/auth/spreadsheets.readonly",
            "https://www.googleapis.com/auth/drive.readonly",
        ]
        if readonly
        else ["https://www.googleapis.com/auth/spreadsheets"]
    )
    creds = Credentials.from_service_account_file(creds_path, scopes=scopes)
    return gspread.authorize(creds)


def _sheet_id() -> str:
    sheet_id = os.environ.get("GOOGLE_SHEET_ID", "").strip()
    if not sheet_id:
        raise RuntimeError("GOOGLE_SHEET_ID が未設定です")
    return sheet_id


def write_narrative_to_google(fields: dict[str, str]) -> int:
    """所見タブの本文列（C列）をフィールドIDで更新。戻り値: 更新セル数。"""
    if not fields:
        return 0
    gc = _google_client(readonly=False)
    ws = gc.open_by_key(_sheet_id()).worksheet("所見")
    rows = ws.get_all_values()
    updates: list[dict[str, Any]] = []
    for i, row in enumerate(rows):
        if not row or not row[0].strip():
            continue
        fid = row[0].strip()
        if fid not in fields:
            continue
        updates.append({"range": f"C{i + 1}", "values": [[fields[fid]]]})
    if updates:
        ws.batch_update(updates, value_input_option="USER_ENTERED")
    return len(updates)


def _upsert_worksheet_rows(
    ws,
    header: list[str],
    keyed: dict[tuple[str, ...], list[str]],
    sort_key,
) -> None:
    new_rows = [header] + sorted(keyed.values(), key=sort_key)
    ws.clear()
    if new_rows:
        ws.update(range_name="A1", values=new_rows)


def write_archive_to_google(
    sheet: SheetData,
    action_month: str,
    review_month: str,
    metric_ids: list[str],
    narrative_fields: dict[str, str],
    narrative_labels: dict[str, str],
) -> None:
    """履歴・所見履歴タブを CSV と同じ upsert ロジックで更新。"""
    gc = _google_client(readonly=False)
    sh = gc.open_by_key(_sheet_id())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # --- 履歴 ---
    try:
        ws_h = sh.worksheet("履歴")
        h_rows = ws_h.get_all_values()
        if not h_rows:
            h_rows = [HISTORY_HEADER]
        header = h_rows[0]
        keyed: dict[tuple[str, str], list[str]] = {}
        for row in h_rows[1:]:
            if len(row) >= 2 and row[0].strip():
                keyed[(row[0], row[1])] = row
        for mid in metric_ids:
            m = sheet.metrics.get(mid, {})
            actual = m.get("actual")
            if actual is None:
                continue
            budget = m.get("budget")
            rate = ""
            if budget and budget != 0 and actual is not None:
                rate = str(round(actual / budget, 4))
            keyed[(review_month, mid)] = [
                review_month,
                mid,
                m.get("label", mid),
                str(int(actual) if actual == int(actual) else actual),
                str(int(budget)) if budget is not None else "",
                rate,
                now,
                "generate",
            ]
        _upsert_worksheet_rows(
            ws_h, header, keyed, sort_key=lambda r: (r[0], r[1])
        )
    except Exception as e:
        raise RuntimeError(f"履歴タブの更新に失敗: {e}") from e

    # --- 所見履歴 ---
    try:
        ws_nh = sh.worksheet("所見履歴")
        nh_rows = ws_nh.get_all_values()
        if not nh_rows:
            nh_rows = [NARRATIVE_HISTORY_HEADER]
        header = nh_rows[0]
        keyed_n: dict[tuple[str, str], list[str]] = {}
        for row in nh_rows[1:]:
            if len(row) >= 3 and row[0].strip():
                keyed_n[(row[0], row[2])] = row
        for fid, body in narrative_fields.items():
            if not body.strip():
                continue
            keyed_n[(action_month, fid)] = [
                action_month,
                review_month,
                fid,
                narrative_labels.get(fid, fid),
                body,
                now,
            ]
        _upsert_worksheet_rows(
            ws_nh, header, keyed_n, sort_key=lambda r: (r[0], r[2])
        )
    except Exception as e:
        raise RuntimeError(f"所見履歴タブの更新に失敗: {e}") from e


def archive_sheet_data(
    data_dir,
    sheet: SheetData,
    action_month: str,
    review_month: str,
    metric_ids: list[str],
    narrative_fields: dict[str, str],
    narrative_labels: dict[str, str],
    *,
    google: bool = False,
) -> None:
    """ローカル CSV と（任意で）Google シートに履歴を保存。"""
    from pathlib import Path

    dir_path = Path(data_dir)
    dir_path.mkdir(parents=True, exist_ok=True)

    upsert_metric_history(
        dir_path / "履歴.csv",
        review_month,
        sheet.metrics,
        metric_ids,
    )
    upsert_narrative_history(
        dir_path / "所見履歴.csv",
        action_month,
        review_month,
        narrative_fields,
        narrative_labels,
    )
    if google:
        write_archive_to_google(
            sheet,
            action_month,
            review_month,
            metric_ids,
            narrative_fields,
            narrative_labels,
        )


def save_narrative_fields(
    fields: dict[str, str],
    data_dir,
    *,
    google: bool = True,
    labels: dict[str, str] | None = None,
) -> None:
    """所見フィールドを CSV と Google 所見タブへ保存。"""
    from pathlib import Path

    from .archive import _write_csv
    from .draft import write_narrative_csv

    dir_path = Path(data_dir)
    dir_path.mkdir(parents=True, exist_ok=True)
    narrative_path = dir_path / "所見.csv"
    if narrative_path.is_file():
        write_narrative_csv(narrative_path, fields, only_empty=False)
    else:
        lbl = labels or {}
        rows = [["フィールドID", "見出し", "本文"]]
        for fid, body in sorted(fields.items()):
            rows.append([fid, lbl.get(fid, fid), body])
        _write_csv(narrative_path, rows)
    if google:
        write_narrative_to_google(fields)
