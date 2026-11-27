"""Typed boundary between component families and generic label planning."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import label_content_t


@dataclass(frozen=True, slots=True)
class family_layout_t:
    text_width_fraction: float

    def __post_init__(self) -> None:
        if not 0.0 < self.text_width_fraction < 1.0:
            raise ValueError("family text width fraction must be between zero and one")


class family_handler_t(Protocol):
    family_id: str
    layout: family_layout_t

    def present(self, label: family_label_t) -> label_content_t: ...

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
    ) -> tuple[illustration_plan_t, ...]: ...


class family_label_t(Protocol):
    @property
    def kind(self) -> str: ...

    @property
    def subtype(self) -> str: ...
