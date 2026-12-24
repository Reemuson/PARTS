"""Signature features of the non-transistor package illustrations (PARTS 0.6.0)."""

from dataclasses import replace
from decimal import Decimal
from typing import Any

import pytest

from src.api import analyze_label
from src.artwork import render_package
from src.drawing.primitives import (
    clip_group_t,
    path_t,
    primitive_bounds,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
    validate_primitive_bounds,
)
from src.families.resistor import composer as resistor_composer
from src.families.resistor.handler import _LONGEST_CHIP_OUTLINE_MM
from src.families.resistor.models import resistor_colour_t
from src.packages.annotations import body_lead_appearance_t, package_annotation_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE as CATALOGUE
from src.packages.composers.capacitor_bodies import compose_box, compose_radial_can
from src.packages.helpers.annotations import CAPTION_GAP
from src.packages.materials import EPOXY, TIN_LEAD
from src.packages.models import (
    axial_cylindrical_geometry_t,
    box_geometry_t,
    radial_can_geometry_t,
)
from src.packages.reference_artwork import reference_package_label
from src.packages.resolution import decode_package_reference, resolve_package_reference
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import rect_t
from src.planning.models import package_primitive_plan_t

LAYOUTS = ("AVERY_L7144", "AVERY_L7157", "AVERY_5260", "EJ_RANGE_24")
AXIAL_DIODES = ("DO-201-AA", "DO-201-AD", "DO-204-AH", "DO-204-AL", "R-6", "T-18")
CHIPS = (
    "01005",
    "0201",
    "0402",
    "0603",
    "0805",
    "1206",
    "1210",
    "1812",
    "2010",
    "2512",
)
ORDERS = ({"1": "A", "2": "K"}, {"1": "K", "2": "A"})


def _plan(package_id: str, layout: str = "AVERY_L7144", **extra: Any):
    """Return the package primitives of one label, clip groups flattened."""
    label = reference_package_label(CATALOGUE.definition(package_id))
    label.update(extra)
    analysis = analyze_label(label, layout=layout)
    assert analysis.plan is not None, analysis.report.to_dict()
    plans = [
        item
        for item in analysis.plan.illustrations
        if isinstance(item, package_primitive_plan_t)
    ]
    return tuple(_flatten(p for plan in plans for p in plan.primitives))


def _flatten(primitives):
    for item in primitives:
        if isinstance(item, clip_group_t):
            yield from _flatten(item.primitives)
        else:
            yield item


def _filled(primitives, kind=rectangle_t):
    return [item for item in primitives if isinstance(item, kind) and item.fill]


def _colour(item) -> tuple[float, float, float]:
    colour = item.fill.colour
    return round(colour.red, 2), round(colour.green, 2), round(colour.blue, 2)


def _leads(primitives):
    return [item for item in _filled(primitives) if item.fill.colour == TIN_LEAD]


def _centre_x(item) -> float:
    box = primitive_bounds(item)
    return box.left + box.width / 2.0


def _middle(primitives) -> float:
    boxes = [primitive_bounds(item) for item in primitives]
    return (min(b.left for b in boxes) + max(b.right for b in boxes)) / 2.0


# -- Axial diodes -----------------------------------------------------------


@pytest.mark.parametrize("package_id", AXIAL_DIODES)
def test_axial_diode_keeps_nominal_scale_and_drawn_lead_diameter(package_id):
    geometry = CATALOGUE.definition(package_id).geometry
    primitives = _plan(package_id)
    body = next(item for item in primitives if type(item).__name__.startswith("linear"))
    scale = body.bounds.height / float(geometry.body_diameter_mm)
    if package_id == "R-6":
        # As tall as the package region, which limits it just under nominal.
        assert 1.75 < scale <= 2.0
    else:
        assert scale == pytest.approx(2.0, rel=1e-3)
    lead = next(item for item in primitives if type(item).__name__ == "line_t")
    expected = max(0.7, float(geometry.lead_diameter_mm or 0) * scale)
    assert lead.stroke.width == pytest.approx(expected)


