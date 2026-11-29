"""Immutable transistor-family semantic records."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from src.families.models import label_base_t, spec_value_t


@dataclass(frozen=True, slots=True)
class transistor_spec_t:
    values: Mapping[str, spec_value_t] = field(
        default_factory=lambda: MappingProxyType({})
    )


@dataclass(frozen=True)
class transistor_label_t(label_base_t):
    spec: transistor_spec_t = transistor_spec_t()
