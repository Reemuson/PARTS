"""Immutable vacuum-tube semantic records."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.core.terminal_map import external_terminal_t, outline_t
from src.families.models import label_base_t, quantity_t


class illustration_t(Enum):
    AUTO = "auto"
    SYMBOL_BASE = "symbol_base"
    BASE = "base"
    SYMBOL = "symbol"
    TEXT_ONLY = "text_only"


class on_unfit_t(Enum):
    ERROR = "error"
    TEXT_ONLY = "text_only"


class choice_source_t(Enum):
    """Where an illustration choice came from."""

    LABEL = "label"
    JOB = "job"
    ENGINE = "engine default"


class rating_system_t(Enum):
    DESIGN_CENTRE = "design_centre"
    DESIGN_MAXIMUM = "design_maximum"
    ABSOLUTE_MAXIMUM = "absolute_maximum"
    NOT_STATED = "not_stated"


class heater_kind_t(Enum):
    INDIRECT = "indirect"
    DIRECT = "direct"


class pin_link_t(Enum):
    """Why pins that carry the same electrode are not drawn as tied inside."""

    EXTERNAL = "external"  # the maker requires a link outside the tube
    NOT_STATED = "not_stated"  # the maker does not state an internal tie


@dataclass(frozen=True, slots=True)
class electrode_t:
    """One electrode of the pin vocabulary, with its section letter if any."""

    name: str
    section: str | None = None

    @property
    def token(self) -> str:
        return self.name if self.section is None else f"{self.name}@{self.section}"


@dataclass(frozen=True, slots=True)
class tube_pin_t:
    """One terminal, named exactly as the maker names it."""

    terminal: str
    electrodes: tuple[electrode_t, ...]


@dataclass(frozen=True, slots=True)
class linked_pins_t:
    pins: tuple[str, ...]
    link: pin_link_t


@dataclass(frozen=True, slots=True)
class heater_supply_t:
    voltage: quantity_t
    current: quantity_t
    arrangement: str | None = None


@dataclass(frozen=True, slots=True)
class heater_t:
    kind: heater_kind_t
    supplies: tuple[heater_supply_t, ...]


rating_scalar_t = quantity_t | Decimal | tuple[quantity_t, quantity_t]


@dataclass(frozen=True, slots=True)
class rating_value_t:
    value: rating_scalar_t
    condition: str | None = None


@dataclass(frozen=True, slots=True)
class rating_t:
    """One named field for the whole tube, or for one section."""

    field: str
    section: str | None
    values: tuple[rating_value_t, ...]
    path: str  # below the label, for example ``spec.ratings.values.anode_voltage``


@dataclass(frozen=True, slots=True)
class rating_group_t:
    """Limits, or typical characteristics, with the conditions that qualify them."""

    ratings: tuple[rating_t, ...]
    conditions: str | None = None


@dataclass(frozen=True, slots=True)
class tube_ratings_t:
    maker: str
    system: rating_system_t
    limits: rating_group_t


@dataclass(frozen=True, slots=True)
class vacuum_tube_spec_t:
    equivalents: tuple[str, ...] = ()
    heater: heater_t | None = None
    ratings: tube_ratings_t | None = None
    characteristics: rating_group_t | None = None


class pin_position_t(Enum):
    """How a base states its pin positions."""

    DIMENSIONED = "mm"
    SCHEMATIC = "schematic"


class numbering_basis_t(Enum):
    """How the order of a base's pin numbers, seen from below, is known."""

    STATED = "stated"
    INFERRED = "inferred"
    NOT_STATED = "not_stated"


class base_key_t(Enum):
    NONE = "none"
    GAP = "gap"
    SPIGOT = "spigot"
    DOT = "dot"
    NIB = "nib"


class termination_t(Enum):
    PINS = "pins"
    FLYING_LEADS = "flying_leads"


@dataclass(frozen=True, slots=True)
class base_pin_t:
    """One position in the bottom view, relative to the outline half-size."""

    terminal: str
    x: float
    y: float
    size: float = 1.0


@dataclass(frozen=True, slots=True)
class tube_base_t:
    """A validated base, seen from below with its key at the bottom."""

    designation: str
    pins: tuple[base_pin_t, ...]
    positions: pin_position_t
    key: base_key_t = base_key_t.NONE
    termination: termination_t = termination_t.PINS
    outline: outline_t = outline_t.CIRCLE
    aspect: float = 1.0  # outline width divided by height
    radial: bool = True  # pins lie on one circle
    # The external terminals that the tube has, and those that a standard base
    # offers to a pinout.
    external: tuple[external_terminal_t, ...] = ()
    optional_external: tuple[external_terminal_t, ...] = ()
    pin_circle_mm: float | None = None
    numbering: numbering_basis_t = numbering_basis_t.STATED
    # A job's own base under a name that a standard base was given later.
    shadows_standard: bool = False

    @property
    def terminals(self) -> frozenset[str]:
        names = (*(pin.terminal for pin in self.pins), *(e.id for e in self.external))
        return frozenset(names)


class heater_pins_t(Enum):
    """How the base view prints the pins of the heater or filament."""

    COLOUR = "colour"
    BLACK = "black"


@dataclass(frozen=True, slots=True)
class illustration_choice_t:
    illustration: illustration_t = illustration_t.AUTO
    illustration_source: choice_source_t = choice_source_t.ENGINE
    on_unfit: on_unfit_t | None = None  # stated by the job or label
    heater_pins: heater_pins_t = heater_pins_t.COLOUR  # stated by the job only

    @property
    def falls_back_to_text(self) -> bool:
        """An automatic choice may end as text; a stated drawing only if asked."""
        if self.on_unfit is None:
            return self.illustration is illustration_t.AUTO
        return self.on_unfit is on_unfit_t.TEXT_ONLY


@dataclass(frozen=True, slots=True)
class net_t:
    """Pins and electrodes joined inside the envelope."""

    pins: tuple[str, ...]
    nodes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class section_t:
    letter: str | None
    kind: str
    grids: tuple[str, ...]  # node names, nearest the cathode first
    beam_node: str | None = None

    def node(self, name: str) -> str:
        return name if self.letter is None else f"{name}@{self.letter}"


@dataclass(frozen=True, slots=True)
class tube_topology_t:
    """Electrical structure derived from the pinout, never from the subtype alone."""

    subtype: str
    sections: tuple[section_t, ...]
    nets: tuple[net_t, ...]

    def net_of(self, node: str) -> net_t | None:
        return next((net for net in self.nets if node in net.nodes), None)

    def has(self, node: str) -> bool:
        return self.net_of(node) is not None


@dataclass(frozen=True)
class vacuum_tube_label_t(label_base_t):
    base: tube_base_t | None = None
    pins: tuple[tube_pin_t, ...] = ()
    links: tuple[linked_pins_t, ...] = ()
    topology: tube_topology_t | None = None
    spec: vacuum_tube_spec_t = vacuum_tube_spec_t()
    choice: illustration_choice_t = illustration_choice_t()


@dataclass(frozen=True, slots=True)
class tube_job_settings_t:
    """Job-level defaults and reusable base definitions."""

    choice: illustration_choice_t = illustration_choice_t()
    bases: tuple[tuple[str, tube_base_t], ...] = ()

    def base(self, name: str) -> tube_base_t | None:
        return dict(self.bases).get(name)
