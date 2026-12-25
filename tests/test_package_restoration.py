"""WP-04d Stage 3 package geometry, caption and material regressions."""

from decimal import Decimal
from math import atan2, degrees, hypot, isclose

from dataclasses import replace

import pytest

from src.drawing.primitives import (
    circle_t,
    line_t,
    path_t,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.families.captions import PIN_CAPTION_SIZE
from src.packages.annotations import (
    MIN_BODY_MARKING_SIZE,
    body_lead_appearance_t,
    round_can_appearance_t,
    body_termination_appearance_t,
    package_annotation_t,
    polarity_band_t,
    prepared_text_t,
    terminal_caption_t,
)
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.composers.led_round import _ANVIL as LED_ANVIL
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.helpers.dipped_radial import LEAD_COLOUR
from src.packages.helpers.leaded_side_view import caption_centres
from src.packages.helpers.metal_can import CAN_FILL, PIN_CORE, TO204_SEAL
from src.packages.resolution import decode_package_reference, resolve_package_reference
from src.packages.visual_profiles import NOMINAL_PACKAGE_PROFILE
from src.planning.geometry import rect_t

BLACK = colour_t(0.12, 0.12, 0.12)
SILVER = colour_t(0.75, 0.75, 0.75)
TAN = colour_t(0.886, 0.678, 0.345)
INK = colour_t(0.761, 0.498, 0.286)
BOUNDS = rect_t(0.0, 0.0, 40.0, 30.0)


def resolved(package_id: str):
    return resolve_package_reference(
        decode_package_reference({"id": package_id}, SHIPPED_PACKAGE_CATALOGUE),
        SHIPPED_PACKAGE_CATALOGUE,
    )


def text(value: str, size: float = PIN_CAPTION_SIZE) -> prepared_text_t:
    return prepared_text_t(
        value,
        size * 0.6 * len(value),
        size,
        text_style_t("Helvetica", size, fill_t(BLACK)),
        size * 0.2,
    )


def captions_for(instance, names):
    return package_annotation_t(
        tuple(
            terminal_caption_t(terminal.terminal_id, text(name))
            for terminal, name in zip(instance.topology.terminals, names, strict=True)
        )
    )


def compose(instance, appearance, annotation, bounds=BOUNDS):
    return PACKAGE_COMPOSERS.resolve(instance.composer_id)(
        instance, appearance, annotation, bounds, NOMINAL_PACKAGE_PROFILE
    )


def runs(plan) -> list[text_run_t]:
    return [item for item in plan.primitives if isinstance(item, text_run_t)]


def lead_lines(plan) -> list[list[rectangle_t]]:
    """Lead rectangles grouped by centre line, bottom to top (shoulder+tip)."""
    groups: dict[float, list[rectangle_t]] = {}
    for item in plan.primitives:
        if isinstance(item, rectangle_t) and item.fill == fill_t(SILVER):
            y = round(item.bounds.bottom + item.bounds.height / 2.0, 6)
            groups.setdefault(y, []).append(item)
    return [sorted(groups[y], key=lambda r: r.bounds.left) for y in sorted(groups)]


def centre_of(run: text_run_t) -> tuple[float, float]:
    return (
        run.bounds.left + run.bounds.width / 2.0,
        run.bounds.bottom + run.bounds.height / 2.0,
    )


# -- horizontal inline packages ----------------------------------------------

INLINE = [
    "TO-226-AA",
    "TO-225-AA",
    "TO-220-AB",
    "TO-247",
    "TO-264",
    "TO-218-AA",
    "TO-243-AA",
]


@pytest.mark.parametrize("package_id", INLINE)
def test_inline_packages_are_horizontal_with_terminal_one_lowest(package_id):
    instance = resolved(package_id)
    names = ["P1", "P2", "P3"][: len(instance.topology.terminals)]
    plan = compose(
        instance, body_lead_appearance_t(BLACK, SILVER), captions_for(instance, names)
    )
    lines = lead_lines(plan)
    assert len(lines) == len(names)
    leads = [line[-1] for line in lines]
    # Leads run horizontally (wider than tall) and share one right-hand end.
    assert all(item.bounds.width > item.bounds.height for item in leads)
    assert len({round(item.bounds.right, 6) for item in leads}) == 1
    # Where the package defines a shoulder, it is wider than the tip.
    for line in lines:
        if len(line) == 2:
            shoulder, tip = line
            assert shoulder.bounds.height > tip.bounds.height
            assert isclose(shoulder.bounds.right, tip.bounds.left)
    # Captions: one column right of the lead ends, terminal 1 lowest.
    captions = runs(plan)
    assert [item.text for item in sorted(captions, key=lambda r: r.bounds.bottom)] == (
        names
    )
    lead_end = leads[0].bounds.right
    assert all(item.bounds.left > lead_end for item in captions)
    # No leaders: the only lines would be leader strokes.
    assert not [item for item in plan.primitives if isinstance(item, line_t)]


@pytest.mark.parametrize("package_id", INLINE)
def test_inline_centre_caption_stays_on_the_centre_lead(package_id):
    instance = resolved(package_id)
    if len(instance.topology.terminals) != 3:
        pytest.skip("two-lead variant")
    plan = compose(
        instance,
        body_lead_appearance_t(BLACK, SILVER),
        captions_for(instance, ["E", "B", "C"]),
    )
    leads = [line[-1] for line in lead_lines(plan)]
    centre_lead_y = leads[1].bounds.bottom + leads[1].bounds.height / 2.0
    ordered = sorted(runs(plan), key=lambda r: r.bounds.bottom)
    assert isclose(centre_of(ordered[1])[1], centre_lead_y, abs_tol=1e-9)
    # Outer captions are symmetric about the centre caption.
    below = centre_of(ordered[1])[1] - centre_of(ordered[0])[1]
    above = centre_of(ordered[2])[1] - centre_of(ordered[1])[1]
    assert isclose(below, above, abs_tol=1e-9)


def test_caption_centres_stay_on_leads_when_clear_and_spread_symmetrically():
    # Clear pitch: unchanged.
    assert caption_centres((0.0, 10.0, 20.0), (3.0, 3.0, 3.0), 10.0) == (
        0.0,
        10.0,
        20.0,
    )
    # Tight pitch: spread just enough, centre fixed, symmetric.
    spread = caption_centres((9.0, 10.0, 11.0), (3.0, 3.0, 3.0), 10.0)
    assert spread[1] == 10.0
    assert isclose(spread[1] - spread[0], spread[2] - spread[1])
    assert spread[1] - spread[0] >= 3.0 + 0.5 - 1e-9


def test_to220ac_keeps_two_outer_leads_centred_about_the_hole():
    instance = resolved("TO-220-AC")
    plan = compose(
        instance,
        body_lead_appearance_t(BLACK, SILVER),
        captions_for(instance, ["K", "A"]),
    )
    lines = lead_lines(plan)
    assert len(lines) == 2
    assert lines[0][-1].bounds.right == pytest.approx(lines[1][-1].bounds.right)
    assert len(runs(plan)) == 2
    tab_hole = next(item for item in plan.primitives if isinstance(item, circle_t))
    lead_centres = [
        line[0].bounds.bottom + line[0].bounds.height / 2.0 for line in lines
    ]
    assert isclose(
        sum(lead_centres) / 2.0,
        tab_hole.centre.y,
        abs_tol=1e-6,
    )


def test_package_dimension_corrections_follow_manufacturer_outlines():
    from decimal import Decimal as D

    to247 = resolved("TO-247").geometry
    assert (to247.body_width_mm, to247.body_height_mm) == (D("15.9"), D("20.9"))
    assert to247.lead_pitch_mm == D("5.44")
    to264 = resolved("TO-264").geometry
    assert (to264.lead_pitch_mm, to264.hole_diameter_mm) == (D("5.45"), D("3.3"))
    to218 = resolved("TO-218-AA").geometry
    assert to218.lead_pitch_mm == D("5.45")
    assert to218.body_length_mm + to218.tab_length_mm <= D("20.35")
    assert resolved("TO-243-AA").geometry.body_height_mm == D("2.5")
    assert resolved("TO-225-AA").geometry.lead_pitch_mm == D("2.28")
    to220 = resolved("TO-220-AB").geometry
    assert (to220.hole_diameter_mm, to220.hole_offset_mm) == (D("3.8"), D("2.8"))


def test_to220_hole_sits_at_its_offset_from_the_tab_top():
    instance = resolved("TO-220-AB")
    plan = compose(
        instance,
        body_lead_appearance_t(BLACK, SILVER),
        captions_for(instance, ["B", "C", "E"]),
        rect_t(0, 0, 80, 40),
    )
    tab = next(
        item
        for item in plan.primitives
        if isinstance(item, rectangle_t) and item.fill.colour.red == 0.82
    )
    hole = next(item for item in plan.primitives if isinstance(item, circle_t))
    scale = tab.bounds.width / 6.5
    assert isclose(hole.centre.x - tab.bounds.left, 2.8 * scale, rel_tol=1e-6)


# -- metal cans ---------------------------------------------------------------


def test_to204_uses_flange_outline_sealed_pins_and_radial_captions():
    instance = resolved("TO-204-AA")
    names = {"1": "B", "2": "E", "case": "C"}
    annotation = package_annotation_t(
        tuple(
            terminal_caption_t(item.terminal_id, text(names[item.terminal_id.value]))
            for item in instance.topology.terminals
        )
    )
    plan = compose(
        instance,
        body_lead_appearance_t(SILVER, SILVER),
        annotation,
        rect_t(0, 0, 60, 40),
    )
    outline = plan.primitives[0]
    assert isinstance(outline, path_t) and outline.fill == fill_t(CAN_FILL)
    seals = [
        item
        for item in plan.primitives
        if isinstance(item, circle_t)
        and item.stroke is not None
        and item.stroke.colour == TO204_SEAL
    ]
    assert len(seals) == 2
    centre_x = sum(p.x for p in _points(outline)) / len(_points(outline))
    for seal in seals:
        caption = min(
            runs(plan),
            key=lambda r: hypot(
                centre_of(r)[0] - seal.centre.x, centre_of(r)[1] - seal.centre.y
            ),
        )
        assert caption.text in {"B", "E"}
        # Radially outward on the pin's own bearing.
        cx, cy = centre_of(caption)
        pin_bearing = atan2(seal.centre.y - 20.0, seal.centre.x - centre_x)
        cap_bearing = atan2(cy - 20.0, cx - centre_x)
        assert abs(degrees(pin_bearing - cap_bearing)) < 15.0


def _points(path: path_t):
    return [item.point for item in path.commands if hasattr(item, "point")]


# -- SMD diode ----------------------------------------------------------------


def test_smd_diode_stripe_is_inside_the_body_at_the_cathode_end():
    instance = resolved("DO-214-AC")
    cathode = instance.topology.terminals[1].terminal_id
    plan = compose(
        instance,
        body_termination_appearance_t(BLACK, SILVER, colour_t(0.2, 0.2, 0.2)),
        package_annotation_t(
            polarity_band=polarity_band_t(cathode, colour_t(0.6, 0.6, 0.6))
        ),
    )
    body = next(
        item
        for item in plan.primitives
        if isinstance(item, rectangle_t) and item.stroke is not None
    )
    stripe = plan.primitives[-1]
    assert isinstance(stripe, rectangle_t)
    assert isclose(stripe.bounds.right, body.bounds.right)
    assert stripe.bounds.left > body.bounds.left
    assert isclose(stripe.bounds.width, body.bounds.width * 0.15)


# -- dipped ceramics -----------------------------------------------------------


@pytest.mark.parametrize("package_id", ["CAP-DISC", "CAP-BEAD"])
def test_dipped_ceramics_have_formed_leads_rim_and_sleeves(package_id):
    instance = resolved(package_id)
    plan = compose(
        instance, body_lead_appearance_t(TAN, SILVER, INK), package_annotation_t()
    )
    leads = [
        item
        for item in plan.primitives
        if isinstance(item, path_t)
        and item.stroke is not None
        and item.stroke.colour == LEAD_COLOUR
    ]
    assert len(leads) == 2
    for lead in leads:
        exit_point, bend, foot = _points(lead)
        # 45-degree form, then straight down.
        assert isclose(abs(bend.x - exit_point.x), abs(bend.y - exit_point.y))
        assert isclose(bend.x, foot.x) and foot.y < bend.y
    sleeves = [
        item
        for item in plan.primitives
        if isinstance(item, line_t) and item.stroke.colour == INK
    ]
    assert len(sleeves) == 2
    body = plan.primitives[-1]
    assert isinstance(body, (circle_t, rounded_rectangle_t))
    assert body.stroke is not None and body.stroke.colour == INK
    if package_id == "CAP-BEAD":
        assert isinstance(body, rounded_rectangle_t)
        assert body.bounds.width > body.bounds.height


def test_dipped_composer_fits_body_markings_without_resizing_the_disc():
    instance = resolved("CAP-DISC")
    appearance = body_lead_appearance_t(TAN, SILVER, INK)
    marked = compose(
        instance,
        appearance,
        package_annotation_t(body_marking=text("104", 4.0)),
        rect_t(0, 0, 40, 40),
    )
    disc = next(item for item in marked.primitives if isinstance(item, circle_t))
    (run,) = runs(marked)
    assert hypot(
        centre_of(run)[0] - disc.centre.x, centre_of(run)[1] - disc.centre.y
    ) < (1e-6)
    assert run.style.font_size >= MIN_BODY_MARKING_SIZE
    # A long marking that would shrink below the legible minimum moves below.
    crowded = compose(
        instance,
        appearance,
        package_annotation_t(body_marking=text("1000pF/50V", 5.0)),
        rect_t(0, 0, 40, 40),
    )
    assert (
        next(item for item in crowded.primitives if isinstance(item, circle_t)) == disc
    )
    (run,) = runs(crowded)
    assert run.style.font_size < MIN_BODY_MARKING_SIZE


def test_package_profile_is_the_approved_legacy_scale():
    assert NOMINAL_PACKAGE_PROFILE.nominal_points_per_mm == Decimal("2.0")
    assert NOMINAL_PACKAGE_PROFILE.maximum_fit_scale == Decimal("1")


# -- TO-205-AD / TO-206-AA underside geometry (owner decision, WP-04d) -------


@pytest.mark.parametrize(
    ("package_id", "lead_circle_mm", "body_mm"),
    [("TO-205-AD", 5.08, 9.4), ("TO-206-AA", 2.54, 5.8)],
)
def test_round_can_leads_follow_the_jedec_underside_arrangement(
    package_id, lead_circle_mm, body_mm
):
    instance = resolved(package_id)
    plan = compose(
        instance,
        round_can_appearance_t(SILVER, SILVER, SILVER),
        captions_for(instance, ["1", "2", "3"]),
        rect_t(0, 0, 60, 60),
    )
    body = next(
        item
        for item in plan.primitives
        if isinstance(item, circle_t) and item.fill == fill_t(CAN_FILL)
    )
    cores = [
        item
        for item in plan.primitives
        if isinstance(item, circle_t) and item.fill == fill_t(PIN_CORE)
    ]
    assert len(cores) == 3
    scale = body.radius * 2.0 / body_mm
    # Pin 1 left (180), pin 2 above centre (90), pin 3 right (0 degrees).
    for core, angle in zip(cores, (180.0, 90.0, 0.0), strict=True):
        bearing = degrees(
            atan2(core.centre.y - body.centre.y, core.centre.x - body.centre.x)
        )
        assert isclose(bearing % 360.0, angle % 360.0, abs_tol=1e-6)
        distance = hypot(core.centre.x - body.centre.x, core.centre.y - body.centre.y)
        assert isclose(distance, lead_circle_mm / 2.0 * scale, rel_tol=1e-9)
    # Pins 1 and 3 span the lead-circle diameter.
    assert isclose(
        cores[2].centre.x - cores[0].centre.x, lead_circle_mm * scale, rel_tol=1e-9
    )
    # Index tab at lower-left, 225 degrees.
    tab = plan.primitives[0]
    assert isinstance(tab, path_t)
    points = _points(tab)
    tx = sum(p.x for p in points) / len(points)
    ty = sum(p.y for p in points) / len(points)
    tab_bearing = degrees(atan2(ty - body.centre.y, tx - body.centre.x)) % 360.0
    assert isclose(tab_bearing, 225.0, abs_tol=1e-6)
    # Captions sit radially outside their own pins, in terminal order.
    for run, core in zip(runs(plan), cores, strict=True):
        cx, cy = centre_of(run)
        assert isclose(
            degrees(atan2(cy - body.centre.y, cx - body.centre.x)) % 360.0,
            degrees(atan2(core.centre.y - body.centre.y, core.centre.x - body.centre.x))
            % 360.0,
            abs_tol=1e-6,
        )


def test_2n3053_terminal_functions_follow_their_physical_pins():
    from src.config.config_loader import load_job_config
    from src.families.transistor.handler import TRANSISTOR_FAMILY
    from src.planning.text_metrics import reportlab_font_metrics_t

    label = next(
        item
        for item in load_job_config("config/fixtures/transistors.json").labels
        if item is not None and item.part_number == "2N3053"
    )
    functions = {item.terminal: item.function.upper() for item in label.pinout}
    plan = TRANSISTOR_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 40, 60), "Helvetica", reportlab_font_metrics_t()
    )[-1]
    body = next(
        item
        for item in plan.primitives
        if isinstance(item, circle_t) and item.fill == fill_t(CAN_FILL)
    )
    by_text = {run.text: centre_of(run) for run in runs(plan)}
    # Pins 1, 2 and 3 stand left, above and right; turned a quarter to agree
    # with the symbol they are below, left and above.
    below, left, above = (functions[key] for key in ("1", "2", "3"))
    assert (below, left, above) == ("E", "B", "C")
    assert by_text[below][1] < body.centre.y - body.radius * 0.5
    assert by_text[left][0] < body.centre.x - body.radius * 0.5
    assert by_text[above][1] > body.centre.y + body.radius * 0.5