def test_axial_diode_has_rounded_ends_and_an_inboard_cathode_band():
    for pinout, side in zip(ORDERS, (1, -1), strict=True):
        label = reference_package_label(CATALOGUE.definition("DO-204-AH"))
        label["pinout"] = pinout
        plan = analyze_label(label).plan
        group = next(
            item
            for item in plan.illustrations[-1].primitives
            if isinstance(item, clip_group_t)
        )
        # Rounded shoulders, unlike the nearly square epoxy mouldings.
        assert 0.25 <= group.clip.radius / group.clip.bounds.height <= 0.4
        band = _filled(group.primitives)[0].bounds
        body = group.clip.bounds
        assert band.left > body.left and band.right < body.right
        centre = band.left + band.width / 2.0
        assert (centre - body.left - body.width / 2.0) * side > 0


def test_bidirectional_axial_part_has_no_band():
    primitives = _plan(
        "DO-204-AL",
        subtype="tvs",
        spec={"stand_off_voltage": "12 V", "directionality": "bidirectional"},
    )
    assert not _filled(primitives)


def test_axial_catalogue_records_name_their_source():
    for package_id in AXIAL_DIODES:
        definition = CATALOGUE.definition(package_id)
        assert definition.geometry.lead_diameter_mm is not None
        assert "not recorded" not in definition.physical_defaults.provenance


# -- LED --------------------------------------------------------------------


def _lens(primitives) -> path_t:
    return next(item for item in primitives if isinstance(item, path_t) and item.stroke)


def _flange(primitives) -> tuple[float, float]:
    """Flange reach above and below the lens axis."""
    points = [c.point for c in _lens(primitives).commands if hasattr(c, "point")]
    axis = min(points, key=lambda p: p.x).y
    return max(p.y for p in points) - axis, axis - min(p.y for p in points)


def test_led_without_assignment_is_symmetric():
    primitives = _plan("5MM ROUND T/H")
    above, below = _flange(primitives)
    assert above == pytest.approx(below)
    assert len({round(item.bounds.width, 6) for item in _leads(primitives)}) == 1


@pytest.mark.parametrize(("pinout", "cathode"), [(ORDERS[0], "2"), (ORDERS[1], "1")])
def test_led_flat_and_short_lead_are_on_the_cathode_side(pinout, cathode):
    primitives = _plan("5MM ROUND T/H", pinout=pinout)
    above, below = _flange(primitives)
    # Terminal 1 is lowest.
    cathode_below = cathode == "1"
    assert (below < above) == cathode_below
    lower, upper = sorted(_leads(primitives), key=lambda item: item.bounds.bottom)
    assert (lower.bounds.width < upper.bounds.width) == cathode_below


@pytest.mark.parametrize("lens", ["waterclear", "Water clear", "water-clear", "CLEAR"])
def test_led_clear_lens_names_draw_alike(lens):
    def draw(name: str):
        return _plan("5MM ROUND T/H", spec={"wavelength": "520 nm", "lens": name})

    assert draw(lens) == draw("waterclear")
    assert draw(lens) != draw("diffused")


# -- BPW34 ------------------------------------------------------------------


def test_bpw34_shows_die_and_two_side_leads_without_a_polarity_cue():
    primitives = _plan("BPW34")
    rectangles = _filled(primitives)
    assert len(rectangles) == 3  # two leads and the die
    body = next(i for i in primitives if isinstance(i, rounded_rectangle_t))
    lower, upper = sorted(_leads(primitives), key=lambda item: item.bounds.left)
    assert lower.bounds.left < body.bounds.left < body.bounds.right
    assert upper.bounds.right > body.bounds.right


