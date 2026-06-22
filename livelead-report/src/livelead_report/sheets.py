from __future__ import annotations



import csv

import os

import re

from dataclasses import dataclass, field

from pathlib import Path

from typing import Any



from .archive import load_narrative_history

from .months import review_month





@dataclass

class SheetData:

    target_month: str

    author: str

    completed_at: str

    metrics: dict[str, dict[str, Any]] = field(default_factory=dict)

    narrative: dict[str, str] = field(default_factory=dict)

    history: list[dict[str, Any]] = field(default_factory=list)

    narrative_history: list[dict[str, str]] = field(default_factory=list)

    budget_by_metric: dict[str, float | None] = field(default_factory=dict)

    budget_matrix: dict[str, dict[str, float | None]] = field(default_factory=dict)





def _parse_number(value: str | None) -> float | None:

    if value is None:

        return None

    s = str(value).strip().replace(",", "").replace("¥", "").replace("%", "")

    if not s or s in ("-", "—"):

        return None

    try:

        return float(s)

    except ValueError:

        return None





def _read_csv_rows(path: Path) -> list[list[str]]:

    with open(path, encoding="utf-8-sig", newline="") as f:

        return list(csv.reader(f))





def _load_budget_matrix(budget_path: Path) -> dict[str, dict[str, float | None]]:

    matrix: dict[str, dict[str, float | None]] = {}

    if not budget_path.exists():

        return matrix

    rows = _read_csv_rows(budget_path)

    if len(rows) < 2:

        return matrix

    header = rows[0]

    month_cols: dict[str, int] = {}

    for idx, col in enumerate(header):

        if re.match(r"^\d{4}-\d{2}$", col.strip()):

            month_cols[col.strip()] = idx

    for row in rows[1:]:

        if not row or not row[0].strip():

            continue

        mid = row[0].strip()

        matrix[mid] = {}

        for ym, idx in month_cols.items():

            if idx < len(row):

                matrix[mid][ym] = _parse_number(row[idx])

    return matrix





def load_from_csv_dir(data_dir: Path, month: str) -> SheetData:

    """ローカル CSV エクスポートから読み取る。month = アクション月。"""

    monthly_path = data_dir / "月次入力.csv"

    narrative_path = data_dir / "所見.csv"

    budget_path = data_dir / "マスタ_月次予算.csv"

    history_path = data_dir / "履歴.csv"

    narrative_history_path = data_dir / "所見履歴.csv"



    review_m = review_month(month)

    data = SheetData(target_month=month, author="", completed_at="")



    if monthly_path.exists():

        rows = _read_csv_rows(monthly_path)

        for row in rows[:8]:

            if len(row) >= 3 and row[0] == "対象月":

                data.target_month = row[2].strip() or month

            elif len(row) >= 3 and row[0] == "振り返り月":

                pass  # 参考表示のみ（自動算出が正）

            elif len(row) >= 3 and row[0] == "入力担当者":

                data.author = row[2].strip()

            elif len(row) >= 3 and row[0] == "入力完了日":

                data.completed_at = row[2].strip()



        header_idx = None

        for i, row in enumerate(rows):

            if row and row[0] == "ブロック" and len(row) > 1 and row[1] == "指標ID":

                header_idx = i

                break



        if header_idx is not None:

            for row in rows[header_idx + 1 :]:

                if len(row) < 6 or not row[1].strip():

                    continue

                metric_id = row[1].strip()

                data.metrics[metric_id] = {

                    "block": row[0].strip(),

                    "label": row[2].strip(),

                    "unit": row[3].strip(),

                    "budget": _parse_number(row[4]),

                    "actual": _parse_number(row[5]),

                    "prev": _parse_number(row[6]) if len(row) > 6 else None,

                    "achievement_rate": _parse_number(row[7]) if len(row) > 7 else None,

                    "annual_target": _parse_number(row[8]) if len(row) > 8 else None,

                    "progress_rate": _parse_number(row[9]) if len(row) > 9 else None,

                    "memo": row[10].strip() if len(row) > 10 else "",

                }



    if narrative_path.exists():

        rows = _read_csv_rows(narrative_path)

        for row in rows[1:]:

            if len(row) >= 3 and row[0].strip():

                data.narrative[row[0].strip()] = row[2].strip()



    data.budget_matrix = _load_budget_matrix(budget_path)

    for mid, months in data.budget_matrix.items():

        if review_m in months:

            data.budget_by_metric[mid] = months[review_m]



    if history_path.exists():

        rows = _read_csv_rows(history_path)

        if len(rows) > 1:

            header = rows[0]

            for row in rows[1:]:

                if not row or not row[0].strip():

                    continue

                data.history.append(dict(zip(header, row)))



    data.narrative_history = load_narrative_history(narrative_history_path)



    return data





