"""Generate the deterministic Phase 3 package-composer review gallery."""

from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from src.drawing.replay import render_pdf
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.packages.annotations import (
    axial_appearance_t,
    package_annotation_t,
    package_appearance_t,
    polarity_band_t,
    prepared_text_t,
    round_can_appearance_t,
    smd_ceramic_capacitor_appearance_t,
    smd_diode_appearance_t,
    smd_resistor_appearance_t,
    surface_finish_t,
    terminal_caption_t,
)
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.composers.axial import compose_axial_cylindrical
from src.packages.composers.api import package_composer_t
from src.packages.composers.round_can import compose_round_can_underside
from src.packages.composers.smd_two_terminal import compose_two_terminal_smd
from src.packages.models import (
    package_id_t,
    resolved_package_instance_t,
    terminal_id_t,
)
from src.packages.resolution import decode_package_reference, resolve_package_reference
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t

BLACK = colour_t(0.04, 0.04, 0.04)
WHITE = colour_t(1.0, 1.0, 1.0)
SILVER = colour_t(0.72, 0.74, 0.76)
TAN = colour_t(0.72, 0.49, 0.24)
BLUE = colour_t(0.04, 0.35, 0.82)
GLASS = colour_t(0.52, 0.34, 0.20)
PROFILE = package_visual_profile_t("gallery", Decimal("5"), Decimal("1"))
AXIAL_PROFILE = axial_visual_profile_t(PROFILE, Decimal("0.8"), Decimal("0.08"))


def _resolved(package_id: str, **fields):
    return resolve_package_reference(
        decode_package_reference(
            {"id": package_id, **fields}, SHIPPED_PACKAGE_CATALOGUE
        ),
        SHIPPED_PACKAGE_CATALOGUE,
    )


def _text(value: str) -> prepared_text_t:
    return prepared_text_t(
        value, 5.0, 5.0, text_style_t("Helvetica", 5.0, fill_t(WHITE))
    )


def build_gallery() -> job_plan_t:
    cells = []
    entries: list[
        tuple[
            resolved_package_instance_t,
            package_composer_t,
            package_appearance_t,
            package_annotation_t,
        ]
    ] = []
    for selector, colour in (("glass", GLASS), ("blue", BLUE), ("metallic", SILVER)):
        instance = _resolved("DO-204-AL", material=selector)
        entries.append(
            (
                instance,
                compose_axial_cylindrical,
                axial_appearance_t(colour, SILVER, surface_finish_t.GLOSS),
                package_annotation_t(
                    polarity_band=polarity_band_t(terminal_id_t("2"), WHITE)
                ),
            )
        )
    chip = _resolved("DO-214-AA")
    resistor = replace(
        chip,
        definition=replace(chip.definition, package_id=package_id_t("CHIP-R-1206")),
    )
    capacitor = replace(
        chip,
        definition=replace(chip.definition, package_id=package_id_t("CHIP-C-1206")),
    )
    entries.extend(
        (
            (
                resistor,
                compose_two_terminal_smd,
                smd_resistor_appearance_t(BLACK, SILVER),
                package_annotation_t(body_marking=_text("103")),
            ),
            (
                capacitor,
                compose_two_terminal_smd,
                smd_ceramic_capacitor_appearance_t(TAN, SILVER),
                package_annotation_t(),
            ),
            (
                chip,
                compose_two_terminal_smd,
                smd_diode_appearance_t(BLACK, SILVER),
                package_annotation_t(
                    polarity_band=polarity_band_t(terminal_id_t("2"), WHITE)
                ),
            ),
        )
    )
    can_appearance = round_can_appearance_t(SILVER, BLACK, SILVER)
    for package_id in ("TO-205-AD", "TO-206-AA"):
        instance = _resolved(package_id)
        captions = tuple(
            terminal_caption_t(item.terminal_id, _text(item.terminal_id.value))
            for item in instance.topology.terminals
        )
        entries.append(
            (
                instance,
                compose_round_can_underside,
                can_appearance,
                package_annotation_t(captions),
            )
        )
    for index, (instance, composer, appearance, annotation) in enumerate(entries):
        column, row = index % 4, 1 - index // 4
        cell = rect_t(column * 150.0, row * 100.0, 150.0, 100.0)
        package_bounds = rect_t(cell.left + 8.0, cell.bottom + 8.0, 134.0, 84.0)
        profile = AXIAL_PROFILE if composer is compose_axial_cylindrical else PROFILE
        plan = composer(instance, appearance, annotation, package_bounds, profile)
        cells.append(label_plan_t(cell, cell, illustrations=(plan,)))
    return job_plan_t(
        "PARTS Phase 3 package gallery", (page_plan_t(600.0, 200.0, tuple(cells)),)
    )


if __name__ == "__main__":
    destination = Path(".docs/package-composer-gallery.pdf")
    render_pdf(destination, build_gallery())
    print(destination)