@pytest.mark.parametrize(("pinout", "side"), [(ORDERS[0], 1), (ORDERS[1], -1)])
def test_bpw34_mark_is_beside_the_cathode_lead(pinout, side):
    plain = _filled(_plan("BPW34"))
    marked = _plan("BPW34", pinout=pinout)
    assert len(_filled(marked)) == len(plain) + 1
    body = next(i for i in marked if isinstance(i, rounded_rectangle_t)).bounds
    mark = _filled(marked)[-1]
    assert (_centre_x(mark) - body.left - body.width / 2.0) * side > 0


# -- Capacitors -------------------------------------------------------------


@pytest.mark.parametrize("pinout", [{"1": "+", "2": "-"}, {"1": "-", "2": "+"}])
def test_radial_can_has_top_crimp_and_a_shorter_negative_lead(pinout):
    primitives = _plan("CAP-RADIAL", pinout=pinout)
    body, cap = [i for i in primitives if isinstance(i, rounded_rectangle_t)]
    assert cap.bounds.top == pytest.approx(body.bounds.top)
    leads = sorted(_leads(primitives), key=lambda item: item.bounds.left)
    negative = 0 if pinout["1"] == "-" else 1
    assert leads[negative].bounds.height < leads[1 - negative].bounds.height


@pytest.mark.parametrize("pinout", [{"1": "+", "2": "-"}, {"1": "-", "2": "+"}])
def test_axial_electrolytic_groove_is_at_the_positive_end(pinout):
    primitives = _plan("CAP-AXIAL", pinout=pinout)
    shadows = [i for i in _filled(primitives) if i.fill.colour.alpha < 1.0]
    assert len(shadows) == 2
    side = -1 if pinout["1"] == "+" else 1
    assert (_centre_x(shadows[0]) - _middle(primitives)) * side > 0


def test_unpolarised_axial_capacitor_has_no_groove_or_stripe():
    assert not _filled(
        _plan("CAP-AXIAL", subtype="film", spec={"capacitance": "100 nF"})
    )


@pytest.mark.parametrize("subtype", ["electrolytic", "tantalum"])
@pytest.mark.parametrize("pinout", [{"1": "+", "2": "-"}, {"1": "-", "2": "+"}])
def test_radial_can_captions_share_one_row_below_the_longer_lead(pinout, subtype):
    primitives = _plan("CAP-RADIAL", subtype=subtype, pinout=pinout)
    negative = 0 if pinout["1"] == "-" else 1
    leads = sorted(_leads(primitives), key=lambda item: item.bounds.left)
    captions = sorted(
        (
            item
            for item in primitives
            if isinstance(item, text_run_t) and item.text in {"+", "-", "\u2212"}
        ),
        key=lambda item: item.bounds.left,
    )
    assert [item.text == "+" for item in captions] == [negative != 0, negative != 1]
    assert leads[negative].bounds.height < leads[1 - negative].bounds.height
    # The pitch is tight, so the pair fans evenly about its leads.
    assert sum(map(_centre_x, captions)) == pytest.approx(sum(map(_centre_x, leads)))
    assert captions[1].bounds.left - captions[0].bounds.right >= CAPTION_GAP - 1e-9
    for caption in captions:
        assert leads[1 - negative].bounds.bottom - caption.bounds.top == pytest.approx(
            CAPTION_GAP
        )


