"""Signature features and terminal caption placement (docs/visual-design.md §6)."""

from functools import cache
from math import atan2, degrees, hypot
from pathlib import Path

import pytest

from src.api import analyze_label
from src.drawing.primitives import (
    circle_t,
    line_t,
    path_t,
    rectangle_t,
    text_run_t,
)
from src.drawing.styles import colour_t, fill_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.helpers.metal_can import CAN_FILL, PIN_CORE
from src.packages.materials import EPOXY, HOLE, MOULD_RECESS, TAB_METAL, TIN_LEAD
from src.packages.reference_artwork import reference_package_label
from src.planning.geometry import rect_t
from src.planning.models import package_primitive_plan_t

# Every terminal name the shipped reference labels can print.
NAMES = frozenset({"A", "K", "E", "B", "C", "G", "MT1", "MT2", "+", "\u2212", "-"})
LAYOUTS = ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260")


def _diode(package_id, subtype="rectifier", pinout=("A", "K"), spec=None):
    return {
        "kind": "diode",
        "subtype": subtype,
        "part_number": package_id,
        "package": {"id": package_id},
        "spec": spec or {"reverse_voltage": "100 V"},
        "pinout": {str(index + 1): name for index, name in enumerate(pinout)},
    }


def _label(package_id):
    definition = SHIPPED_PACKAGE_CATALOGUE.definition(package_id)
    reference = reference_package_label(definition)
    if package_id == "BPW34":
        return _diode(package_id, "photodiode")
    if reference["kind"] == "diode" and reference["subtype"] == "led":
        return _diode(
            package_id, "led", spec={"wavelength": "625 nm", "lens": "diffused"}
        )
    if reference["kind"] == "diode" and "pinout" not in reference:
        return _diode(package_id)
    if package_id.startswith("MELF"):
        return _diode(package_id)
    return reference


def _triac(package_id):
    return {
        "kind": "transistor",
        "subtype": "triac",
        "part_number": "BT136",
        "package": {"id": package_id},
        "spec": {"rms_on_state_current": "4 A"},
        "pinout": {"1": "mt1", "2": "mt2", "3": "g"},
    }


@cache
def _plan_of(package_id, layout="AVERY_L7144", triac=False):
    label = _triac(package_id) if triac else _label(package_id)
    result = analyze_label(label, layout=layout)
    assert result.plan is not None, result.report
    plans = [
        item.primitives
        for item in result.plan.illustrations
        if isinstance(item, package_primitive_plan_t)
    ]
    # A family may add a separate marking or reference plan.
    return next(
        (
            plan
            for plan in plans
            if any(isinstance(i, text_run_t) and i.text in NAMES for i in plan)
        ),
        plans[-1],
    )


def _of(primitives, kind, colour=None):
    return [
        item
        for item in primitives
        if isinstance(item, kind)
        and (colour is None or getattr(item, "fill", None) == fill_t(colour))
    ]


def _captions(primitives):
    return [run for run in _of(primitives, text_run_t) if run.text in NAMES]


def _mid(bounds):
    return (
        bounds.left + bounds.width / 2.0,
        bounds.bottom + bounds.height / 2.0,
    )


def _points(path):
    return [item.point for item in path.commands if hasattr(item, "point")]


def _leads(primitives):
    """Horizontal lead tips by ascending centre line."""
    tips: dict[float, rect_t] = {}
    for item in _of(primitives, rectangle_t, TIN_LEAD):
        if item.bounds.width <= item.bounds.height:
            continue
        key = round(_mid(item.bounds)[1], 6)
        if key not in tips or item.bounds.left > tips[key].left:
            tips[key] = item.bounds
    return [tips[key] for key in sorted(tips)]


def _body(primitives, colour=EPOXY):
    """Bounding box of the largest body-coloured shape."""
    boxes = [item.bounds for item in _of(primitives, rectangle_t, colour)]
    for path in _of(primitives, path_t, colour):
        xs = [p.x for p in _points(path)]
        ys = [p.y for p in _points(path)]
        boxes.append(rect_t(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)))
    return max(boxes, key=lambda box: box.width * box.height)


# -- caption to terminal association -----------------------------------------

