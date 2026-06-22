from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class MetricDef:
    id: str
    label: str
    section: str
    unit: str
    required: bool = False
    has_budget: bool = False
    has_annual_target: bool = False
    input_type: str = "number"


@dataclass
class NarrativeField:
    id: str
    label: str
    section: str
    max_chars: int | None = None


@dataclass
class Config:
    fiscal_period: dict[str, str]
    annual_targets: dict[str, dict[str, Any]]
    metrics: list[MetricDef]
    narrative_fields: list[NarrativeField]
    notes: dict[str, Any] = field(default_factory=dict)


def _package_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_config() -> Config:
    root = _package_root()
    with open(root / "config" / "targets.yaml", encoding="utf-8") as f:
        targets = yaml.safe_load(f)
    with open(root / "config" / "metrics.yaml", encoding="utf-8") as f:
        metrics_raw = yaml.safe_load(f)

    metrics = [MetricDef(**m) for m in metrics_raw["metrics"]]
    narrative = [NarrativeField(**n) for n in metrics_raw["narrative_fields"]]

    return Config(
        fiscal_period=targets["fiscal_period"],
        annual_targets=targets["annual_targets"],
        metrics=metrics,
        narrative_fields=narrative,
        notes=targets.get("notes", {}),
    )


def metric_by_id(config: Config) -> dict[str, MetricDef]:
    return {m.id: m for m in config.metrics}


def required_metric_ids(config: Config) -> set[str]:
    return {m.id for m in config.metrics if m.required}