@pytest.mark.parametrize(
    ("composer", "package_id", "width_field"),
    [
        (compose_box, "CAP-BOX", "body_length_mm"),
        (compose_radial_can, "CAP-RADIAL", "body_diameter_mm"),
    ],
)
@pytest.mark.parametrize(
    ("diameter_mm", "limit"), [("0.05", "minimum"), ("0.5", None), ("4", "pitch")]
)
def test_box_and_can_leads_follow_the_catalogue_diameter(
    composer, package_id, width_field, diameter_mm, limit
):
    instance = resolve_package_reference(
        decode_package_reference({"id": package_id}, CATALOGUE), CATALOGUE
    )
    assert isinstance(instance.geometry, (box_geometry_t, radial_can_geometry_t))
    geometry = replace(instance.geometry, lead_diameter_mm=Decimal(diameter_mm))
    primitives = composer(
        replace(instance, geometry=geometry),
        body_lead_appearance_t(EPOXY, TIN_LEAD),
        package_annotation_t(),
        rect_t(0.0, 0.0, 120.0, 60.0),
        package_visual_profile_t("lead-width-test", Decimal("4.5"), Decimal("1")),
    ).primitives
    body = next(i for i in primitives if isinstance(i, rounded_rectangle_t))
    scale = body.bounds.width / float(getattr(geometry, width_field))
    drawn = float(diameter_mm) * scale
    pitch_limit = float(geometry.lead_pitch_mm) * scale * 0.6
    expected = {"minimum": 0.6, None: drawn, "pitch": pitch_limit}[limit]
    assert expected == pytest.approx(min(max(0.6, drawn), pitch_limit))
    for lead in _leads(primitives):
        assert lead.bounds.width == pytest.approx(expected)


@pytest.mark.parametrize("layout", LAYOUTS)
def test_bead_legs_lengthen_without_changing_pitch(layout):
    primitives = _plan("CAP-BEAD", layout)
    body = next(i for i in primitives if isinstance(i, rounded_rectangle_t))
    paths = [i for i in primitives if isinstance(i, path_t)]
    feet = [path.commands[-1].point for path in paths]
    bends = [path.commands[-2].point for path in paths]
    geometry = CATALOGUE.definition("CAP-BEAD").geometry
    scale = body.bounds.width / float(geometry.body_length_mm)
    assert feet[1].x - feet[0].x == pytest.approx(float(geometry.lead_pitch_mm) * scale)
    assert bends[0].y - feet[0].y >= 0.24 * body.bounds.height - 1e-6


@pytest.mark.parametrize("package_id", [f"EIA-{s}" for s in ("3216-18", "7343-31")])
@pytest.mark.parametrize("pinout", [{"1": "+", "2": "-"}, {"1": "-", "2": "+"}])
def test_tantalum_bevel_and_band_are_at_the_positive_end(package_id, pinout):
    primitives = _plan(package_id, pinout=pinout)
    body = next(i for i in primitives if isinstance(i, path_t))
    points = [c.point for c in body.commands if hasattr(c, "point")]
    left, right = min(p.x for p in points), max(p.x for p in points)
    side = -1 if pinout["1"] == "+" else 1
    bevel_end = left if side < 0 else right
    plain_end = right if side < 0 else left
    assert len({p.y for p in points if p.x == bevel_end}) == 2
    height = max(p.y for p in points) - min(p.y for p in points)
    ends = [p.y for p in points if p.x == bevel_end]
    assert max(ends) - min(ends) < height
    plain = [p.y for p in points if p.x == plain_end]
    assert max(plain) - min(plain) == pytest.approx(height)
    band = next(i for i in _filled(primitives) if _colour(i) == (0.4, 0.22, 0.08))
    assert (_centre_x(band) - (left + right) / 2.0) * side > 0


# -- SMD --------------------------------------------------------------------


@pytest.mark.parametrize("package_id", ["DO-214-AA", "DO-214-AB", "DO-214-AC"])
def test_smd_diode_terminals_are_folded_and_there_is_no_top_facet(package_id):
    primitives = _plan(package_id)
    rectangles = [i for i in primitives if isinstance(i, rectangle_t)]
    body = next(i for i in rectangles if i.stroke)
    inside = [
        i
        for i in rectangles
        if i.bounds.left >= body.bounds.left and i.bounds.right <= body.bounds.right
    ]
    assert len(inside) == 2  # moulding and cathode stripe
    folds = [i for i in _filled(primitives) if _colour(i) == (0.58, 0.58, 0.58)]
    assert len(folds) == 2
    assert folds[0].bounds.right < body.bounds.left
    assert folds[1].bounds.left > body.bounds.right