HORIZONTAL = (
    "TO-226-AA",
    "TO-218-AA",
    "TO-220-AB",
    "TO-220-AC",
    "TO-225-AA",
    "TO-243-AA",
    "TO-247",
    "TO-264",
    "LED-3MM",
    "LED-5MM",
    "LED-8MM",
    "LED-10MM",
    "LED-5MM-FLAT",
    "LED-RECT-2X5",
)
# BPW34 is drawn from the top, with a lead and its caption on each side.
SMD_SIDE = (
    "DO-214-AA",
    "DO-214-AB",
    "DO-214-AC",
    "DO-213-AB",
    "BPW34",
    "PLCC-2-3528",
    "LED-2835",
)
MELF = ("MELF-0102", "MELF-0204", "MELF-0207")
AXIAL = ("DO-201-AA", "DO-201-AD", "DO-204-AH", "DO-204-AL", "R-6", "T-18", "CAP-AXIAL")
TANTALUM = tuple(
    item.package_id.value
    for item in SHIPPED_PACKAGE_CATALOGUE.definitions
    if item.package_id.value.startswith("EIA-")
)
PRESS_PACK = ("DO-200-AA", "DO-200-AB", "DO-200-AC")
BELOW = ("CAP-RADIAL",)


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", HORIZONTAL)
def test_each_caption_is_centred_on_its_lead(package_id, layout):
    primitives = _plan_of(package_id, layout)
    captions = sorted(_captions(primitives), key=lambda run: run.bounds.bottom)
    leads = _leads(primitives)
    assert len(captions) == len(leads) >= 2
    for caption, lead in zip(captions, leads, strict=True):
        assert _mid(caption.bounds)[1] == pytest.approx(_mid(lead)[1], abs=1e-6)
    # One column, one gap beyond the longest lead.
    end = max(lead.right for lead in leads)
    for caption in captions:
        assert caption.bounds.left - end == pytest.approx(0.8)


@pytest.mark.parametrize("package_id", ["TO-226-AA", "TO-220-AB"])
def test_wide_terminal_names_fan_evenly_and_stay_beside_their_leads(package_id):
    primitives = _plan_of(package_id, triac=True)
    captions = sorted(_captions(primitives), key=lambda run: run.bounds.bottom)
    leads = _leads(primitives)
    offsets = [
        _mid(caption.bounds)[1] - _mid(lead)[1]
        for caption, lead in zip(captions, leads, strict=True)
    ]
    assert offsets[1] == pytest.approx(0.0, abs=1e-6)
    assert offsets[0] == pytest.approx(-offsets[2], abs=1e-6)
    assert abs(offsets[0]) < captions[0].bounds.height / 4.0


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", ["SOT-23", "SOT-323"])
def test_sot_captions_are_centred_on_their_pads(package_id, layout):
    primitives = _plan_of(package_id, layout)
    pads = _of(primitives, rectangle_t, TIN_LEAD)
    captions = {run.text: run.bounds for run in _captions(primitives)}
    for name, pad in zip(("E", "B", "C"), pads, strict=True):
        assert _mid(captions[name])[0] == pytest.approx(_mid(pad.bounds)[0])
    assert pads[0].bounds.bottom - captions["E"].top == pytest.approx(0.8)
    assert captions["C"].bottom - pads[2].bounds.top == pytest.approx(0.8)


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", AXIAL)
def test_axial_captions_sit_centred_above_their_leads(package_id, layout):
    primitives = _plan_of(package_id, layout)
    (lead,) = (
        item
        for item in _of(primitives, line_t)
        if item.start.y == item.end.y and item.stroke.colour == TIN_LEAD
    )
    captions = sorted(_captions(primitives), key=lambda run: run.bounds.left)
    assert len(captions) == 2
    # Mid-way along the exposed lead on each side of the body.
    assert _mid(captions[0].bounds)[0] - lead.start.x == pytest.approx(
        lead.end.x - _mid(captions[1].bounds)[0]
    )
    for caption in captions:
        assert caption.bounds.bottom - lead.start.y == pytest.approx(
            lead.stroke.width / 2.0 + 0.8
        )


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", SMD_SIDE + MELF + TANTALUM)
def test_end_captions_are_level_with_their_terminals(package_id, layout):
    primitives = _plan_of(package_id, layout)
    captions = _captions(primitives)
    assert len(captions) == 2
    boxes = [item.bounds for item in primitives if hasattr(item, "bounds")]
    centre = _mid(
        max(
            (box for box in boxes if box not in [run.bounds for run in captions]),
            key=lambda box: box.height,
        )
    )[1]
    for caption in captions:
        assert _mid(caption.bounds)[1] == pytest.approx(centre, abs=1e-6)


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", BELOW)
def test_captions_below_leads_are_centred_about_them(package_id, layout):
    primitives = _plan_of(package_id, layout)
    leads = sorted(
        (item.bounds for item in _of(primitives, rectangle_t, TIN_LEAD)),
        key=lambda box: box.left,
    )[:2]
    captions = sorted(
        _captions(primitives),
        key=lambda run: run.bounds.left,
    )
    offsets = [
        _mid(caption.bounds)[0] - _mid(lead)[0]
        for caption, lead in zip(captions, leads, strict=True)
    ]
    assert offsets[0] == pytest.approx(-offsets[1], abs=1e-6)
    assert abs(offsets[0]) <= captions[0].bounds.width / 2.0
    assert leads[0].bottom - captions[0].bounds.top == pytest.approx(0.8)


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize(
    "package_id",
    [item.package_id.value for item in SHIPPED_PACKAGE_CATALOGUE.definitions],
)
def test_captions_never_collide(package_id, layout):
    # Plan validation has already held every primitive inside its bounds.
    boxes = [run.bounds for run in _captions(_plan_of(package_id, layout))]
    for index, first in enumerate(boxes):
        for second in boxes[index + 1 :]:
            assert (
                first.right <= second.left
                or second.right <= first.left
                or first.top <= second.bottom
                or second.top <= first.bottom
            )


