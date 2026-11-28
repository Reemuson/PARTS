"""Immutable package catalogue, alias index, and shipped definitions."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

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
) -> package_definition_t:
    return package_definition_t(
        package_id_t(package_id),
        printable_designation_t(package_id),
        geometry_kind,
        geometry,
        _topology(terminal_count, case_terminal=case_terminal),
        package_composer_id_t(composer_id),
        _defaults(provenance, material, body_colour, finish),
        policy,
        kind,
    )


def shipped_package_definitions() -> tuple[package_definition_t, ...]:
    """Return the definitions referenced by shipped job configurations."""
    axial = package_geometry_kind_t.AXIAL_CYLINDRICAL
    return (
        _definition(
            "DO-201-AA",
            axial,
            axial_cylindrical_geometry_t(D("8.35"), D("5.3")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
        ),
        _definition(
            "DO-201-AD",
            axial,
            axial_cylindrical_geometry_t(D("9.0"), D("5.1")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
        ),
        _definition(
            "DO-204-AH",
            axial,
            axial_cylindrical_geometry_t(D("3.9"), D("1.7")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.GLASS,
            body_colour=package_body_colour_t.NATURAL,
            finish=package_finish_t.GLOSS,
        ),
        _definition(
            "DO-204-AL",
            axial,
            axial_cylindrical_geometry_t(D("4.7"), D("2.7")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
        ),
        _definition(
            "R-6",
            axial,
            axial_cylindrical_geometry_t(D("8.8"), D("8.8")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
        ),
        _definition(
            "T-18",
            axial,
            axial_cylindrical_geometry_t(D("8.8"), D("3.5")),
            2,
            "axial-cylindrical",
            policy=AXIAL_REFINEMENTS,
            material=package_material_t.EPOXY,
        ),
        _definition(
            "DO-213-AB",
            axial,
            axial_cylindrical_geometry_t(D("5"), D("2.4")),
            2,
            "melf",
            policy=MELF_REFINEMENTS,
            material=package_material_t.GLASS,
            body_colour=package_body_colour_t.NATURAL,
            finish=package_finish_t.GLOSS,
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
                axial_cylindrical_geometry_t(D(length), D(diameter)),
                2,
                "melf",
                policy=MELF_REFINEMENTS,
                material=package_material_t.CERAMIC,
                body_colour=package_body_colour_t.TAN,
                provenance=("Vishay MMU/MMA/MMB MELF dimensions, document 28718"),
            )
            for package_id, length, diameter in (
                ("MELF-0102", "2.2", "1.1"),
                ("MELF-0204", "3.6", "1.4"),
                ("MELF-0207", "5.8", "2.2"),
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
        _definition(
            "5MM ROUND T/H",
            package_geometry_kind_t.LED_ROUND,
            led_round_geometry_t(*map(D, ("5", "8.6", "17", "2.54", "0.6"))),
            2,
            "led-round",
        ),
        _definition(
            "BPW34",
            package_geometry_kind_t.INLINE,
            inline_geometry_t(D("4.65"), D("2"), D("1.1"), D("4.75")),
            2,
            "bpw34",
            material=package_material_t.UNSPECIFIED,
            body_colour=package_body_colour_t.NATURAL,
            provenance=(
                "Vishay BPW34 datasheet 81521 Rev. 2.1: front view width "
                "4.65 mm, body height 2 mm, 0.35 mm leads, 5.1 mm outer "
                "lead span; pitch derives from the documented span and width"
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
                    "AVX TAJ case A-D)"
                ),
            )
            for package_id, values in (
                ("EIA-3216-18", ("2.40", "1.60", "0.40", "1.20")),
                ("EIA-3528-21", ("2.70", "2.80", "0.40", "2.20")),
                ("EIA-6032-28", ("4.80", "3.20", "0.60", "2.20")),
                ("EIA-7343-31", ("6.10", "4.30", "0.60", "2.40")),
            )
        ),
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
            "TO-92",
            package_geometry_kind_t.INLINE,
            inline_geometry_t(
                D("4.8"),
                D("4.8"),
                D("11"),
                D("1.27"),
                lead_form=lead_form_t(D("0.45")),
            ),
            3,
            "to92",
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
            to243_geometry_t(
                *map(D, ("4.5", "2.5", "0.4", "0.8", "1.5", "1.6", "0.8"))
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
            # Renesas PRSS0003ZN-A: 20 x 26 mm, 5.45 pitch, 3.3 hole.
            # Hole offset and lead shoulders are nominal; recesses are omitted.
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
            ),
            3,
            "to264",
        ),
    )


SHIPPED_ALIASES = (
    package_alias_t("DO-41", package_id_t("DO-204-AL")),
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
    package_alias_t("TANT-A", package_id_t("EIA-3216-18")),
    package_alias_t("TANT-B", package_id_t("EIA-3528-21")),
    package_alias_t("TANT-C", package_id_t("EIA-6032-28")),
    package_alias_t("TANT-D", package_id_t("EIA-7343-31")),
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
    ),
    aliases=SHIPPED_ALIASES,
)
