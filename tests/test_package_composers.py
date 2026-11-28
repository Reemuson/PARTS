from math import hypot
from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from src.drawing.primitives import (
    line_t,
    circle_t,
    rectangle_t,
    text_run_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.packages.annotations import (
    axial_appearance_t,
    package_annotation_t,
    polarity_band_t,
    prepared_text_t,
    round_can_appearance_t,
    body_termination_appearance_t,
    surface_finish_t,
    terminal_caption_t,
)
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.composers.axial import compose_axial_cylindrical
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.composers.round_can import compose_round_can_underside
from src.packages.composers.smd_two_terminal import compose_two_terminal_smd
from src.packages.models import package_body_colour_t, terminal_id_t
from src.packages.resolution import decode_package_reference, resolve_package_reference
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t


BLACK = colour_t(0.05, 0.05, 0.05)
WHITE = colour_t(1.0, 1.0, 1.0)
SILVER = colour_t(0.72, 0.74, 0.76)
TAN = colour_t(0.68, 0.46, 0.24)
BLUE = colour_t(0.05, 0.35, 0.8)
PROFILE = package_visual_profile_t("composer-test", Decimal("5"), Decimal("1"))
AXIAL_PROFILE = axial_visual_profile_t(PROFILE, Decimal("0.8"), Decimal("0.08"))
BOUNDS = rect_t(0.0, 0.0, 120.0, 50.0)


def resolved(package_id: str, **fields):
    raw = {"id": package_id, **fields}
    return resolve_package_reference(
        decode_package_reference(raw, SHIPPED_PACKAGE_CATALOGUE),
        SHIPPED_PACKAGE_CATALOGUE,
    )


def prepared(text: str) -> prepared_text_t:
    return prepared_text_t(
        text,
        4.0,
        4.0,
        text_style_t("Helvetica", 4.0, fill_t(WHITE)),
    )


@pytest.mark.parametrize(
    ("selector", "colour"),
    (("glass", TAN), ("blue", BLUE), ("metallic", SILVER)),
)
def test_axial_styles_are_deterministic_bounded_and_keep_inputs_immutable(
    selector, colour
):
    instance = resolved("DO-204-AL", material=selector)
    before = instance
    appearance = axial_appearance_t(colour, SILVER, surface_finish_t.GLOSS)
    annotation = package_annotation_t(
        polarity_band=polarity_band_t(terminal_id_t("2"), WHITE)
    )
    first = compose_axial_cylindrical(
        instance, appearance, annotation, BOUNDS, AXIAL_PROFILE
    )
    second = compose_axial_cylindrical(
        instance, appearance, annotation, BOUNDS, AXIAL_PROFILE
    )
    assert first == second
    assert instance == before
    validate_primitive_bounds(first.primitives, BOUNDS)
    # Approved WP-01 axial style: one continuous lead line behind a shaded
    # body, and a single cathode band flush with the terminal-2 end.
    leads = [item for item in first.primitives if isinstance(item, line_t)]
    assert len(leads) == 1
    assert leads[0].start.y == leads[0].end.y
    rectangles = [item for item in first.primitives if isinstance(item, rectangle_t)]
    assert len(rectangles) == 1
    band = rectangles[0].bounds
    assert band.left > BOUNDS.left + BOUNDS.width / 2.0
    assert band.right < leads[0].end.x


def test_blue_selector_is_colour_not_material():
    instance = resolved("DO-204-AH", material="blue")
    assert instance.body_colour is package_body_colour_t.BLUE
    assert instance.material.value == "unspecified"


@pytest.mark.parametrize(
    "appearance",
    (
        body_termination_appearance_t(BLACK, SILVER),
        body_termination_appearance_t(TAN, SILVER),
        body_termination_appearance_t(BLACK, SILVER),
    ),
)
def test_smd_appearances_share_geometry_without_changing_identity_or_topology(
    appearance,
):
    instance = resolved("DO-214-AA")
    annotation = package_annotation_t()
    plan = compose_two_terminal_smd(instance, appearance, annotation, BOUNDS, PROFILE)
    assert instance.definition.package_id.value == "DO-214-AA"
    assert len(instance.topology.terminals) == 2
    assert len(plan.primitives) == 3
    validate_primitive_bounds(plan.primitives, BOUNDS)


def test_smd_marking_and_band_are_only_emitted_when_prepared():
    instance = resolved("DO-214-AA")
    appearance = body_termination_appearance_t(BLACK, SILVER)
    empty = compose_two_terminal_smd(
        instance, appearance, package_annotation_t(), BOUNDS, PROFILE
    )
    assert not any(isinstance(item, text_run_t) for item in empty.primitives)
    annotation = package_annotation_t(
        body_marking=prepared("103"),
        polarity_band=polarity_band_t(terminal_id_t("2"), WHITE),
    )
    marked = compose_two_terminal_smd(instance, appearance, annotation, BOUNDS, PROFILE)
    assert [
        item.text for item in marked.primitives if isinstance(item, text_run_t)
    ] == ["103"]


@pytest.mark.parametrize("package_id", ("TO-205-AD", "TO-206-AA"))
def test_round_can_uses_definition_geometry_and_exact_prepared_captions(package_id):
    instance = resolved(package_id)
    captions = tuple(
        terminal_caption_t(terminal.terminal_id, prepared(terminal.terminal_id.value))
        for terminal in instance.topology.terminals
    )
    appearance = round_can_appearance_t(SILVER, BLACK, SILVER)
    plan = compose_round_can_underside(
        instance, appearance, package_annotation_t(captions), BOUNDS, PROFILE
    )
    circles = [item for item in plan.primitives if isinstance(item, circle_t)]
    # Can body plus a seal ring and a core per pin (WP-04d legacy pins).
    assert len(circles) == 1 + 2 * 3
    runs = [item for item in plan.primitives if isinstance(item, text_run_t)]
    assert [item.text for item in runs] == ["1", "2", "3"]
    # Each caption sits radially outside its own pin, on the pin's bearing.
    body = circles[0]
    cores = [item for item in circles[1:] if item.fill is not None]
    for run, core in zip(runs, cores, strict=True):
        cx = run.bounds.left + run.bounds.width / 2.0
        cy = run.bounds.bottom + run.bounds.height / 2.0
        pin_d = hypot(core.centre.x - body.centre.x, core.centre.y - body.centre.y)
        cap_d = hypot(cx - body.centre.x, cy - body.centre.y)
        assert cap_d > pin_d
        assert hypot(cx - core.centre.x, cy - core.centre.y) == pytest.approx(
            cap_d - pin_d, rel=1e-6
        )
    validate_primitive_bounds(plan.primitives, BOUNDS)


def test_uniform_fit_is_centred_and_rejects_too_small_bounds():
    from src.packages.helpers.placement import fit_physical_rect

    fitted, scale = fit_physical_rect(BOUNDS, 20.0, 10.0, PROFILE)
    assert fitted.left + fitted.width / 2.0 == pytest.approx(
        BOUNDS.left + BOUNDS.width / 2.0
    )
    assert fitted.bottom + fitted.height / 2.0 == pytest.approx(
        BOUNDS.bottom + BOUNDS.height / 2.0
    )
    assert fitted.width / 20.0 == pytest.approx(scale)
    assert fitted.height / 10.0 == pytest.approx(scale)
    with pytest.raises(ValueError, match="too small"):
        fit_physical_rect(rect_t(0, 0, 1, 1), 20.0, 10.0, PROFILE)


def test_registry_selection_is_deterministic_and_plans_are_immutable():
    instance = resolved("DO-204-AL")
    composer = PACKAGE_COMPOSERS.resolve(instance.composer_id)
    assert composer is PACKAGE_COMPOSERS.resolve(instance.composer_id)
    plan = composer(
        instance,
        axial_appearance_t(BLACK, SILVER, surface_finish_t.MATTE),
        package_annotation_t(),
        BOUNDS,
        AXIAL_PROFILE,
    )
    with pytest.raises(FrozenInstanceError):
        plan.primitives = ()  # type: ignore[misc]
