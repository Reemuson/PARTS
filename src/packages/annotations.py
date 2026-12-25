"""Typed package appearances and fully prepared annotations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import isfinite

from src.drawing.primitives import gradient_stop_t
from src.drawing.styles import colour_t, text_style_t
from src.packages.models import package_material_t, terminal_id_t
from src.packages.orientation import view_turn_t

MIN_BODY_MARKING_SIZE = 3.0


class surface_finish_t(Enum):
    MATTE = "matte"
    GLOSS = "gloss"
    METALLIC = "metallic"


class smd_finish_t(Enum):
    """How a two-terminal SMD body and its terminations are finished."""

    FLAT = "flat"
    # Moulded body with terminals folded over its ends.
    MOULDED = "moulded"
    # Moulded, with a bevel at the marked (positive) end.
    TANTALUM = "tantalum"
    # Chip resistor: ceramic margin around the overcoat, distinct terminations.
    CHIP_RESISTOR = "chip_resistor"
    # Ceramic chip capacitor: outlined terminations, no overcoat.
    CERAMIC_CHIP = "ceramic_chip"
    # Chip LED: pale substrate with a clear lens block between the terminations.
    LED_CHIP = "led_chip"
    # Moulded LED: reflector cavity with a round or a nearly full-size window.
    LED_ROUND_CAVITY = "led_round_cavity"
    LED_WINDOW = "led_window"


@dataclass(frozen=True, slots=True)
class axial_appearance_t:
    body_colour: colour_t
    lead_colour: colour_t
    finish: surface_finish_t
    material: package_material_t = package_material_t.UNSPECIFIED
    body_palette: tuple[colour_t, colour_t, colour_t] | None = None
    body_outline: colour_t | None = None
    # A rolled sleeve groove near this terminal's end (axial electrolytic).
    groove_terminal: terminal_id_t | None = None


@dataclass(frozen=True, slots=True)
class body_termination_appearance_t:
    body_colour: colour_t
    termination_colour: colour_t
    # Moulded bodies (SMD diodes) carry a thin darker outline; chips do not.
    body_outline: colour_t | None = None
    finish: smd_finish_t = smd_finish_t.FLAT
    lens_colour: colour_t | None = None


@dataclass(frozen=True, slots=True)
class round_can_appearance_t:
    body_colour: colour_t
    terminal_colour: colour_t
    index_tab_colour: colour_t


@dataclass(frozen=True, slots=True)
class round_lens_appearance_t:
    lens_colour: colour_t
    lead_colour: colour_t
    # Water-clear lenses glow in their emission colour; diffused do not.
    emission_colour: colour_t | None = None
    water_clear: bool = False


@dataclass(frozen=True, slots=True)
class body_lead_appearance_t:
    body_colour: colour_t
    lead_colour: colour_t
    # Dipped ceramics carry a darker rim and coating-sleeve ("ink") colour.
    outline_colour: colour_t | None = None


@dataclass(frozen=True, slots=True)
class cylindrical_appearance_t:
    """Explicit material and termination appearance for a cylindrical SMD body."""

    body_colour: colour_t
    termination_colour: colour_t
    material: package_material_t
    body_palette: tuple[colour_t, colour_t, colour_t] | None = None


package_appearance_t = (
    axial_appearance_t
    | body_termination_appearance_t
    | round_can_appearance_t
    | round_lens_appearance_t
    | body_lead_appearance_t
    | cylindrical_appearance_t
)


@dataclass(frozen=True, slots=True)
class prepared_text_t:
    text: str
    width: float
    height: float
    style: text_style_t
    baseline_from_bottom: float = 0.0

    def __post_init__(self) -> None:
        if not self.text:
            raise ValueError("prepared text cannot be empty")
        if self.width <= 0.0 or self.height <= 0.0:
            raise ValueError("prepared text dimensions must be positive")
        if not 0.0 <= self.baseline_from_bottom <= self.height:
            raise ValueError("prepared-text baseline must lie within its bounds")


@dataclass(frozen=True, slots=True)
class terminal_caption_t:
    terminal_id: terminal_id_t
    prepared_text: prepared_text_t


@dataclass(frozen=True, slots=True)
class polarity_band_t:
    terminal_id: terminal_id_t
    colour: colour_t


@dataclass(frozen=True, slots=True)
class body_band_t:
    """One fully prepared band positioned across a package body.

    Fractions are measured across the body's length. ``centre_fraction`` is
    the band's centre and ``width_fraction`` is its physical width. Optional
    ``sheen`` is a transverse gradient, top to bottom, that gives a metallic
    band the curvature of the body without putting colour-code policy in a
    package composer; ``colour`` then names its hue.
    """

    centre_fraction: float
    width_fraction: float
    colour: colour_t
    sheen: tuple[gradient_stop_t, ...] = ()

    def __post_init__(self) -> None:
        if not isfinite(self.centre_fraction):
            raise ValueError("body band centre fraction must be finite")
        if not isfinite(self.width_fraction):
            raise ValueError("body band width fraction must be finite")
        if self.width_fraction <= 0.0 or self.width_fraction > 1.0:
            raise ValueError("body band width fraction must be in (0, 1]")
        half_width = self.width_fraction / 2.0
        if not half_width <= self.centre_fraction <= 1.0 - half_width:
            raise ValueError("body band must lie inside the package body")


@dataclass(frozen=True, slots=True)
class package_annotation_t:
    terminal_captions: tuple[terminal_caption_t, ...] = ()
    body_marking: prepared_text_t | None = None
    polarity_band: polarity_band_t | None = None
    body_bands: tuple[body_band_t, ...] = ()
    calculated_body_marking: bool = False
    # From the polarity assignment; physical cues such as a short lead use it.
    negative_terminal: terminal_id_t | None = None
    # A turn of the standard view, resolved from the pin functions.
    view_turn: view_turn_t = view_turn_t.NONE

    def __post_init__(self) -> None:
        if self.calculated_body_marking and self.body_marking is None:
            raise ValueError("a calculated body marking needs marking text")
        terminal_ids = tuple(caption.terminal_id for caption in self.terminal_captions)
        if len(set(terminal_ids)) != len(terminal_ids):
            raise ValueError("package annotation contains duplicate terminal captions")
        positions = tuple(band.centre_fraction for band in self.body_bands)
        if positions != tuple(sorted(positions)):
            raise ValueError("package body bands must be ordered from left to right")
