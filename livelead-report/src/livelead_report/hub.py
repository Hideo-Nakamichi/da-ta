"""デスクトップ作業ハブ（LiveLead-Report）の設定と公開 URL 記録。"""

from __future__ import annotations

import configparser
import csv
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from .months import review_month

PUBLISHED_URLS_HEADER = ["報告月", "振り返り月", "URL", "デプロイ日時"]


def load_hub_config(hub_dir: Path) -> configparser.ConfigParser:
    path = _hub_config_path(hub_dir)
    if not path.is_file():
        raise FileNotFoundError(f"hub-config.ini が見つかりません: {path}")
    cp = configparser.ConfigParser()
    cp.read(path, encoding="utf-8-sig")
    return cp


def _hub_config_path(hub_dir: Path) -> Path:
    hub = Path(hub_dir)
    if hub.is_file():
        return hub.resolve()
    return (hub / "hub-config.ini").resolve()


def hub_paths(hub_dir: Path) -> dict[str, Path]:
    hub = _hub_config_path(hub_dir).parent.resolve()
    return {
        "hub": hub,
        "csv": hub / "csv",
        "reports": hub / "reports",
        "config": hub / "hub-config.ini",
        "published_urls": hub / "published-urls.csv",
        "publish_site_url": hub / "publish-site.url",
    }


def apply_hub_env(cp: configparser.ConfigParser) -> None:
    """hub-config.ini の Google 設定を環境変数に反映。"""
    if cp.has_section("google"):
        if cp.has_option("google", "sheet_id"):
            os.environ.setdefault("GOOGLE_SHEET_ID", cp.get("google", "sheet_id").strip())
        if cp.has_option("google", "credentials"):
            cred = cp.get("google", "credentials").strip()
            if cred:
                os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", cred)


def workflow_options(cp: configparser.ConfigParser) -> dict[str, str | bool]:
    source = "csv"
    auto_narrative = True
    if cp.has_section("workflow"):
        if cp.has_option("workflow", "source"):
            source = cp.get("workflow", "source").strip().lower() or "csv"
        if cp.has_option("workflow", "auto_narrative"):
            auto_narrative = cp.getboolean("workflow", "auto_narrative")
    if source == "google":
        cred = ""
        if cp.has_section("google") and cp.has_option("google", "credentials"):
            cred = cp.get("google", "credentials").strip()
        if not cred and not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
            source = "csv"
    return {"source": source, "auto_narrative": auto_narrative}


def default_month(cp: configparser.ConfigParser) -> str | None:
    if cp.has_section("defaults") and cp.has_option("defaults", "month"):
        m = cp.get("defaults", "month").strip()
        if re.match(r"^\d{4}-\d{2}$", m):
            return m
    return None


def _write_url_shortcut(path: Path, url: str) -> None:
    path.write_text(f"[InternetShortcut]\r\nURL={url}\r\n", encoding="ascii")


def _read_published_rows(path: Path) -> list[list[str]]:
    if not path.is_file():
        return [PUBLISHED_URLS_HEADER]
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return [PUBLISHED_URLS_HEADER]
    return rows


def _write_published_rows(path: Path, rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def _update_ini_surge_url(config_path: Path, url: str) -> None:
    if not config_path.is_file():
        return
    text = config_path.read_text(encoding="utf-8")
    if re.search(r"(?m)^surge=", text):
        text = re.sub(r"(?m)^surge=.*$", f"surge={url}", text)
    elif "[urls]" in text:
        text = text.replace("[urls]", f"[urls]\r\nsurge={url}", 1)
    else:
        text += f"\r\n[urls]\r\nsurge={url}\r\n"
    config_path.write_text(text, encoding="utf-8")


def record_publish_url(hub_dir: Path, month: str, url: str) -> None:
    """surge デプロイ後に URL を hub 内へ記録。"""
    paths = hub_paths(hub_dir)
    review = review_month(month)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    rows = _read_published_rows(paths["published_urls"])
    header = rows[0]
    keyed: dict[str, list[str]] = {}
    for row in rows[1:]:
        if row and row[0].strip():
            keyed[row[0].strip()] = row

    keyed[month] = [month, review, url, now]
    new_rows = [header] + sorted(keyed.values(), key=lambda r: r[0])
    _write_published_rows(paths["published_urls"], new_rows)

    _write_url_shortcut(paths["publish_site_url"], url)

    month_dir = paths["reports"] / month
    month_dir.mkdir(parents=True, exist_ok=True)
    _write_url_shortcut(month_dir / "publish.url", url)

    _update_ini_surge_url(paths["config"], url)