def test_calculated_code_has_distinct_ink_on_the_body():
    instance = resolved("CAP-DISC")
    plan = compose(
        instance,
        body_lead_appearance_t(TAN, SILVER, INK),
        package_annotation_t(
            body_marking=text("1000pF/50V", 5.0), calculated_body_marking=True
        ),
        rect_t(0, 0, 40, 30),
    )
    (marking,) = runs(plan)
    assert marking.text == "1000pF/50V"
    assert marking.style.fill.colour == colour_t(0.25, 0.25, 0.25)


def test_calculated_marking_requires_marking_text():
    with pytest.raises(ValueError):
        package_annotation_t(calculated_body_marking=True)


# -- shared physical materials (WP-04d refinement) ---------------------------


def test_axial_diode_leads_are_metallic_tin_not_black():
    from src.config.config_loader import load_job_config
    from src.families.diode.handler import DIODE_FAMILY
    from src.packages.materials import TIN_LEAD
    from src.planning.text_metrics import reportlab_font_metrics_t

    label = next(
        item
        for item in load_job_config("config/fixtures/diodes.json").labels
        if item is not None and item.part_number == "1N4007"
    )
    package = DIODE_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 40, 50), "Helvetica", reportlab_font_metrics_t()
    )[-1]
    leads = [item for item in package.primitives if isinstance(item, line_t)]
    assert leads
    assert all(item.stroke.colour == TIN_LEAD for item in leads)
    assert all(item.stroke.width >= 0.7 for item in leads)