CANS = ("TO-204-AA", "TO-205-AD", "TO-206-AA")


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", CANS)
def test_can_captions_sit_radially_on_their_own_pins(package_id, layout):
    primitives = _plan_of(package_id, layout)
    pins = [item.centre for item in _of(primitives, circle_t, PIN_CORE)]
    # The can body (or flange) is the first large nickel shape.
    body = next(
        item
        for item in primitives
        if isinstance(item, (path_t, circle_t)) and item.fill == fill_t(CAN_FILL)
    )
    if isinstance(body, circle_t):
        middle = (body.centre.x, body.centre.y)
    else:
        points = _points(body)
        middle = tuple(
            (min(values) + max(values)) / 2.0
            for values in ([p.x for p in points], [p.y for p in points])
        )
    captions = [_mid(run.bounds) for run in _captions(primitives)]
    for pin in pins:
        x, y = min(captions, key=lambda c: hypot(c[0] - pin.x, c[1] - pin.y))
        assert degrees(atan2(y - pin.y, x - pin.x)) == pytest.approx(
            degrees(atan2(pin.y - middle[1], pin.x - middle[0])), abs=1.0
        )


def test_every_captioned_package_has_an_offset_test():
    measured = {*HORIZONTAL, *SMD_SIDE, *MELF, *AXIAL, *TANTALUM, *BELOW, *CANS}
    measured |= {"SOT-23", "SOT-323"}
    # Measured in test_package_suitability.py.
    measured |= {"CAP-TANTALUM", *PRESS_PACK}
    captioned = {
        item.package_id.value
        for item in SHIPPED_PACKAGE_CATALOGUE.definitions
        if _captions(_plan_of(item.package_id.value))
    }
    assert captioned == measured


# -- physical order and pitch ------------------------------------------------


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize(
    "package_id", [item for item in HORIZONTAL if not item.startswith("LED-")]
)
def test_drawn_leads_keep_terminal_order_and_pitch(package_id, layout):
    primitives = _plan_of(package_id, layout)
    captions = sorted(_captions(primitives), key=lambda run: run.bounds.bottom)
    names = [run.text for run in captions]
    if package_id == "TO-220-AC":
        assert sorted(names) == ["A", "K"]
    else:
        assert names == ["E", "B", "C"]
    ys = [_mid(lead)[1] for lead in _leads(primitives)]
    gaps = [upper - lower for lower, upper in zip(ys, ys[1:])]
    assert gaps == pytest.approx([gaps[0]] * len(gaps))


# -- signature features ------------------------------------------------------


def test_to92_is_a_flat_face_with_a_narrow_moulded_edge():
    primitives = _plan_of("TO-226-AA")
    face, *bands = _of(primitives, path_t)
    assert face.fill == fill_t(EPOXY)
    xs = [p.x for p in _points(face)]
    ys = [p.y for p in _points(face)]
    width = max(ys) - min(ys)
    assert max(xs) - min(xs) == pytest.approx(width)
    assert len(bands) == 2
    for band in bands:
        band_ys = [p.y for p in _points(band)]
        assert 0.03 < (max(band_ys) - min(band_ys)) / width <= 0.08
        assert EPOXY.red < band.fill.colour.red <= 0.30
    assert not _of(primitives, circle_t)


@pytest.mark.parametrize("package_id", ["TO-220-AB", "TO-220-AC"])
def test_to220_tab_is_the_full_body_width(package_id):
    primitives = _plan_of(package_id)
    (tab,) = _of(primitives, rectangle_t, TAB_METAL)
    assert tab.bounds.height == pytest.approx(_body(primitives).height)


def test_to225_hole_has_three_lugs():
    primitives = _plan_of("TO-225-AA")
    lobes = _of(primitives, circle_t, MOULD_RECESS)
    (hole,) = _of(primitives, circle_t, HOLE)
    assert len(lobes) == 3
    for lobe in lobes:
        assert lobe.radius == pytest.approx(hole.radius * 0.65)


