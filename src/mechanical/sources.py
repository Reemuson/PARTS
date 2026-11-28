"""Dimension meanings and source references shared by mechanical data.

Kept apart from thread and standard tables so both can cite sources without
importing each other.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class dimension_meaning_t(Enum):
    NOMINAL = "nominal"
    BASIC = "basic"
    MINIMUM = "minimum"
    MAXIMUM = "maximum"
    REFERENCE = "reference"


@dataclass(frozen=True, slots=True)
class dimensional_source_t:
    source_id: str
    citation: str
    limitation: str