def test_shared_lead_material_is_the_recovered_legacy_grey():
    from src.packages.materials import TIN_LEAD

    assert (TIN_LEAD.red, TIN_LEAD.green, TIN_LEAD.blue) == (0.75, 0.75, 0.75)


# -- LED side view -------------------------------------------------------------


def _led_plan(pinout, *, water_clear=False):
    from src.packages.annotations import round_lens_appearance_t

    instance = resolved("5MM ROUND T/H")
    annotation = (
        package_annotation_t() if pinout is None else captions_for(instance, pinout)
    )
    if pinout is not None:
        # The diode handler names the cathode terminal through the band.
        cathode = instance.topology.terminals[pinout.index("K")].terminal_id
        annotation = replace(
            annotation,
            polarity_band=polarity_band_t(cathode, colour_t(0.6, 0.6, 0.6)),
        )
    return compose(
        instance,
        round_lens_appearance_t(
            colour_t(0.9, 0.1, 0.1), SILVER, water_clear=water_clear
        ),
        annotation,
        rect_t(0, 0, 40, 20),
    )


def test_led_side_view_shows_a_longer_anode_only_when_the_pinout_is_known():
    known = lead_lines(_led_plan(["K", "A"]))
    assert len(known) == 2
    cathode, anode = known[0][-1], known[1][-1]
    assert anode.bounds.width > cathode.bounds.width
    missing = _led_plan(None)
    unknown = lead_lines(missing)
    assert unknown[0][-1].bounds.width == unknown[1][-1].bounds.width
    assert [run.text for run in runs(_led_plan(["K", "A"]))] == ["K", "A"]
    assert not runs(missing)


