"""Immutable package definitions, references, refinements, and resolved instances."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import TypeAlias


def _required_text(value: str, name: str) -> None:
    if not value.strip():
        raise ValueError(f"{name} must contain text")


def _positive(value: Decimal, name: str) -> None:
    if not value.is_finite() or value <= 0:
        raise ValueError(f"{name} must be finite and positive")


def _positive_values(values: tuple[tuple[str, Decimal | None], ...]) -> None:
    for name, value in values:
        if value is not None:
            _positive(value, name)


@dataclass(frozen=True, slots=True)
class package_id_t:
    value: str

    def __post_init__(self) -> None:
        _required_text(self.value, "package ID")


@dataclass(frozen=True, slots=True)
class printable_designation_t:
    value: str

    def __post_init__(self) -> None:
        _required_text(self.value, "printable designation")


@dataclass(frozen=True, slots=True)
class package_alias_t:
    """Another accepted name of a package.

    ``printed`` is false for an identifier that only older jobs use: it names
    nothing a reader of the label would recognise.
    """

    value: str
    canonical_id: package_id_t
    printed: bool = True
    # The component subtypes the name belongs to; empty when it means the same
    # package on every component.
    subtypes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _required_text(self.value, "package alias")


@dataclass(frozen=True, slots=True)
class package_composer_id_t:
    value: str

    def __post_init__(self) -> None:
        _required_text(self.value, "package composer ID")


@dataclass(frozen=True, slots=True)
class terminal_assignment_t:
    terminal: str
    function: str


@dataclass(frozen=True, slots=True)
class terminal_id_t:
    value: str

    def __post_init__(self) -> None:
        _required_text(self.value, "terminal ID")


@dataclass(frozen=True, slots=True)
class terminal_t:
    terminal_id: terminal_id_t
    conductive_group: str

    def __post_init__(self) -> None:
        _required_text(self.conductive_group, "conductive group")


@dataclass(frozen=True, slots=True)
class terminal_topology_t:
    terminals: tuple[terminal_t, ...]

    def __post_init__(self) -> None:
        if not self.terminals:
            raise ValueError("terminal topology cannot be empty")
        identities = tuple(terminal.terminal_id for terminal in self.terminals)
        if len(set(identities)) != len(identities):
            raise ValueError("terminal topology contains a duplicate terminal ID")


@dataclass(frozen=True, slots=True)
class axial_cylindrical_geometry_t:
    body_length_mm: Decimal
    body_diameter_mm: Decimal
    # From the package drawing; ``None`` leaves the lead width to the profile.
    lead_diameter_mm: Decimal | None = None
    # Length of each metal end cap, inside ``body_length_mm``. With a cap
    # length, the length and diameter are the outer envelope of the part.
    cap_length_mm: Decimal | None = None

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body length", self.body_length_mm),
                ("body diameter", self.body_diameter_mm),
                ("lead diameter", self.lead_diameter_mm),
                ("cap length", self.cap_length_mm),
            )
        )
        if (
            self.cap_length_mm is not None
            and 2 * self.cap_length_mm >= self.body_length_mm
        ):
            raise ValueError("end caps must leave an exposed body")


@dataclass(frozen=True, slots=True)
class two_terminal_smd_geometry_t:
    body_length_mm: Decimal
    body_width_mm: Decimal
    pad_width_mm: Decimal
    pad_height_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body length", self.body_length_mm),
                ("body width", self.body_width_mm),
                ("pad width", self.pad_width_mm),
                ("pad height", self.pad_height_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class three_terminal_smd_geometry_t:
    body_width_mm: Decimal
    body_height_mm: Decimal
    bottom_pad_width_mm: Decimal
    bottom_pad_height_mm: Decimal
    bottom_pad_pitch_mm: Decimal
    top_pad_width_mm: Decimal
    top_pad_height_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body width", self.body_width_mm),
                ("body height", self.body_height_mm),
                ("bottom pad width", self.bottom_pad_width_mm),
                ("bottom pad height", self.bottom_pad_height_mm),
                ("bottom pad pitch", self.bottom_pad_pitch_mm),
                ("top pad width", self.top_pad_width_mm),
                ("top pad height", self.top_pad_height_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class radial_disc_geometry_t:
    body_diameter_mm: Decimal
    lead_pitch_mm: Decimal
    lead_diameter_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body diameter", self.body_diameter_mm),
                ("lead pitch", self.lead_pitch_mm),
                ("lead diameter", self.lead_diameter_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class radial_bead_geometry_t:
    body_length_mm: Decimal
    body_width_mm: Decimal
    lead_pitch_mm: Decimal
    lead_diameter_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body length", self.body_length_mm),
                ("body width", self.body_width_mm),
                ("lead pitch", self.lead_pitch_mm),
                ("lead diameter", self.lead_diameter_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class led_round_geometry_t:
    """A two-lead LED lamp in side view, from emitting end to flange face.

    ``body_diameter_mm`` is the lens across the view and ``body_height_mm``
    its overall length, flange included. A lamp without a flange gives its
    body width as ``flange_diameter_mm`` and no ``flange_depth_mm``.
    """

    body_diameter_mm: Decimal
    body_height_mm: Decimal
    lead_length_mm: Decimal
    lead_pitch_mm: Decimal
    lead_width_mm: Decimal
    flange_diameter_mm: Decimal
    flange_depth_mm: Decimal
    # A domed emitting end; otherwise the end is flat.
    domed: bool
    # The flange is cut flush with the lens on the cathode side.
    cathode_flat: bool

    def __post_init__(self) -> None:
        if self.flange_diameter_mm < self.body_diameter_mm:
            raise ValueError("an LED flange must not be narrower than its lens")
        if not 0 <= self.flange_depth_mm < self.body_height_mm:
            raise ValueError("LED flange depth must lie within the body length")
        _positive_values(
            (
                ("body diameter", self.body_diameter_mm),
                ("body height", self.body_height_mm),
                ("lead length", self.lead_length_mm),
                ("lead pitch", self.lead_pitch_mm),
                ("lead width", self.lead_width_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class round_can_geometry_t:
    body_diameter_mm: Decimal
    tab_height_mm: Decimal
    tab_width_mm: Decimal
    pin_diameter_mm: Decimal
    pin_ring_radius_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body diameter", self.body_diameter_mm),
                ("tab height", self.tab_height_mm),
                ("tab width", self.tab_width_mm),
                ("pin diameter", self.pin_diameter_mm),
                ("pin ring radius", self.pin_ring_radius_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class lead_form_t:
    """Physical lead outline of an inline leaded package (front-view terms).

    ``tip_width_mm`` is the terminal width ``b``; a shoulder (``b1``/``b2``)
    of ``shoulder_width_mm`` runs ``shoulder_length_mm`` from the body before
    the lead narrows to its tip. A missing shoulder means a uniform lead.
    """

    tip_width_mm: Decimal
    shoulder_width_mm: Decimal | None = None
    shoulder_length_mm: Decimal | None = None

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("lead tip width", self.tip_width_mm),
                ("lead shoulder width", self.shoulder_width_mm),
                ("lead shoulder length", self.shoulder_length_mm),
            )
        )
        if (self.shoulder_width_mm is None) != (self.shoulder_length_mm is None):
            raise ValueError("lead shoulder needs both width and length")
        if (
            self.shoulder_width_mm is not None
            and self.shoulder_width_mm < self.tip_width_mm
        ):
            raise ValueError("lead shoulder cannot be narrower than its tip")


@dataclass(frozen=True, slots=True)
class inline_geometry_t:
    body_width_mm: Decimal
    body_height_mm: Decimal
    lead_length_mm: Decimal
    lead_pitch_mm: Decimal
    hole_diameter_mm: Decimal | None = None
    # Hole centre from the top (lead-opposite) edge; ``None`` centres it.
    hole_offset_mm: Decimal | None = None
    lead_form: lead_form_t | None = None

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body width", self.body_width_mm),
                ("body height", self.body_height_mm),
                ("lead length", self.lead_length_mm),
                ("lead pitch", self.lead_pitch_mm),
                ("hole diameter", self.hole_diameter_mm),
                ("hole offset", self.hole_offset_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class top_view_photodiode_geometry_t:
    """Flat top-view photodiode with a lead leaving each of two faces.

    Length runs along the lead axis and depth across it, both as seen from
    above. ``lead_length_mm`` is the drawn lead beyond each face.
    """

    body_length_mm: Decimal
    body_depth_mm: Decimal
    die_size_mm: Decimal
    lead_length_mm: Decimal
    lead_width_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body length", self.body_length_mm),
                ("body depth", self.body_depth_mm),
                ("die size", self.die_size_mm),
                ("lead length", self.lead_length_mm),
                ("lead width", self.lead_width_mm),
            )
        )
        if self.die_size_mm >= min(self.body_length_mm, self.body_depth_mm):
            raise ValueError("die must fit inside the photodiode body")


@dataclass(frozen=True, slots=True)
class tabbed_inline_geometry_t:
    tab_length_mm: Decimal
    body_length_mm: Decimal
    lead_length_mm: Decimal
    body_width_mm: Decimal
    hole_diameter_mm: Decimal
    scallop_diameter_mm: Decimal
    scallop_offset_mm: Decimal
    lead_pitch_mm: Decimal
    # Hole centre from the top of the tab; ``None`` centres it on the tab.
    hole_offset_mm: Decimal | None = None
    tab_chamfer_mm: Decimal | None = None
    lead_form: lead_form_t | None = None

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("hole offset", self.hole_offset_mm),
                ("tab chamfer", self.tab_chamfer_mm),
            )
        )
        _positive_values(
            (
                ("tab length", self.tab_length_mm),
                ("body length", self.body_length_mm),
                ("lead length", self.lead_length_mm),
                ("body width", self.body_width_mm),
                ("hole diameter", self.hole_diameter_mm),
                ("scallop diameter", self.scallop_diameter_mm),
                ("scallop offset", self.scallop_offset_mm),
                ("lead pitch", self.lead_pitch_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class to220_geometry_t:
    tab_length_mm: Decimal
    body_length_mm: Decimal
    lead_length_mm: Decimal
    body_width_mm: Decimal
    lead_pitch_mm: Decimal
    hole_diameter_mm: Decimal | None = None
    # Hole centre from the top of the tab; ``None`` centres it on the tab.
    hole_offset_mm: Decimal | None = None
    lead_form: lead_form_t | None = None

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("hole diameter", self.hole_diameter_mm),
                ("hole offset", self.hole_offset_mm),
                ("tab length", self.tab_length_mm),
                ("body length", self.body_length_mm),
                ("lead length", self.lead_length_mm),
                ("body width", self.body_width_mm),
                ("lead pitch", self.lead_pitch_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class edge_divot_t:
    """One moulded divot on each long body edge.

    ``station_mm`` is its centre measured from the body top (the edge opposite
    the leads), ``width_mm`` along the edge and ``depth_mm`` inwards.
    """

    station_mm: Decimal
    width_mm: Decimal
    depth_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("divot station", self.station_mm),
                ("divot width", self.width_mm),
                ("divot depth", self.depth_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class large_tabbed_geometry_t:
    body_width_mm: Decimal
    body_height_mm: Decimal
    lead_length_mm: Decimal
    hole_diameter_mm: Decimal
    scallop_width_mm: Decimal
    scallop_height_mm: Decimal
    scallop_offset_mm: Decimal
    lead_pitch_mm: Decimal
    # Side notches at the hole station are a variant feature, not canonical.
    edge_notches: bool = True
    lead_form: lead_form_t | None = None
    # Rounded-end divots cut into both long edges.
    edge_divots: tuple[edge_divot_t, ...] = ()

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body width", self.body_width_mm),
                ("body height", self.body_height_mm),
                ("lead length", self.lead_length_mm),
                ("hole diameter", self.hole_diameter_mm),
                ("scallop width", self.scallop_width_mm),
                ("scallop height", self.scallop_height_mm),
                ("scallop offset", self.scallop_offset_mm),
                ("lead pitch", self.lead_pitch_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class to204_geometry_t:
    body_tip_to_tip_mm: Decimal
    body_flat_to_flat_mm: Decimal
    body_corner_radius_mm: Decimal
    body_centre_arc_radius_mm: Decimal
    mount_hole_diameter_mm: Decimal
    mount_hole_pitch_mm: Decimal
    lead_diameter_mm: Decimal
    pin_arc_start_degrees: Decimal
    pin_arc_stop_degrees: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body tip to tip", self.body_tip_to_tip_mm),
                ("body flat to flat", self.body_flat_to_flat_mm),
                ("body corner radius", self.body_corner_radius_mm),
                ("body centre arc radius", self.body_centre_arc_radius_mm),
                ("mount hole diameter", self.mount_hole_diameter_mm),
                ("mount hole pitch", self.mount_hole_pitch_mm),
                ("lead diameter", self.lead_diameter_mm),
            )
        )
        if (
            not self.pin_arc_start_degrees.is_finite()
            or not self.pin_arc_stop_degrees.is_finite()
        ):
            raise ValueError("pin arc angles must be finite")


@dataclass(frozen=True, slots=True)
class to243_geometry_t:
    body_width_mm: Decimal
    body_height_mm: Decimal
    lead_width_mm: Decimal
    lead_length_mm: Decimal
    lead_pitch_mm: Decimal
    heat_transfer_width_mm: Decimal
    heat_transfer_length_mm: Decimal
    # The centre lead carries the tab and may be wider than the outer two.
    centre_lead_width_mm: Decimal | None = None

    def __post_init__(self) -> None:
        if self.centre_lead_width_mm is not None:
            _positive_values((("centre lead width", self.centre_lead_width_mm),))
        _positive_values(
            (
                ("body width", self.body_width_mm),
                ("body height", self.body_height_mm),
                ("lead width", self.lead_width_mm),
                ("lead length", self.lead_length_mm),
                ("lead pitch", self.lead_pitch_mm),
                ("heat transfer width", self.heat_transfer_width_mm),
                ("heat transfer length", self.heat_transfer_length_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class radial_can_geometry_t:
    """Upright cylindrical can with two leads from its base (radial electrolytic)."""

    body_diameter_mm: Decimal
    body_height_mm: Decimal
    lead_pitch_mm: Decimal
    lead_diameter_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body diameter", self.body_diameter_mm),
                ("body height", self.body_height_mm),
                ("lead pitch", self.lead_pitch_mm),
                ("lead diameter", self.lead_diameter_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class box_geometry_t:
    """Rectangular moulded box with two leads from its base (box film).

    ``body_width_mm`` is the box thickness seen from the side.
    """

    body_length_mm: Decimal
    body_height_mm: Decimal
    body_width_mm: Decimal
    lead_pitch_mm: Decimal
    lead_diameter_mm: Decimal

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("body length", self.body_length_mm),
                ("body height", self.body_height_mm),
                ("body width", self.body_width_mm),
                ("lead pitch", self.lead_pitch_mm),
                ("lead diameter", self.lead_diameter_mm),
            )
        )


@dataclass(frozen=True, slots=True)
class press_pack_geometry_t:
    """Disc press-pack seen from the side, between its two pole faces."""

    flange_diameter_mm: Decimal
    body_diameter_mm: Decimal
    pole_diameter_mm: Decimal
    height_mm: Decimal
    # How far each pole face stands beyond the flange or the ceramic.
    pole_step_mm: Decimal
    # Schematic: outlines show the creepage ribs without dimensions.
    rib_count: int

    def __post_init__(self) -> None:
        _positive_values(
            (
                ("flange diameter", self.flange_diameter_mm),
                ("body diameter", self.body_diameter_mm),
                ("pole diameter", self.pole_diameter_mm),
                ("height", self.height_mm),
                ("pole step", self.pole_step_mm),
            )
        )
        if not (
            self.pole_diameter_mm < self.body_diameter_mm < self.flange_diameter_mm
        ):
            raise ValueError("press-pack diameters must grow from pole to flange")
        if not 1 <= self.rib_count <= 8:
            raise ValueError("press-pack rib count must be 1 to 8")


package_geometry_t: TypeAlias = (
    axial_cylindrical_geometry_t
    | two_terminal_smd_geometry_t
    | three_terminal_smd_geometry_t
    | radial_disc_geometry_t
    | radial_bead_geometry_t
    | led_round_geometry_t
    | round_can_geometry_t
    | inline_geometry_t
    | top_view_photodiode_geometry_t
    | tabbed_inline_geometry_t
    | to220_geometry_t
    | large_tabbed_geometry_t
    | to204_geometry_t
    | to243_geometry_t
    | radial_can_geometry_t
    | box_geometry_t
    | press_pack_geometry_t
)


class package_definition_kind_t(Enum):
    STANDARD = "standard"
    PARAMETRIC = "parametric"
    MANUFACTURER_SPECIFIC = "manufacturer_specific"
    CUSTOM = "custom"


class package_geometry_kind_t(Enum):
    AXIAL_CYLINDRICAL = "axial_cylindrical"
    TWO_TERMINAL_SMD = "two_terminal_smd"
    THREE_TERMINAL_SMD = "three_terminal_smd"
    RADIAL_DISC = "radial_disc"
    RADIAL_BEAD = "radial_bead"
    LED_ROUND = "led_round"
    ROUND_CAN = "round_can"
    INLINE = "inline"
    TABBED_INLINE = "tabbed_inline"
    TO220 = "to220"
    LARGE_TABBED = "large_tabbed"
    TO204 = "to204"
    TO243 = "to243"
    RADIAL_CAN = "radial_can"
    BOX = "box"
    TOP_VIEW_PHOTODIODE = "top_view_photodiode"
    PRESS_PACK = "press_pack"


class package_material_t(Enum):
    UNSPECIFIED = "unspecified"
    EPOXY = "epoxy"
    GLASS = "glass"
    METAL = "metal"
    CERAMIC = "ceramic"
    MOULDED = "moulded"


class package_body_colour_t(Enum):
    NATURAL = "natural"
    BLACK = "black"
    BLUE = "blue"
    METALLIC = "metallic"
    TAN = "tan"


class package_finish_t(Enum):
    MATTE = "matte"
    GLOSS = "gloss"
    METALLIC = "metallic"


@dataclass(frozen=True, slots=True)
class package_refinement_policy_t:
    allow_geometry: bool = False
    allow_material: bool = False
    allow_finish: bool = False
    require_geometry: bool = False


@dataclass(frozen=True, slots=True)
class package_physical_defaults_t:
    visual_profile_id: str
    provenance: str
    material: package_material_t
    body_colour: package_body_colour_t
    finish: package_finish_t

    def __post_init__(self) -> None:
        _required_text(self.visual_profile_id, "visual profile ID")
        _required_text(self.provenance, "physical provenance")


@dataclass(frozen=True, slots=True)
class package_definition_t:
    package_id: package_id_t
    printable_designation: printable_designation_t
    geometry_kind: package_geometry_kind_t
    geometry: package_geometry_t | None
    topology: terminal_topology_t
    composer_id: package_composer_id_t
    physical_defaults: package_physical_defaults_t
    refinement_policy: package_refinement_policy_t
    kind: package_definition_kind_t = package_definition_kind_t.STANDARD

    def __post_init__(self) -> None:
        if self.geometry is None and not self.refinement_policy.require_geometry:
            raise ValueError(
                "a definition without default geometry must require geometry"
            )
        if self.geometry is not None and not geometry_matches_kind(
            self.geometry_kind, self.geometry
        ):
            raise ValueError("definition geometry does not match its geometry family")


@dataclass(frozen=True, slots=True)
class package_refinement_t:
    geometry: package_geometry_t | None = None
    material: package_material_t | None = None
    body_colour: package_body_colour_t | None = None
    finish: package_finish_t | None = None
    # Geometry fields explicitly present in the job, even when equal to defaults.
    specified_dimensions: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class package_reference_t:
    selected_id: str
    refinement: package_refinement_t = package_refinement_t()

    def __post_init__(self) -> None:
        _required_text(self.selected_id, "selected package ID")


@dataclass(frozen=True, slots=True)
class resolved_package_instance_t:
    definition: package_definition_t
    geometry: package_geometry_t
    material: package_material_t
    body_colour: package_body_colour_t
    finish: package_finish_t
    topology: terminal_topology_t
    composer_id: package_composer_id_t
    body_colour_override: package_body_colour_t | None = None
    specified_dimensions: frozenset[str] = frozenset()
    # The alias the job used, when it is one a label prints.
    supplied_alias: str | None = None


@dataclass(frozen=True, slots=True)
class text_only_package_t:
    package_id: package_id_t
    printable_designation: printable_designation_t


package_record_t: TypeAlias = package_definition_t | text_only_package_t


def geometry_matches_kind(
    kind: package_geometry_kind_t, geometry: package_geometry_t
) -> bool:
    expected_types = {
        package_geometry_kind_t.AXIAL_CYLINDRICAL: axial_cylindrical_geometry_t,
        package_geometry_kind_t.TWO_TERMINAL_SMD: two_terminal_smd_geometry_t,
        package_geometry_kind_t.THREE_TERMINAL_SMD: three_terminal_smd_geometry_t,
        package_geometry_kind_t.RADIAL_DISC: radial_disc_geometry_t,
        package_geometry_kind_t.RADIAL_BEAD: radial_bead_geometry_t,
        package_geometry_kind_t.LED_ROUND: led_round_geometry_t,
        package_geometry_kind_t.ROUND_CAN: round_can_geometry_t,
        package_geometry_kind_t.INLINE: inline_geometry_t,
        package_geometry_kind_t.TABBED_INLINE: tabbed_inline_geometry_t,
        package_geometry_kind_t.TO220: to220_geometry_t,
        package_geometry_kind_t.LARGE_TABBED: large_tabbed_geometry_t,
        package_geometry_kind_t.TO204: to204_geometry_t,
        package_geometry_kind_t.TO243: to243_geometry_t,
        package_geometry_kind_t.RADIAL_CAN: radial_can_geometry_t,
        package_geometry_kind_t.BOX: box_geometry_t,
        package_geometry_kind_t.TOP_VIEW_PHOTODIODE: top_view_photodiode_geometry_t,
        package_geometry_kind_t.PRESS_PACK: press_pack_geometry_t,
    }
    return isinstance(geometry, expected_types[kind])
