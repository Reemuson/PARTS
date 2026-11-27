"""Immutable transistor-family semantic records."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from src.families.models import quantity_t


@dataclass(frozen=True, slots=True)
class transistor_spec_t:
    values: Mapping[str, quantity_t | str] = MappingProxyType({})
