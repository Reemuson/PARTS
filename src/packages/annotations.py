"""Typed package appearances and fully prepared annotations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.drawing.styles import colour_t, text_style_t
from src.packages.models import terminal_id_t


class surface_finish_t(Enum):
    MATTE = "matte"
    GLOSS = "gloss"
    METALLIC = "metallic"


@dataclass(frozen=True, slots=True)
class axial_appearance_t:
    body_colour: colour_t
    lead_colour: colour_t
    finish: surface_finish_t


@dataclass(frozen=True, slots=True)
class smd_resistor_appearance_t:
    body_colour: colour_t
    termination_colour: colour_t


@dataclass(frozen=True, slots=True)
class smd_ceramic_capacitor_appearance_t:
    body_colour: colour_t
    termination_colour: colour_t


@dataclass(frozen=True, slots=True)
class smd_diode_appearance_t:
    body_colour: colour_t
    termination_colour: colour_t


@dataclass(frozen=True, slots=True)
class round_can_appearance_t:
    body_colour: colour_t
    terminal_colour: colour_t
    index_tab_colour: colour_t


package_appearance_t = (
    axial_appearance_t
    | smd_resistor_appearance_t
    | smd_ceramic_capacitor_appearance_t
    | smd_diode_appearance_t
    | round_can_appearance_t
)


@dataclass(frozen=True, slots=True)
class prepared_text_t:
    text: str
    width: float
    height: float
    style: text_style_t

    def __post_init__(self) -> None:
        if not self.text:
            raise ValueError("prepared text cannot be empty")
        if self.width <= 0.0 or self.height <= 0.0:
            raise ValueError("prepared text dimensions must be positive")


@dataclass(frozen=True, slots=True)
class terminal_caption_t:
    terminal_id: terminal_id_t
    prepared_text: prepared_text_t


@dataclass(frozen=True, slots=True)
class polarity_band_t:
    terminal_id: terminal_id_t
    colour: colour_t


@dataclass(frozen=True, slots=True)
class package_annotation_t:
    terminal_captions: tuple[terminal_caption_t, ...] = ()
    body_marking: prepared_text_t | None = None
    polarity_band: polarity_band_t | None = None

    def __post_init__(self) -> None:
        terminal_ids = tuple(caption.terminal_id for caption in self.terminal_captions)
        if len(set(terminal_ids)) != len(terminal_ids):
            raise ValueError("package annotation contains duplicate terminal captions")