def test_led_lens_has_a_dome_and_wider_flange_left_of_the_leads():
    plan = _led_plan(None)
    lens = next(
        item for item in plan.primitives if isinstance(item, path_t) and item.fill
    )
    lead = lead_lines(plan)[0][-1]
    assert max(p.x for p in _points(lens)) <= lead.bounds.left + 1e-6
    points = _points(lens)
    top = max(p.y for p in points)
    assert len([p for p in points if p.y == top]) == 2
    assert len({p.y for p in points if p.x < points[1].x}) > 10
    clear = next(
        item
        for item in _led_plan(None, water_clear=True).primitives
        if isinstance(item, path_t)
    )
    assert clear.fill.colour.alpha < lens.fill.colour.alpha


def test_led_anvil_faces_inward_for_either_pin_order():
    lower, upper = (_led_plan(pinout) for pinout in (["K", "A"], ["A", "K"]))
    lower_flag, upper_flag = (
        next(
            item
            for item in plan.primitives
            if isinstance(item, path_t) and item.fill == fill_t(LED_ANVIL)
        )
        for plan in (lower, upper)
    )
    lower_lens, upper_lens = (
        next(
            item for item in plan.primitives if isinstance(item, path_t) and item.stroke
        )
        for plan in (lower, upper)
    )
    # The lens axis runs through the dome apex; the flange flat makes the
    # outline's bounding box asymmetric about it.
    apex = min(_points(lower_lens), key=lambda p: p.x)
    vertical_sum = 2.0 * apex.y
    assert [p.y for p in _points(upper_flag)] == pytest.approx(
        [vertical_sum - p.y for p in _points(lower_flag)]
    )
    # The whole outline, flat included, mirrors with the pin order.
    assert sorted((round(p.x, 6), round(p.y, 6)) for p in _points(upper_lens)) == (
        sorted(
            (round(p.x, 6), round(vertical_sum - p.y, 6)) for p in _points(lower_lens)
        )
    )