def test_to264_has_large_and_small_divots_at_the_drawing_stations():
    primitives = _plan_of("TO-264")
    body = _body(primitives)
    scale = body.height / 20.0
    divots = []
    for path in _of(primitives, path_t, MOULD_RECESS):
        xs = [p.x for p in _points(path)]
        ys = [p.y for p in _points(path)]
        divots.append(
            (
                ((max(xs) + min(xs)) / 2.0 - body.left) / scale,
                (max(xs) - min(xs)) / scale,
                (max(ys) - min(ys)) / scale,
            )
        )
    assert len(divots) == 4
    expected = [(6.0, 4.35, 3.0)] * 2 + [(15.0, 2.25, 2.0)] * 2
    for drawn, wanted in zip(sorted(divots), expected, strict=True):
        assert drawn == pytest.approx(wanted)
    # Recognisable at print size: the small divot is at least 0.7 pt.
    assert 2.0 * scale >= 0.7


def test_to247_recesses_use_the_print_tone():
    recesses = _of(_plan_of("TO-247"), rectangle_t, MOULD_RECESS)
    assert len(recesses) == 2
    assert MOULD_RECESS == colour_t(0.34, 0.34, 0.34)


def test_to243_has_a_chamfered_tab_wider_centre_lead_and_moulded_border():
    primitives = _plan_of("TO-243-AA")
    (tab,) = _of(primitives, path_t, TAB_METAL)
    assert len(_points(tab)) == 6
    lower, centre, upper = _leads(primitives)
    assert centre.height == pytest.approx(lower.height * 0.5 / 0.42)
    assert upper.height == pytest.approx(lower.height)
    _assert_moulded_border(primitives)


@pytest.mark.parametrize("package_id", ["SOT-23", "SOT-323"])
def test_sot_body_is_two_tone_without_a_pin_one_dot(package_id):
    primitives = _plan_of(package_id)
    _assert_moulded_border(primitives)
    assert not _of(primitives, circle_t)


@pytest.mark.parametrize("package_id", ["SOT-23", "SOT-323"])
def test_sot_leads_touch_the_body(package_id):
    primitives = _plan_of(package_id)
    pads = [item.bounds for item in _of(primitives, rectangle_t, TIN_LEAD)]
    pads.sort(key=lambda pad: pad.bottom)
    body = max(
        (item.bounds for item in _of(primitives, rectangle_t)),
        key=lambda bounds: bounds.width,
    )
    assert [pad.top for pad in pads[:2]] == pytest.approx([body.bottom] * 2)
    assert pads[2].bottom == pytest.approx(body.top)


def _assert_moulded_border(primitives):
    (face,) = _of(primitives, rectangle_t, EPOXY)
    (border,) = (
        item
        for item in _of(primitives, rectangle_t)
        if 0.25 < item.fill.colour.red < 0.35
    )
    inset = face.bounds.left - border.bounds.left
    assert inset > 0.5
    assert border.bounds.right - face.bounds.right == pytest.approx(inset)
    assert border.bounds.top - face.bounds.top == pytest.approx(inset)


@pytest.mark.parametrize(
    ("package_id", "minimum_width_pt"), [("SOT-23", 10.0), ("SOT-323", 7.5)]
)
def test_small_packages_are_enlarged_to_a_readable_size(package_id, minimum_width_pt):
    primitives = _plan_of(package_id)
    border = max(
        _of(primitives, rectangle_t), key=lambda item: item.bounds.width
    ).bounds
    assert border.width >= minimum_width_pt


def test_large_outlines_stay_in_size_order_on_the_reference_label():
    heights = [
        _body(_plan_of(package_id)).height
        for package_id in ("TO-220-AB", "TO-247", "TO-264")
    ]
    assert heights == sorted(heights)


def _row_ids(cell):
    """Expand a grouped table cell such as ``DO-214-AA, AB`` to full IDs.

    A later member is a suffix when it replaces what follows a hyphen in the
    first member; otherwise it is a full ID.
    """
    first, *later = cell.strip().split(", ")
    return [first] + [
        first[: -len(item)] + item
        if len(item) < len(first) and first[-len(item) - 1] == "-"
        else item
        for item in later
    ]


def test_every_catalogue_record_has_a_signature_feature_row():
    text = Path("docs/visual-design.md").read_text(encoding="utf-8")
    table = text.split("**Signature features and source status.**")[1]
    table = table.split("Drawing notes:")[0]
    listed = [
        package_id
        for row in table.splitlines()
        if row.startswith("|") and not row.startswith(("| Record |", "|---"))
        for package_id in _row_ids(row.split("|")[1])
    ]
    catalogue = SHIPPED_PACKAGE_CATALOGUE
    names = [item.package_id.value for item in catalogue.definitions]
    names += [item.package_id.value for item in catalogue.text_only_records]
    assert sorted(listed) == sorted(names)
