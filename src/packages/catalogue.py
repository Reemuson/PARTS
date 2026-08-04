"""Immutable package catalogue, alias index, and shipped v0.2 definitions."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from src.packages.models import (
    axial_cylindrical_geometry_t,
    inline_geometry_t,
    large_tabbed_geometry_t,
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
    radial_bead_geometry_t,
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
PARAMETRIC_REFINEMENTS = package_refinement_policy_t(allow_geometry=True)


def _topology(count: int) -> terminal_topology_t:
    return terminal_topology_t(
        tuple(
            terminal_t(terminal_id_t(str(index)), f"terminal-{index}")
            for index in range(1, count + 1)
        )
    )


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
    provenance: str = "legacy catalogue and package construction",
) -> package_definition_t:
    return package_definition_t(
        package_id_t(package_id),
        printable_designation_t(package_id),
        geometry_kind,
        geometry,
        _topology(terminal_count),
        package_composer_id_t(composer_id),
        _defaults(provenance, material, body_colour, finish),
        policy,
        kind,
    )


def shipped_package_definitions() -> tuple[package_definition_t, ...]:
    """Return the complete definitions referenced by shipped v0.2 jobs."""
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
            material=package_material_t.GLASS,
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
            inline_geometry_t(D("4.8"), D("4.8"), D("11"), D("1.27")),
            3,
            "to92",
        ),
        _definition(
            "TO-218-AA",
            package_geometry_kind_t.TABBED_INLINE,
            tabbed_inline_geometry_t(
                *map(D, ("8", "12.5", "11.9", "15", "4", "4.5", "8", "5.75"))
            ),
            3,
            "to218",
        ),
        _definition(
            "TO-220-AB",
            package_geometry_kind_t.TO220,
            to220_geometry_t(D("6.5"), D("9.5"), D("11"), D("10"), D("2.54")),
            3,
            "to220",
        ),
        _definition(
            "TO-225-AA",
            package_geometry_kind_t.INLINE,
            inline_geometry_t(D("8"), D("11"), D("16"), D("2.54"), D("3.2")),
            3,
            "to225",
        ),
        _definition(
            "TO-243-AA",
            package_geometry_kind_t.TO243,
            to243_geometry_t(
                *map(D, ("4.5", "2.76", "0.4", "0.8", "1.5", "1.6", "0.8"))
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
            large_tabbed_geometry_t(
                *map(D, ("20", "15.6", "20", "3.6", "4", "2", "6.2", "5.44"))
            ),
            3,
            "to247",
        ),
        _definition(
            "TO-264",
            package_geometry_kind_t.LARGE_TABBED,
            large_tabbed_geometry_t(
                *map(D, ("20", "26", "20", "3.81", "6.35", "6.35", "6", "5.75"))
            ),
            3,
            "to264",
        ),
    )


SHIPPED_ALIASES = (
    package_alias_t("DO-41", package_id_t("DO-204-AL")),
    package_alias_t("SOT-89", package_id_t("TO-243-AA")),
    package_alias_t("SC-62", package_id_t("TO-243-AA")),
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
    shipped_package_definitions(), aliases=SHIPPED_ALIASES
)