def test_chip_resistor_has_ceramic_margin_and_outlined_terminations():
    primitives = _plan("0805")
    margins = [i for i in _filled(primitives) if _colour(i) == (0.8, 0.79, 0.76)]
    assert len(margins) == 2
    assert len([i for i in primitives if isinstance(i, rectangle_t) and i.stroke]) == 2


def test_ceramic_chip_capacitor_has_outlines_and_no_overcoat_margin():
    primitives = _plan(
        "0805", kind="capacitor", subtype="ceramic", spec={"capacitance": "100 nF"}
    )
    assert not [i for i in _filled(primitives) if _colour(i) == (0.8, 0.79, 0.76)]
    assert len([i for i in primitives if isinstance(i, rectangle_t) and i.stroke]) == 2


@pytest.mark.parametrize("layout", LAYOUTS)
def test_longer_chips_draw_longer(layout):
    def drawn(package_id: str) -> float:
        first, second = [
            i for i in _plan(package_id, layout) if isinstance(i, rectangle_t)
        ][:2]
        return second.bounds.right - first.bounds.left

    lengths = [drawn(package_id) for package_id in CHIPS]
    assert all(b >= a - 1e-6 for a, b in zip(lengths, lengths[1:], strict=False)), (
        lengths
    )
    assert drawn("2512") > drawn("2010") + 1.0


def test_longest_chip_constant_matches_the_catalogue():
    outlines = [
        geometry.body_length_mm + 2 * geometry.pad_width_mm
        for geometry in (CATALOGUE.definition(item).geometry for item in CHIPS)
    ]
    assert max(outlines) == _LONGEST_CHIP_OUTLINE_MM


# -- Bounds and standalone artwork ------------------------------------------


@pytest.mark.parametrize("layout", LAYOUTS)
def test_polarised_forms_stay_in_bounds_on_every_layout(layout):
    cases = [(p, {"pinout": o}) for p in (*AXIAL_DIODES, "BPW34") for o in ORDERS]
    cases += [("5MM ROUND T/H", {"pinout": o}) for o in ORDERS]
    cases += [(p, {}) for p in ("CAP-RADIAL", "CAP-AXIAL", "CAP-BEAD", "CAP-BOX")]
    for package_id, extra in cases:
        label = reference_package_label(CATALOGUE.definition(package_id)) | extra
        analysis = analyze_label(label, layout=layout)
        assert analysis.plan is not None, (package_id, analysis.report.to_dict())
        for plan in analysis.plan.illustrations:
            validate_primitive_bounds(plan.primitives, analysis.plan.cell)


@pytest.mark.parametrize(
    "package_id", ["MELF-0102", "MELF-0204", "MELF-0207", "RES-AXIAL"]
)
def test_standalone_resistor_artwork_shows_one_body(package_id):
    svg = render_package(package_id).svg
    single = _plan(package_id)
    # Bodies and caps have three stops; a metallic band has four.
    gradients = [i for i in single if type(i).__name__ == "linear_gradient_t"]
    bodies = [i for i in gradients if len(i.stops) == 3]
    is_melf = package_id.startswith("MELF")
    assert len(bodies) == (3 if is_melf else 1)
    assert len(gradients) - len(bodies) == (0 if is_melf else 1)
    assert svg.count("<linearGradient") == len(gradients)


# -- MELF resistor envelope -------------------------------------------------

