"""Immutable capacitor-family semantic records."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from src.families.models import (
    printed_text_marking_t,
    spec_value_t,
    unmarked_marking_t,
)

capacitor_marking_t = printed_text_marking_t | unmarked_marking_t


@dataclass(frozen=True, slots=True)
class capacitor_spec_t:
    """Decoded capacitor values plus the optional physical marking.

    ``marking`` is ``None`` when the physical marking is unspecified.
    """

    values: Mapping[str, spec_value_t] = MappingProxyType({})
    marking: capacitor_marking_t | None = None
