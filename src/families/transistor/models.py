"""Immutable transistor-family semantic records."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from src.families.models import spec_value_t


@dataclass(frozen=True, slots=True)
class transistor_spec_t:
    values: Mapping[str, spec_value_t] = field(
        default_factory=lambda: MappingProxyType({})
    )