MELF_RESISTORS = ("MELF-0102", "MELF-0204", "MELF-0207")


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", MELF_RESISTORS)
@pytest.mark.parametrize(
    "spec",
    [
        {"resistance": "4.7 kΩ", "tolerance": "5 %"},
        {"resistance": "4.99 kΩ", "tolerance": "1 %"},
    ],
)
def test_melf_caps_and_bands_fit_the_drawn_envelope(package_id, layout, spec):
    geometry = CATALOGUE.definition(package_id).geometry
    primitives = _plan(package_id, layout, spec=spec)
    gradients = [
        i
        for i in primitives
        if type(i).__name__ == "linear_gradient_t" and len(i.stops) == 3
    ]
    for body, left, right in zip(*[iter(gradients)] * 3, strict=True):
        length = right.bounds.right - left.bounds.left
        scale = length / float(geometry.body_length_mm)
        assert left.bounds.height == pytest.approx(
            float(geometry.body_diameter_mm) * scale
        )
        cap = float(geometry.cap_length_mm or 0) * scale
        assert left.bounds.width == pytest.approx(cap)
        assert right.bounds.width == pytest.approx(cap)
        assert left.bounds.bottom < body.bounds.bottom
        assert left.bounds.top > body.bounds.top
        assert right.bounds.left - left.bounds.right > 0.0
    outlines = sorted(
        (
            (i.bounds.bottom, i.bounds.left, i.bounds.right, i.stroke.width)
            for i in primitives
            if isinstance(i, rectangle_t) and i.stroke
        )
    )
    for bottom, left_edge, right_edge, width in outlines:
        # Colour remains between the two edges of one band.
        assert right_edge - left_edge > 2.0 * width
    for first, second in zip(outlines, outlines[1:], strict=False):
        if first[0] == second[0]:
            assert first[2] < second[1]


def test_melf_cap_lengths_come_from_the_catalogue():
    lengths = [
        str(CATALOGUE.definition(item).geometry.cap_length_mm)
        for item in MELF_RESISTORS
    ]
    assert lengths == ["0.40", "0.75", "1.15"]
    assert str(CATALOGUE.definition("DO-213-AB").geometry.cap_length_mm) == "0.55"


def _contrast(first, second) -> float:
    """WCAG contrast ratio, a proxy for separation in greyscale print."""

    def luminance(colour) -> float:
        linear = [
            value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
            for value in (colour.red, colour.green, colour.blue)
        ]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize(
    ("first", "second"),
    (("BROWN", "GOLD"), ("YELLOW", "GOLD"), ("GREY", "SILVER"), ("WHITE", "SILVER")),
)
def test_easily_confused_band_colours_differ_in_lightness(first, second):
    colours = resistor_composer.COLOURS
    pair = (resistor_colour_t[first], resistor_colour_t[second])
    assert _contrast(*(colours[item] for item in pair)) > 1.8


@pytest.mark.parametrize("layout", ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24"))
def test_melf_resistor_sizes_share_one_scale_and_keep_their_cap_ratio(layout):
    scales = []
    for package_id in ("MELF-0102", "MELF-0204", "MELF-0207"):
        geometry = CATALOGUE.definition(package_id).geometry
        assert isinstance(geometry, axial_cylindrical_geometry_t)
        assert geometry.cap_length_mm is not None
        label = {
            "kind": "resistor",
            "subtype": "fixed",
            "package": {"id": package_id},
            "spec": {"resistance": "4.99 kΩ", "tolerance": "1 %"},
        }
        plan = analyze_label(label, layout=layout).plan
        body, left, right = (
            item.bounds
            for item in plan.illustrations[0].primitives
            if type(item).__name__ == "linear_gradient_t"
        )
        length = right.right - left.left
        cap_ratio = float(geometry.cap_length_mm / geometry.body_length_mm)
        assert left.width / length == pytest.approx(cap_ratio)
        assert left.height / length == pytest.approx(
            float(geometry.body_diameter_mm / geometry.body_length_mm)
        )
        assert body.width < length
        scales.append(length / float(geometry.body_length_mm))
    assert max(scales) == pytest.approx(min(scales))


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", AXIAL_DIODES)
def test_wide_terminal_names_fit_beside_an_axial_body(package_id, layout):
    # 0.5.0 drew these, so compatibility mode must.
    primitives = _plan(package_id, layout, pinout={"1": "K1/A2", "2": "CASE"})
    body = next(item for item in primitives if type(item).__name__.startswith("linear"))
    first, second = (item for item in primitives if isinstance(item, text_run_t))
    assert first.bounds.right <= body.bounds.left + 0.05
    assert second.bounds.left >= body.bounds.right - 0.05