def load_from_google_sheets(sheet_id: str, month: str) -> SheetData:

    """gspread で Google スプレッドシートから読み取る。"""

    try:

        import gspread

        from google.oauth2.service_account import Credentials

    except ImportError as e:

        raise RuntimeError(

            "Google Sheets 連携には gspread と google-auth が必要です"

        ) from e



    creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")

    if not creds_path:

        raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS が未設定です")



    scopes = [

        "https://www.googleapis.com/auth/spreadsheets.readonly",

        "https://www.googleapis.com/auth/drive.readonly",

    ]

    creds = Credentials.from_service_account_file(creds_path, scopes=scopes)

    gc = gspread.authorize(creds)

    sh = gc.open_by_key(sheet_id)



    review_m = review_month(month)

    data = SheetData(target_month=month, author="", completed_at="")

    ws = sh.worksheet("月次入力")

    rows = ws.get_all_values()



    for row in rows[:8]:

        if len(row) >= 3 and row[0] == "対象月":

            data.target_month = row[2].strip() or month

        elif len(row) >= 3 and row[0] == "入力担当者":

            data.author = row[2].strip()



    header_idx = None

    for i, row in enumerate(rows):

        if row and row[0] == "ブロック" and len(row) > 1 and row[1] == "指標ID":

            header_idx = i

            break



    if header_idx is not None:

        for row in rows[header_idx + 1 :]:

            if len(row) < 6 or not row[1].strip():

                continue

            metric_id = row[1].strip()

            data.metrics[metric_id] = {

                "block": row[0].strip(),

                "label": row[2].strip(),

                "unit": row[3].strip(),

                "budget": _parse_number(row[4]),

                "actual": _parse_number(row[5]),

                "prev": _parse_number(row[6]) if len(row) > 6 else None,

            }



    try:

        ws_n = sh.worksheet("所見")

        for row in ws_n.get_all_values()[1:]:

            if len(row) >= 3 and row[0].strip():

                data.narrative[row[0].strip()] = row[2].strip()

    except gspread.WorksheetNotFound:

        pass



    try:

        ws_b = sh.worksheet("マスタ_月次予算")

        b_rows = ws_b.get_all_values()

        if b_rows:

            header = b_rows[0]

            month_cols = {

                i: h.strip()

                for i, h in enumerate(header)

                if re.match(r"^\d{4}-\d{2}$", h.strip())

            }

            for row in b_rows[1:]:

                if not row or not row[0].strip():

                    continue

                mid = row[0].strip()

                data.budget_matrix[mid] = {}

                for idx, ym in month_cols.items():

                    if idx < len(row):

                        data.budget_matrix[mid][ym] = _parse_number(row[idx])

                if review_m in data.budget_matrix[mid]:

                    data.budget_by_metric[mid] = data.budget_matrix[mid][review_m]

    except gspread.WorksheetNotFound:

        pass



    try:

        ws_h = sh.worksheet("履歴")

        header = ws_h.row_values(1)

        for row in ws_h.get_all_values()[1:]:

            if row and row[0].strip():

                data.history.append(dict(zip(header, row)))

    except gspread.WorksheetNotFound:

        pass



    try:

        ws_nh = sh.worksheet("所見履歴")

        header = ws_nh.row_values(1)

        for row in ws_nh.get_all_values()[1:]:

            if row and row[0].strip():

                data.narrative_history.append(

                    {header[i]: row[i] if i < len(row) else "" for i in range(len(header))}

                )

    except gspread.WorksheetNotFound:

        pass



    return data





def load_sheet_data(month: str, source: str, path: str | None = None) -> SheetData:

    if not re.match(r"^\d{4}-\d{2}$", month):

        raise ValueError(f"month は YYYY-MM 形式で指定してください: {month}")



    if source == "csv":

        data_dir = Path(path) if path else _default_csv_dir()

        return load_from_csv_dir(data_dir, month)

    if source == "google":

        sheet_id = os.environ.get("GOOGLE_SHEET_ID")

        if not sheet_id:

            raise RuntimeError("GOOGLE_SHEET_ID が未設定です")

        return load_from_google_sheets(sheet_id, month)

    raise ValueError(f"未知の source: {source}")





def _default_csv_dir() -> Path:

    return Path(__file__).resolve().parents[2] / "data" / "current"





def csv_data_dir(path: str | None) -> Path:

    return Path(path) if path else _default_csv_dir()


