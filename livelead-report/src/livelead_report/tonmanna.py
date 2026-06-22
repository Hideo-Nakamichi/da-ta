from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


def _package_root() -> Path:
    return Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def load_tonmanna() -> dict[str, Any]:
    path = _package_root() / "config" / "report-tonmanna.yaml"
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def chart_colors() -> dict[str, str]:
    tm = load_tonmanna()
    c = tm["colors"]
    b = tm["business"]
    return {
        "text": c["text"],
        "muted": c["text-muted"],
        "accent": c["accent"],
        "budget": c["chart-budget"],
        "white": c["surface"],
        "toy": b["toy"]["color"],
        "ehon": b["ehon"]["color"],
        "rental": b["rental"]["color"],
    }
