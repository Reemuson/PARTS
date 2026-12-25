"""Immutable package catalogue, alias index, and shipped definitions."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import Mapping, NamedTuple

from src.packages.models import (
    axial_cylindrical_geometry_t,
    inline_geometry_t,
    large_tabbed_geometry_t,
    lead_form_t,
    led_round_geometry_t,
    package_alias_t,
    package_body_colour_t,
    package_composer_id_t,
    package_definition_kind_t,
    package_definition_t,
    package_finish_t,
    package_geometry_t,
    package_geometry_kind_t,
    package_id_t,
    package_material_t,
    package_physical_defaults_t,
    package_record_t,
    package_refinement_policy_t,
    printable_designation_t,
    box_geometry_t,
    edge_divot_t,
    radial_bead_geometry_t,
    radial_can_geometry_t,
    radial_disc_geometry_t,
    round_can_geometry_t,
    tabbed_inline_geometry_t,
    terminal_id_t,
    terminal_t,
    terminal_topology_t,
    text_only_package_t,
    three_terminal_smd_geometry_t,
    to204_geometry_t,
    to220_geometry_t,
    to243_geometry_t,
    top_view_photodiode_geometry_t,
    press_pack_geometry_t,
    two_terminal_smd_geometry_t,
)

D = Decimal
NO_REFINEMENTS = package_refinement_policy_t()
AXIAL_REFINEMENTS = package_refinement_policy_t(
    allow_geometry=True, allow_material=True, allow_finish=True
)
MELF_REFINEMENTS = package_refinement_policy_t(allow_material=True, allow_finish=True)
PARAMETRIC_REFINEMENTS = package_refinement_policy_t(allow_geometry=True)


def _topology(count: int, *, case_terminal: bool = False) -> terminal_topology_t:
    """Number terminals from 1.

    With ``case_terminal`` the last terminal is the conductive case, named
    ``case``; the numbered pins follow the manufacturer pin numbering.
    """
    pins = count - 1 if case_terminal else count
    terminals = [
        terminal_t(terminal_id_t(str(index)), f"terminal-{index}")
        for index in range(1, pins + 1)
    ]
    if case_terminal:
        terminals.append(terminal_t(terminal_id_t("case"), "case"))
    return terminal_topology_t(tuple(terminals))


def _defaults(
    provenance: str,
    material: package_material_t = package_material_t.MOULDED,
    body_colour: package_body_colour_t = package_body_colour_t.BLACK,
    finish: package_finish_t = package_finish_t.MATTE,
) -> package_physical_defaults_t:
    return package_physical_defaults_t(
        "package-miniature", provenance, material, body_colour, finish
    )


def _definition(
    package_id: str,
    geometry_kind: package_geometry_kind_t,
    geometry: package_geometry_t | None,
    terminal_count: int,
    composer_id: str,
    *,
    policy: package_refinement_policy_t = NO_REFINEMENTS,
    kind: package_definition_kind_t = package_definition_kind_t.STANDARD,
    material: package_material_t = package_material_t.MOULDED,
    body_colour: package_body_colour_t = package_body_colour_t.BLACK,
    finish: package_finish_t = package_finish_t.MATTE,
    provenance: str = "package geometry provenance not recorded",
    case_terminal: bool = False,
    designation: str | None = None,
) -> package_definition_t:
    return package_definition_t(
        package_id_t(package_id),
        printable_designation_t(designation or package_id),
        geometry_kind,
        geometry,
        _topology(terminal_count, case_terminal=case_terminal),
        package_composer_id_t(composer_id),
        _defaults(provenance, material, body_colour, finish),
        policy,
        kind,
    )


# Moulded tantalum body length, body width, terminal length seen, terminal width.
_TANTALUM_3216 = ("2.40", "1.60", "0.40", "1.20")
_TANTALUM_3528 = ("2.70", "2.80", "0.40", "2.20")
_TANTALUM_6032 = ("4.80", "3.20", "0.60", "2.20")
_TANTALUM_7343 = ("6.10", "4.30", "0.60", "2.40")


class _led_record_t(NamedTuple):
    """One through-hole LED lamp. Millimetres; the pitch is 2.54 and the
    square lead 0.5 on every one."""

    package_id: str
    designation: str
    # Lens across the view, and length with the flange.
    diameter: str
    length: str
    lead: str
    flange: str
    flange_depth: str
    domed: bool
    cathode_flat: bool
    # Drawing number and revision.
    source: str


_LED_LAMPS = (
    _led_record_t(
        package_id="LED-3MM",
        designation="3 mm T-1",
        diameter="2.9",
        length="4.6",
        lead="27",
        flange="3.2",
        flange_depth="1",
        domed=True,
        cathode_flat=False,
        source="WP710A10ID, DSAL0505 rev V.12A",
    ),
    _led_record_t(
        package_id="LED-5MM",
        designation="5 mm T-1¾",
        diameter="5",
        length="8.6",
        lead="27",
        flange="5.9",
        flange_depth="1",
        domed=True,
        cathode_flat=True,
        source="WP7113ID, DSAF0012 rev V.14A",
    ),
    _led_record_t(
        package_id="LED-8MM",
        designation="8 mm round",
        diameter="8",
        length="11",
        lead="27",
        flange="9",
        flange_depth="2",
        domed=True,
        cathode_flat=True,
        source="WP793ID, DSAF2465 rev V.10A",
    ),
    _led_record_t(
        package_id="LED-10MM",
        designation="10 mm round",
        diameter="10",
        length="13.5",
        lead="27",
        flange="11",
        flange_depth="2",
        domed=True,
        cathode_flat=False,
        source="WP813ID, DSAE9418 rev V.10A",
    ),
    _led_record_t(
        package_id="LED-5MM-FLAT",
        designation="5 mm flat top",
        diameter="5",
        length="9.6",
        lead="25",
        flange="5.9",
        flange_depth="1",
        domed=False,
        cathode_flat=True,
        source="WP483IDT, DSAF2548 rev V.10A",
    ),
    _led_record_t(
        package_id="LED-RECT-2X5",
        designation="2 × 5 mm rectangular",
        diameter="5",
        length="7",
        lead="27",
        flange="5",
        flange_depth="0",
        domed=False,
        cathode_flat=False,
        source=("WP113IDT, DSAF1525 rev V.10A; 2 mm thick, not seen in this view"),
    ),
)


def _led_lamp(record: _led_record_t) -> package_definition_t:
    geometry = led_round_geometry_t(
        body_diameter_mm=D(record.diameter),
        body_height_mm=D(record.length),
        lead_length_mm=D(record.lead),
        lead_pitch_mm=D("2.54"),
        lead_width_mm=D("0.5"),
        flange_diameter_mm=D(record.flange),
        flange_depth_mm=D(record.flange_depth),
        domed=record.domed,
        cathode_flat=record.cathode_flat,
    )
    return _definition(
        record.package_id,
        package_geometry_kind_t.LED_ROUND,
        geometry,
        2,
        "led-round",
        designation=record.designation,
        provenance=f"Kingbright {record.source}, package dimensions, page 1",
    )


def shipped_package_definitions() -> tuple[package_definition_t, ...]:
    """Return the definitions referenced by shipped job configurations."""
    axial = package_geometry_kind_t.AXIAL_CYLINDRICAL
    return (
        _definition(
            "DO-201-AA",
            axial,
            axial_cylindrical_geometry_t(D("8.35"), D("5.3"), D("1.25")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
            provenance=(
                "unsourced, illustrative: no maker drawing found under this name; "
                "lead diameter assumed from onsemi case 267-05 (DO-201AD)"
            ),
        ),
        _definition(
            "DO-201-AD",
            axial,
            axial_cylindrical_geometry_t(D("9.0"), D("5.1"), D("1.25")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
            provenance=(
                "onsemi case 267-05 issue G and Diodes Inc DO-201AD outline: length "
                "7.2-9.5 mm, diameter 4.8-5.3 mm, lead 1.2-1.3 mm"
            ),
        ),
        _definition(
            "DO-204-AH",
            axial,
            axial_cylindrical_geometry_t(D("3.9"), D("1.7"), D("0.5")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.GLASS,
            body_colour=package_body_colour_t.NATURAL,
            finish=package_finish_t.GLOSS,
            provenance=(
                "onsemi case 017AG (DO-204AH) issue O: length 3.05-4.56 mm, diameter "
                "1.53-1.91 mm, lead 0.46-0.533 mm; some makers stop at 3.4 mm length"
            ),
        ),
        _definition(
            "DO-204-AL",
            axial,
            axial_cylindrical_geometry_t(D("4.7"), D("2.7"), D("0.8")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
            provenance=(
                "Diodes Inc DO-41 (Plastic) 2017-05-15: length 4.06-5.21 mm, "
                "diameter 2.00-2.72 mm, lead 0.71-0.864 mm"
            ),
        ),
        _definition(
            "R-6",
            axial,
            axial_cylindrical_geometry_t(D("8.8"), D("8.8"), D("1.27")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
            provenance=(
                "Vishay P600 outline, document 88692: length and diameter 8.6-9.1 "
                "mm, lead 1.22-1.32 mm"
            ),
        ),
        _definition(
            "T-18",
            axial,
            axial_cylindrical_geometry_t(D("8.8"), D("3.5"), D("1.0")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
            provenance=(
                "illustrative: no maker drawing found under this name; dimensions "
                "fall within onsemi case 017AA (8.38-8.89 x 3.30-3.68 mm, lead "
                "0.94-1.09 mm)"
            ),
        ),
        _definition(
            "DO-213-AB",
            axial,
            axial_cylindrical_geometry_t(D("5"), D("2.4"), cap_length_mm=D("0.55")),
            2,
            "melf",
            policy=MELF_REFINEMENTS,
            material=package_material_t.GLASS,
            body_colour=package_body_colour_t.NATURAL,
            finish=package_finish_t.GLOSS,
            provenance=(
                "Vishay ZM4728A, document 85786 Rev. 1.7, MELF DO-213AB glass: "
                "length 4.8-5.2 mm, diameter 2.4-2.6 mm, caps 0.55 mm. Moulded "
                "full-size MELF variants of this outline are not drawn separately"
            ),
        ),
        *(
            _definition(
                package_id,
                package_geometry_kind_t.TWO_TERMINAL_SMD,
                two_terminal_smd_geometry_t(*map(D, values)),
                2,
                "two-terminal-smd",
            )
            for package_id, values in (
                ("DO-214-AA", ("4.32", "3.62", "1.2", "2.1")),
                ("DO-214-AB", ("6.86", "5.9", "1.2", "2.97")),
                ("DO-214-AC", ("4.3", "2.6", "1.2", "1.45")),
            )
        ),
        # Shared flat-chip geometry. Component families own the body colour and
        # marking policy, so these definitions serve resistors and MLCCs alike.
        # Overall dimensions and termination lengths follow the nominal values
        # in Vishay flat-chip resistor data; body length excludes both caps.
        *(
            _definition(
                package_id,
                package_geometry_kind_t.TWO_TERMINAL_SMD,
                two_terminal_smd_geometry_t(*map(D, values)),
                2,
                "two-terminal-smd",
                material=package_material_t.CERAMIC,
                provenance=(
                    "Vishay flat-chip resistor dimensions, documents 20059, "
                    "20052, and standard nominal case designations"
                ),
            )
            for package_id, values in (
                ("01005", ("0.20", "0.20", "0.10", "0.20")),
                ("0201", ("0.30", "0.30", "0.15", "0.30")),
                ("0402", ("0.50", "0.50", "0.25", "0.50")),
                ("0603", ("1.00", "0.80", "0.30", "0.80")),
                ("0805", ("1.40", "1.25", "0.30", "1.25")),
                ("1206", ("2.30", "1.60", "0.45", "1.60")),
                ("1210", ("2.30", "2.50", "0.45", "2.50")),
                ("1812", ("3.50", "3.20", "0.50", "3.20")),
                ("2010", ("3.80", "2.50", "0.60", "2.50")),
                ("2512", ("5.10", "3.20", "0.60", "3.20")),
            )
        ),
        # IEC/DIN MELF resistor sizes. These remain separate from DO-213-AB,
        # whose default glass appearance is retained for diode use.
        *(
            _definition(
                package_id,
                axial,
                axial_cylindrical_geometry_t(
                    D(length), D(diameter), cap_length_mm=D(cap)
                ),
                2,
                "melf",
                policy=MELF_REFINEMENTS,
                material=package_material_t.CERAMIC,
                body_colour=package_body_colour_t.TAN,
                provenance=(
                    "Vishay MMU/MMA/MMB MELF, document 28963 (2 June 2026), "
                    "nominal L, D and cap length K"
                ),
            )
            for package_id, length, diameter, cap in (
                ("MELF-0102", "2.2", "1.1", "0.40"),
                ("MELF-0204", "3.6", "1.4", "0.75"),
                ("MELF-0207", "5.8", "2.2", "1.15"),
            )
        ),
        _definition(
            "RES-AXIAL",
            axial,
            axial_cylindrical_geometry_t(D("6.3"), D("2.5")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            kind=package_definition_kind_t.PARAMETRIC,
            material=package_material_t.CERAMIC,
            body_colour=package_body_colour_t.TAN,
            provenance="generic 0.25 W axial resistor default; geometry is refinable",
        ),
        _definition(
            "SOT-23",
            package_geometry_kind_t.THREE_TERMINAL_SMD,
            three_terminal_smd_geometry_t(
                *map(D, ("2.9", "1.3", "0.4", "0.6", "1.9", "0.4", "0.6"))
            ),
            3,
            "three-terminal-smd",
        ),
        _definition(
            "SOT-323",
            package_geometry_kind_t.THREE_TERMINAL_SMD,
            three_terminal_smd_geometry_t(
                *map(D, ("2.2", "1.35", "0.4", "0.425", "1.3", "0.4", "0.525"))
            ),
            3,
            "three-terminal-smd",
        ),
        *(_led_lamp(record) for record in _LED_LAMPS),
        _definition(
            "BPW34",
            package_geometry_kind_t.TOP_VIEW_PHOTODIODE,
            top_view_photodiode_geometry_t(*map(D, ("4.65", "4.3", "3", "1.1", "0.7"))),
            2,
            "bpw34",
            material=package_material_t.UNSPECIFIED,
            body_colour=package_body_colour_t.NATURAL,
            provenance=(
                "Vishay BPW34 datasheet 81521 Rev. 2.1, top view: 4.65 mm along the "
                "leads, 4.3 mm across, 3 x 3 mm sensitive area, 0.7 mm lead. Lead "
                "length shown beyond the body is illustrative: the real leads turn "
                "down at once"
            ),
        ),
        _definition(
            "CAP-DISC",
            package_geometry_kind_t.RADIAL_DISC,
            radial_disc_geometry_t(D("7"), D("5"), D("0.6")),
            2,
            "capacitor-disc",
            policy=PARAMETRIC_REFINEMENTS,
            kind=package_definition_kind_t.PARAMETRIC,
            material=package_material_t.CERAMIC,
            body_colour=package_body_colour_t.TAN,
        ),
        _definition(
            "CAP-BEAD",
            package_geometry_kind_t.RADIAL_BEAD,
            radial_bead_geometry_t(D("4"), D("2.5"), D("5"), D("0.6")),
            2,
            "capacitor-bead",
            policy=PARAMETRIC_REFINEMENTS,
            kind=package_definition_kind_t.PARAMETRIC,
            material=package_material_t.CERAMIC,
            body_colour=package_body_colour_t.TAN,
        ),
        _definition(
            "CAP-RADIAL",
            package_geometry_kind_t.RADIAL_CAN,
            radial_can_geometry_t(D("5"), D("11"), D("2"), D("0.5")),
            2,
            "radial-can",
            policy=PARAMETRIC_REFINEMENTS,
            kind=package_definition_kind_t.PARAMETRIC,
            material=package_material_t.METAL,
            body_colour=package_body_colour_t.BLACK,
            provenance=(
                "parametric radial can; default 5 x 11 mm, 2 mm pitch "
                "(Panasonic FC, Nichicon UPW case codes)"
            ),
        ),
        _definition(
            "CAP-BOX",
            package_geometry_kind_t.BOX,
            box_geometry_t(D("7.2"), D("6.5"), D("2.5"), D("5"), D("0.5")),
            2,
            "box",
            policy=PARAMETRIC_REFINEMENTS,
            kind=package_definition_kind_t.PARAMETRIC,
            material=package_material_t.MOULDED,
            body_colour=package_body_colour_t.BLUE,
            provenance=(
                "parametric box; default 7.2 x 2.5 x 6.5 mm at 5 mm pitch "
                "(WIMA MKS2, EPCOS B32529 box sizes)"
            ),
        ),
        _definition(
            "CAP-AXIAL",
            package_geometry_kind_t.AXIAL_CYLINDRICAL,
            axial_cylindrical_geometry_t(D("11"), D("5")),
            2,
            "axial-cylindrical",
            policy=PARAMETRIC_REFINEMENTS,
            kind=package_definition_kind_t.PARAMETRIC,
            # The visible surface is a coloured plastic sleeve over the can;
            # unspecified material keeps the sleeve hue instead of a diode
            # epoxy or metal palette.
            material=package_material_t.UNSPECIFIED,
            body_colour=package_body_colour_t.BLUE,
            provenance="parametric axial can; default 5 x 11 mm",
        ),
        *(
            _definition(
                package_id,
                package_geometry_kind_t.TWO_TERMINAL_SMD,
                two_terminal_smd_geometry_t(*map(D, values)),
                2,
                "two-terminal-smd",
                material=package_material_t.MOULDED,
                body_colour=package_body_colour_t.TAN,
                provenance=(
                    "EIA-535-BAAC moulded tantalum case sizes (KEMET T491, "
                    "document T2005)"
                ),
            )
            # Height codes differ only in the third number: a top view draws them
            # alike. Lengths are L - 2S, S and F of the KEMET table.
            for package_id, values in (
                ("EIA-3216-12", _TANTALUM_3216),
                ("EIA-3216-18", _TANTALUM_3216),
                ("EIA-3528-12", _TANTALUM_3528),
                ("EIA-3528-21", _TANTALUM_3528),
                ("EIA-6032-15", _TANTALUM_6032),
                ("EIA-6032-28", _TANTALUM_6032),
                ("EIA-7343-20", _TANTALUM_7343),
                ("EIA-7343-31", _TANTALUM_7343),
                ("EIA-7343-43", _TANTALUM_7343),
                ("EIA-7360-38", ("6.10", "6.00", "0.60", "4.10")),
            )
        ),
        _definition(
            "CAP-TANTALUM",
            package_geometry_kind_t.RADIAL_CAN,
            radial_can_geometry_t(D("5"), D("7.62"), D("2.54"), D("0.51")),
            2,
            "capacitor-drop",
            policy=PARAMETRIC_REFINEMENTS,
            kind=package_definition_kind_t.PARAMETRIC,
            material=package_material_t.EPOXY,
            body_colour=package_body_colour_t.TAN,
            provenance=(
                "parametric dipped tantalum; default 5 x 7.62 mm largest body at "
                "2.54 mm pitch, 0.51 mm wire (Vishay 199D, document 40020, "
                "case B; D 4.4-9.6 mm and H 7.11-16.5 mm over cases A-F)"
            ),
        ),
        *(
            _definition(
                package_id,
                package_geometry_kind_t.TWO_TERMINAL_SMD,
                two_terminal_smd_geometry_t(*map(D, values)),
                2,
                "two-terminal-smd",
                body_colour=package_body_colour_t.NATURAL,
                provenance=provenance,
            )
            for package_id, values, provenance in (
                (
                    "PLCC-2-3528",
                    ("3.2", "2.8", "0.15", "2.2"),
                    "Kingbright SMD LED catalogue 2015 p.18, AA3528: 3.5 x 2.8 mm "
                    "over terminals, 2.4 mm cavity; makers put either electrode at "
                    "the marked corner, so the mark follows the job",
                ),
                (
                    "LED-2835",
                    ("3.2", "2.8", "0.15", "2.0"),
                    "Bridgelux DS544-2 Figure 10: 3.5 x 2.8 mm over terminals, "
                    "corner cathode mark; terminal projection and window are read "
                    "from the figure",
                ),
            )
        ),
        *(
            _definition(
                package_id,
                package_geometry_kind_t.PRESS_PACK,
                geometry,
                2,
                "press-pack",
                material=package_material_t.CERAMIC,
                body_colour=package_body_colour_t.NATURAL,
                provenance=(
                    f"Vishay outline document {document}, largest diameters and "
                    "height; ribs are schematic"
                ),
            )
            for package_id, document, geometry in (
                (
                    "DO-200-AA",
                    "95248",
                    press_pack_geometry_t(
                        D("42"), D("38"), D("19"), D("14.4"), D("0.3"), 1
                    ),
                ),
                (
                    "DO-200-AB",
                    "95246",
                    press_pack_geometry_t(
                        D("58.5"), D("53"), D("34"), D("26.9"), D("0.8"), 4
                    ),
                ),
                (
                    "DO-200-AC",
                    "95247",
                    press_pack_geometry_t(
                        D("74.5"), D("67"), D("47.5"), D("27.5"), D("1"), 4
                    ),
                ),
            )
        ),
        # TO-204 is drawn to a legacy compensation, not to one scale: the 25.4 mm
        # hole pitch is below JEDEC TO-204AA U (30.15 mm BSC, onsemi Case 1-07)
        # because the filleted flange is drawn about 32.6 mm wide at the hole
        # scale. The drawn hole pitch to width (0.78) matches the real part
        # (0.766), so do not correct the pitch alone.
        _definition(
            "TO-204-AA",
            package_geometry_kind_t.TO204,
            to204_geometry_t(
                *map(
                    D,
                    (
                        "38.8",
                        "25.4",
                        "4.4",
                        "11.4",
                        "4.1",
                        "25.4",
                        "1.0",
                        "65",
                        "-65",
                    ),
                )
            ),
            3,
            "to204",
            case_terminal=True,
            material=package_material_t.METAL,
            body_colour=package_body_colour_t.METALLIC,
            finish=package_finish_t.METALLIC,
        ),
        _definition(
            "TO-205-AD",
            package_geometry_kind_t.ROUND_CAN,
            round_can_geometry_t(*map(D, ("9.4", "1", "1.8", "0.74", "2.54"))),
            3,
            "round-can",
            material=package_material_t.METAL,
            body_colour=package_body_colour_t.METALLIC,
            finish=package_finish_t.METALLIC,
        ),
        _definition(
            "TO-206-AA",
            package_geometry_kind_t.ROUND_CAN,
            round_can_geometry_t(*map(D, ("5.8", "1", "2", "0.74", "1.27"))),
            3,
            "round-can",
            material=package_material_t.METAL,
            body_colour=package_body_colour_t.METALLIC,
            finish=package_finish_t.METALLIC,
        ),
        _definition(
            "TO-226-AA",
            package_geometry_kind_t.INLINE,
            # Body, 1.27 mm pitch and lead width are within the Bourns outline
            # MD-TO92-001-a (4.44-5.21 x 4.32-5.34 mm). The leads are shortened.
            inline_geometry_t(
                D("4.8"),
                D("4.8"),
                D("11"),
                D("1.27"),
                lead_form=lead_form_t(D("0.45")),
            ),
            3,
            "to92",
            provenance=(
                "Bourns TO-92 outline, titled TO-226AA, JEDEC Publication 95; "
                "https://www.bourns.com/pdfs/TO-92pkg.pdf"
            ),
        ),
        _definition(
            "TO-218-AA",
            package_geometry_kind_t.TABBED_INLINE,
            # onsemi Case 340D: overall height up to 20.35, pitch 5.40-5.55,
            # hole 4.00-4.10 and lead width 1.10-1.30. Recesses are illustrative.
            tabbed_inline_geometry_t(
                D("8"),
                D("12.3"),
                D("11.9"),
                D("15"),
                D("4.1"),
                D("4.5"),
                D("8"),
                D("5.45"),
                hole_offset_mm=D("4.6"),
                tab_chamfer_mm=D("1.5"),
                lead_form=lead_form_t(D("1.2"), D("2.0"), D("3.0")),
            ),
            3,
            "to218",
        ),
        _definition(
            "TO-220-AB",
            package_geometry_kind_t.TO220,
            # JEDEC TO-220AB: hole 3.54-3.96, centre 2.54-3.0 below the tab
            # top; leads b 0.7-0.9 with b1 shoulders 1.14-1.40.
            to220_geometry_t(
                D("6.5"),
                D("9.5"),
                D("11"),
                D("10"),
                D("2.54"),
                D("3.8"),
                D("2.8"),
                lead_form_t(D("0.81"), D("1.27"), D("3.0")),
            ),
            3,
            "to220",
        ),
        _definition(
            "TO-220-AC",
            package_geometry_kind_t.TO220,
            to220_geometry_t(
                D("6.5"),
                D("9.5"),
                D("11"),
                D("10"),
                D("2.54"),
                D("3.8"),
                D("2.8"),
                lead_form_t(D("0.81"), D("1.27"), D("3.0")),
            ),
            2,
            "to220",
            provenance=(
                "onsemi MBR735 datasheet (Case 221B-04 TO-220AC): leads in the "
                "outer grid positions; https://www.onsemi.com/pdf/datasheet/"
                "mbr735-d.pdf"
            ),
        ),
        _definition(
            "TO-225-AA",
            package_geometry_kind_t.INLINE,
            # Diodes Inc. TO126 / Philips SOT32 (BD139): pitch 2.28, body
            # 7.4-7.8 x 10.5-11, hole 3.0-3.2 at 3.6-3.9 from the top, b 0.76.
            inline_geometry_t(
                D("7.8"),
                D("11"),
                D("16"),
                D("2.28"),
                D("3.2"),
                hole_offset_mm=D("3.75"),
                lead_form=lead_form_t(D("0.76"), D("1.2"), D("1.6")),
            ),
            3,
            "to225",
        ),
        _definition(
            "TO-243-AA",
            package_geometry_kind_t.TO243,
            # Vishay 72710 nominals: outer leads B1 0.36-0.48 and, last,
            # centre lead B 0.44-0.56.
            to243_geometry_t(
                *map(D, ("4.5", "2.5", "0.42", "0.8", "1.5", "1.6", "0.8", "0.5"))
            ),
            3,
            "to243",
            provenance=(
                "Vishay https://www.vishay.com/docs/72710/72710.pdf; "
                "Nexperia https://assets.nexperia.com/documents/data-sheet/"
                "BCP51_BCX51_BC51PA.pdf"
            ),
        ),
        _definition(
            "TO-247",
            package_geometry_kind_t.LARGE_TABBED,
            # Diodes Inc. TO247 Standard/Type WH, IR TO-247AC: E 15.75-16.25
            # wide, D 20.8-21.1 tall, e 5.44, hole 3.55-3.65 at Q 5.5-6.0,
            # b 1.07-1.33 with b2 shoulders about 2.0.
            large_tabbed_geometry_t(
                D("15.9"),
                D("20.9"),
                D("20"),
                D("3.6"),
                D("4"),
                D("2"),
                D("5.7"),
                D("5.44"),
                lead_form=lead_form_t(D("1.2"), D("2.0"), D("4.0")),
            ),
            3,
            "to247",
        ),
        _definition(
            "TO-264",
            package_geometry_kind_t.LARGE_TABBED,
            # Renesas PRSS0003ZN-A (TO-264A): 20 x 26 mm, 5.45 pitch, 3.3
            # hole at 6.0 from the top. Lead shoulders are nominal. Divots:
            # large at the dimensioned 6.0 hole station, small at 15.0
            # (measured from the Renesas figure); widths from onsemi Case
            # 340G reference dimensions N 4.35 and R 2.25; depths measured
            # from the Renesas figure (illustrative). Other makers differ.
            # https://www.renesas.com/en/document/psc/package-drawing-264-3pin-prss0003zn
            # https://www.onsemi.com/pdf/datasheet/mjl21193-d.pdf
            large_tabbed_geometry_t(
                D("20"),
                D("26"),
                D("20"),
                D("3.3"),
                D("6.35"),
                D("6.35"),
                D("6"),
                D("5.45"),
                edge_notches=False,
                lead_form=lead_form_t(D("1.2"), D("2.0"), D("4.0")),
                edge_divots=(
                    edge_divot_t(D("6.0"), D("4.35"), D("3.0")),
                    edge_divot_t(D("15.0"), D("2.25"), D("2.0")),
                ),
            ),
            3,
            "to264",
        ),
    )


SHIPPED_ALIASES = (
    # Former JEDEC names and the names makers print for the same outline. A name
    # that makers use for more than one outline (TO-220, DO-27) is not an alias.
    package_alias_t("DO-35", package_id_t("DO-204-AH")),
    package_alias_t("DO-41", package_id_t("DO-204-AL")),
    package_alias_t("SMA", package_id_t("DO-214-AC")),
    package_alias_t("SMB", package_id_t("DO-214-AA")),
    package_alias_t("SMC", package_id_t("DO-214-AB")),
    package_alias_t("TO-3", package_id_t("TO-204-AA")),
    package_alias_t("TO-39", package_id_t("TO-205-AD")),
    package_alias_t("TO-18", package_id_t("TO-206-AA")),
    # The identifier used up to version 0.6.0.
    package_alias_t("TO-92", package_id_t("TO-226-AA")),
    package_alias_t("TO-126", package_id_t("TO-225-AA")),
    package_alias_t("SOT-89", package_id_t("TO-243-AA")),
    package_alias_t("SC-62", package_id_t("TO-243-AA")),
    package_alias_t("0402M", package_id_t("01005")),
    package_alias_t("0603M", package_id_t("0201")),
    package_alias_t("1005M", package_id_t("0402")),
    package_alias_t("1608M", package_id_t("0603")),
    package_alias_t("2012M", package_id_t("0805")),
    package_alias_t("3216M", package_id_t("1206")),
    package_alias_t("3225M", package_id_t("1210")),
    package_alias_t("4532M", package_id_t("1812")),
    package_alias_t("5025M", package_id_t("2010")),
    package_alias_t("6332M", package_id_t("2512")),
    package_alias_t("RC2211M", package_id_t("MELF-0102")),
    package_alias_t("RC3715M", package_id_t("MELF-0204")),
    package_alias_t("RC6123M", package_id_t("MELF-0207")),
    package_alias_t("MMU-0102", package_id_t("MELF-0102")),
    package_alias_t("MMA-0204", package_id_t("MELF-0204")),
    package_alias_t("MMB-0207", package_id_t("MELF-0207")),
    package_alias_t("T-1", package_id_t("LED-3MM")),
    package_alias_t("3MM ROUND T/H", package_id_t("LED-3MM"), printed=False),
    # The designation already says T-1¾.
    package_alias_t("T-1 3/4", package_id_t("LED-5MM"), printed=False),
    # The identifier used up to version 0.5.0.
    package_alias_t("5MM ROUND T/H", package_id_t("LED-5MM"), printed=False),
    package_alias_t("8MM ROUND T/H", package_id_t("LED-8MM"), printed=False),
    package_alias_t("10MM ROUND T/H", package_id_t("LED-10MM"), printed=False),
    package_alias_t("5MM FLAT TOP T/H", package_id_t("LED-5MM-FLAT"), printed=False),
    package_alias_t("2X5MM RECT T/H", package_id_t("LED-RECT-2X5"), printed=False),
    # Vishay 293D and KEMET T491 agree on cases A to D. They do not agree on E
    # (EIA-7343-43 or EIA-7360-38), so no further letter is a name here.
    *(
        package_alias_t(name, package_id_t(canonical), subtypes=("tantalum",))
        for name, canonical in (
            ("Case A", "EIA-3216-18"),
            ("Case B", "EIA-3528-21"),
            ("Case C", "EIA-6032-28"),
            ("Case D", "EIA-7343-31"),
        )
    ),
)

# Names that earlier versions accepted, with the package each one selected. They
# are refused with that package in the message: nothing is replaced silently.
RETIRED_PACKAGE_NAMES: Mapping[str, str] = MappingProxyType(
    {
        "TANT-A": "EIA-3216-18",
        "TANT-B": "EIA-3528-21",
        "TANT-C": "EIA-6032-28",
        "TANT-D": "EIA-7343-31",
    }
)


@dataclass(frozen=True, slots=True)
class package_catalogue_t:
    definitions: tuple[package_definition_t, ...]
    text_only_records: tuple[text_only_package_t, ...] = ()
    aliases: tuple[package_alias_t, ...] = ()

    def __post_init__(self) -> None:
        records: tuple[package_record_t, ...] = (
            *self.definitions,
            *self.text_only_records,
        )
        identities = tuple(record.package_id.value for record in records)
        alias_keys = tuple(alias.value for alias in self.aliases)
        _reject_duplicates(identities, "package ID")
        _reject_duplicates(alias_keys, "package alias")
        collisions = set(identities).intersection(alias_keys)
        if collisions:
            raise ValueError(f"package ID and alias collide: {sorted(collisions)[0]}")
        targets = {definition.package_id for definition in self.definitions}
        for alias in self.aliases:
            if alias.canonical_id not in targets:
                raise ValueError(
                    f"package alias target does not exist: {alias.canonical_id.value}"
                )

    def resolve(self, key: str) -> package_record_t:
        for definition in self.definitions:
            if definition.package_id.value == key:
                return definition
        for record in self.text_only_records:
            if record.package_id.value == key:
                return record
        for alias in self.aliases:
            if alias.value == key:
                return self.resolve(alias.canonical_id.value)
        raise KeyError(key)

    def alias(self, key: str) -> package_alias_t | None:
        return next((item for item in self.aliases if item.value == key), None)

    def printed_alias(self, key: str) -> str | None:
        """The alias itself when ``key`` is one that a label prints."""
        return next(
            (a.value for a in self.aliases if a.value == key and a.printed), None
        )

    def similar_names(self, key: str) -> tuple[str, ...]:
        """Accepted names that differ in case or only lack the variant suffix."""
        wanted = key.strip().casefold()
        names = [item.package_id.value for item in self.definitions]
        names.extend(item.package_id.value for item in self.text_only_records)
        names.extend(alias.value for alias in self.aliases)
        same = tuple(name for name in names if name.casefold() == wanted)
        variants = (n for n in names if n.casefold().startswith(f"{wanted}-"))
        return same or tuple(variants)

    def definition(self, selected_id: str) -> package_definition_t:
        record = self.resolve(selected_id)
        if not isinstance(record, package_definition_t):
            raise TypeError(f"package is text-only: {selected_id}")
        return record


def _reject_duplicates(values: tuple[str, ...], name: str) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            raise ValueError(f"duplicate {name}: {value}")
        seen.add(value)


SHIPPED_PACKAGE_CATALOGUE = package_catalogue_t(
    shipped_package_definitions(),
    text_only_records=(
        text_only_package_t(package_id_t("DO-200"), printable_designation_t("DO-200")),
        # No dimensioned outline was found for it.
        text_only_package_t(
            package_id_t("DO-200-AD"), printable_designation_t("DO-200-AD")
        ),
    ),
    aliases=SHIPPED_ALIASES,
)
