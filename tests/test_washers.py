"""WP-05d.3 plain washers: resolution, validation, presentation and drawing."""

from __future__ import annotations

from dataclasses import replace

from typing import Any

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.families.fastener.models import fastener_label_t
from src.core.errors import config_error_t
from src.core.fonts import load_font_family
from src.drawing.primitives import circle_t, path_t, primitive_bounds, text_run_t
from src.drawing.replay import render_pdf
from src.families.fastener.presentation import present_fastener
from src.mechanical.appearance import OPEN_BORE, UNSPECIFIED, ZINC_PLATED
from src.mechanical.forms import FORMS, washer_edge_t, washer_form_t, washer_series_t
from src.mechanical.properties import finish_t
from src.mechanical.resolution import provenance_t
from src.mechanical.side_profile import (
    DATUM_CLEARANCE,
    NOMINAL_SCALE,
    SCALE_STEP_PERCENT,
)
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.standards import PRODUCT_STANDARDS, resolve_standard
from src.mechanical.washer_drawing import compose_washer
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t
from tools.generate_review_galleries import washer_comparison_job

WASHERS = {
    "plain_washer": "ISO 7089",
    "chamfered_plain_washer": "ISO 7090",
    "small_series_plain_washer": "ISO 7092",
    "large_series_plain_washer": "ISO 7093-1",
}
EXAMPLE = "config/examples/fasteners_washers.json"
WIDE = rect_t(0.0, 0.0, 160.0, 40.0)
MM = 72.0 / 25.4


def _decode(subtype: str = "plain_washer", part_number: str | None = None, **spec):
    label = {
        "kind": "fastener",
        "subtype": subtype,
        "spec": {"nominal_size": "M6", **spec},
    }
    if part_number is not None:
        label["part_number"] = part_number
    job = {"schema_version": 1, "title": "t", "layout": "AVERY_L7144"}
    result = decode_schema_v1({**job, "labels": [label]}).labels[0]
    assert isinstance(result, fastener_label_t)
    return result


def _rejects(subtype: str, match: str, **spec) -> None:
    with pytest.raises(config_error_t) as error:
        _decode(subtype, **spec)
    assert match in str(error.value.detail)


def _compose(bounds: rect_t, subtype: str = "plain_washer", **spec):
    geometry = _decode(subtype, **spec).spec.washer
    drawing = compose_washer(
        geometry, UNSPECIFIED, bounds, load_font_family(), reportlab_font_metrics_t()
    )
    return geometry, drawing


def _std(subtype: str, **spec):
    return {"standard": {"id": WASHERS[subtype]}, **spec}


# Forms and catalogue -----------------------------------------------------------


def test_forms_are_declarative_series_and_edge():
    forms = {name: FORMS[name] for name in WASHERS}
    assert all(isinstance(form, washer_form_t) for form in forms.values())
    assert {form.series for form in forms.values()} == set(washer_series_t)
    chamfered = [f for f in forms.values() if f.edge is washer_edge_t.CHAMFERED]
    assert [f.subtype for f in chamfered] == ["chamfered_plain_washer"]


@pytest.mark.parametrize(("subtype", "standard"), WASHERS.items())
def test_every_washer_standard_selects_its_own_form(subtype, standard):
    registered = resolve_standard(standard, None)
    assert registered.profile.form is FORMS[subtype]
    assert registered.identity.edition == "2000"
    assert registered.profile.thread_series  # coarse designation of the size
    other = "small_series_plain_washer" if subtype == "plain_washer" else "plain_washer"
    _rejects(other, "does not cover", standard={"id": standard})


def test_no_australian_equivalent_is_registered():
    # AS 1237.1 adopts ISO 887 and AS 1237.2 adopts ISO 4759-3: neither is an
    # adoption of ISO 7089, 7090, 7092 or 7093-1.
    assert not [name for name in PRODUCT_STANDARDS if name.startswith("AS 1237")]


@pytest.mark.parametrize(
    ("subtype", "size", "d1", "d2", "h"),
    [
        ("plain_washer", "M2", 2.2, 5.0, 0.3),
        ("plain_washer", "M6", 6.4, 12.0, 1.6),
        ("plain_washer", "M12", 13.0, 24.0, 2.5),
        ("chamfered_plain_washer", "M5", 5.3, 10.0, 1.0),
        ("chamfered_plain_washer", "M10", 10.5, 20.0, 2.0),
        ("small_series_plain_washer", "M4", 4.3, 8.0, 0.5),
        ("small_series_plain_washer", "M10", 10.5, 18.0, 1.6),
        ("large_series_plain_washer", "M3", 3.2, 9.0, 0.8),
        ("large_series_plain_washer", "M5", 5.3, 15.0, 1.0),
        ("large_series_plain_washer", "M12", 13.0, 37.0, 3.0),
    ],
)
def test_tabulated_nominal_dimensions_with_provenance(subtype, size, d1, d2, h):
    geometry = _decode(subtype, **_std(subtype), nominal_size=size).spec.washer
    assert geometry.inner_diameter.value_mm == d1
    assert geometry.outer_diameter.value_mm == d2
    assert geometry.thickness.value_mm == h
    for item in (geometry.inner_diameter, geometry.outer_diameter, geometry.thickness):
        assert item.provenance is provenance_t.STANDARD_DERIVED
        assert item.meaning is dimension_meaning_t.NOMINAL
        assert item.sources and item.sources[0].source_id.endswith("-2000-table-1")
    assert geometry.profile_id is not None


def test_nominal_size_is_independent_of_the_hole():
    geometry = _decode(**_std("plain_washer")).spec.washer
    assert geometry.nominal_size.value_mm == 6.0
    assert geometry.nominal_size.meaning is dimension_meaning_t.NOMINAL
    assert geometry.inner_diameter.value_mm == 6.4
    assert geometry.size_text == "M6"
    assert not hasattr(geometry, "thread") and not hasattr(geometry, "pitch")


def test_scope_limits_of_each_standard():
    _rejects(
        "chamfered_plain_washer",
        "no registered row for M3",
        **_std("chamfered_plain_washer"),
        nominal_size="M3",
    )
    _rejects(
        "large_series_plain_washer",
        "no registered row for M2",
        **_std("large_series_plain_washer"),
        nominal_size="M2",
    )


def test_generic_washers_are_illustrative_until_dimensions_are_supplied():
    geometry = _decode("large_series_plain_washer").spec.washer
    for item in (geometry.inner_diameter, geometry.outer_diameter, geometry.thickness):
        assert item.provenance is provenance_t.ILLUSTRATIVE and not item.printable
    assert geometry.outer_diameter.value_mm > geometry.inner_diameter.value_mm > 6.0
    small = _decode("small_series_plain_washer").spec.washer
    normal = _decode("plain_washer").spec.washer
    assert (
        small.outer_diameter.value_mm
        < normal.outer_diameter.value_mm
        < geometry.outer_diameter.value_mm
    )


def test_explicit_dimensions_override_and_are_printable():
    geometry = _decode(
        **_std("plain_washer"),
        dimensions={"inner_diameter": "6.5 mm", "outer_diameter": "11.8 mm"},
    ).spec.washer
    assert geometry.inner_diameter.value_mm == 6.5
    assert geometry.inner_diameter.provenance is provenance_t.EXPLICIT
    assert geometry.thickness.provenance is provenance_t.STANDARD_DERIVED


def test_explicit_values_respect_the_standard_tolerance_limits():
    _rejects(
        "plain_washer",
        "outside the standard limits",
        **_std("plain_washer"),
        dimensions={"inner_diameter": "7 mm"},
    )
    _rejects(
        "plain_washer",
        "outside the standard limits",
        **_std("plain_washer"),
        dimensions={"outer_diameter": "13 mm"},
    )
    _rejects(
        "plain_washer",
        "outside the standard limits",
        **_std("plain_washer"),
        dimensions={"thickness": "2 mm"},
    )
    # Non-standard parts are free of the limits.
    assert _decode(dimensions={"outer_diameter": "13 mm"}).spec.washer


@pytest.mark.parametrize(
    ("dimensions", "match"),
    [
        ({"inner_diameter": "12 mm", "outer_diameter": "12 mm"}, "must be smaller"),
        ({"inner_diameter": "14 mm", "outer_diameter": "12 mm"}, "must be smaller"),
        ({"inner_diameter": "5 mm"}, "could not pass the fastener"),
        ({"outer_diameter": "6 mm"}, "must exceed the nominal"),
        ({"thickness": "12 mm", "outer_diameter": "12 mm"}, "thickness"),
    ],
)
def test_impossible_dimensions_are_rejected(dimensions, match):
    _rejects("plain_washer", match, dimensions=dimensions)


def test_an_illustrative_outer_diameter_yields_to_a_large_explicit_hole():
    geometry = _decode(dimensions={"inner_diameter": "20 mm"}).spec.washer
    assert geometry.outer_diameter.provenance is provenance_t.ILLUSTRATIVE
    assert geometry.outer_diameter.value_mm > 20.0


def test_irrelevant_screw_nut_and_thread_properties_are_rejected():
    _rejects("plain_washer", "does not apply", thread="M6")
    _rejects("plain_washer", "does not apply", length="12 mm")
    _rejects("plain_washer", "does not apply", thread_coverage="full")
    _rejects("plain_washer", "does not apply", property_class="8")
    for name in ("head_height", "across_flats", "nut_height", "socket_size"):
        _rejects("plain_washer", "does not apply", dimensions={name: "3 mm"})
    for name in ("inner_diameter", "outer_diameter", "thickness"):
        with pytest.raises(config_error_t) as error:
            decode_schema_v1(
                {
                    "schema_version": 1,
                    "title": "t",
                    "layout": "AVERY_L7144",
                    "labels": [
                        {
                            "kind": "fastener",
                            "subtype": "hex_nut",
                            "spec": {"thread": "M6", "dimensions": {name: "3 mm"}},
                        }
                    ],
                }
            )
        assert "does not apply" in str(error.value.detail)


def test_nominal_size_validation_and_screw_nut_fields():
    _rejects("plain_washer", "includes a thread pitch", nominal_size="M8x1")
    _rejects("plain_washer", "not supported", nominal_size="M14")
    _rejects("plain_washer", "has no unit", nominal_size="6")
    with pytest.raises(config_error_t) as error:
        decode_schema_v1(
            {
                "schema_version": 1,
                "title": "t",
                "layout": "AVERY_L7144",
                "labels": [
                    {
                        "kind": "fastener",
                        "subtype": "hex_nut",
                        "spec": {"nominal_size": "M6"},
                    }
                ],
            }
        )
    assert "does not apply" in str(error.value.detail)
    with pytest.raises(config_error_t) as error:
        decode_schema_v1(
            {
                "schema_version": 1,
                "title": "t",
                "layout": "AVERY_L7144",
                "labels": [
                    {
                        "kind": "fastener",
                        "subtype": "plain_washer",
                        "spec": {},
                    }
                ],
            }
        )
    assert "nominal_size: required" in str(error.value.detail)


# Hardness and material -----------------------------------------------------------


@pytest.mark.parametrize("subtype", WASHERS)
def test_hardness_classes_follow_the_standards_material_table(subtype):
    # Table 3 of all four 2000 editions: steel 200/300 HV; stainless A2, F1,
    # C1, A4, C4 200 HV (A4 was previously misread as unlisted).
    for material, hardness in (
        ("steel", "200 HV"),
        ("steel", "300 HV"),
        ("alloy_steel", "300 HV"),
        ("stainless_a2", "200 HV"),
        ("stainless_a4", "200 HV"),
    ):
        extras: tuple[dict[str, Any], ...] = ({}, _std(subtype))
        for extra in extras:
            spec = _decode(
                subtype, material=material, hardness_class=hardness, **extra
            ).spec
            assert spec.hardness.value == hardness
    for material, hardness in (
        ("stainless_a2", "300 HV"),
        ("stainless_a4", "300 HV"),
        ("brass", "200 HV"),
        ("nylon", "200 HV"),
    ):
        _rejects(
            subtype,
            "not documented for material",
            material=material,
            hardness_class=hardness,
        )


def test_edition_hardness_table_is_checked_separately_from_the_generic_rule():
    from dataclasses import replace

    from src.families.fastener.decode import _check_hardness
    from src.mechanical.properties import hardness_class_t
    from src.mechanical.properties import material_t

    standard = resolve_standard("ISO 7089", None)
    assert standard.profile.hardness_materials is not None
    narrow = replace(
        standard,
        profile=replace(
            standard.profile,
            hardness_materials={"200 HV": frozenset({material_t.STEEL})},
        ),
    )
    _check_hardness(hardness_class_t.HV200, material_t.STAINLESS_A4, None, "p")
    _check_hardness(hardness_class_t.HV200, material_t.STAINLESS_A4, standard, "p")
    with pytest.raises(ValueError, match="ISO 7089:2000 Table 3 does not list"):
        _check_hardness(hardness_class_t.HV200, material_t.STAINLESS_A4, narrow, "p")


def test_hardness_and_material_are_never_inferred():
    spec = _decode(**_std("plain_washer")).spec
    assert spec.hardness is None and spec.material is None
    assert not spec.material_inferred
    assert _decode(hardness_class="200 HV").spec.material is None


def test_hardness_class_does_not_apply_to_screws_and_nuts():
    for subtype, spec in (
        ("hex_nut", {"thread": "M6"}),
        ("socket_cap_screw", {"thread": "M6", "length": "10 mm"}),
    ):
        with pytest.raises(config_error_t) as error:
            decode_schema_v1(
                {
                    "schema_version": 1,
                    "title": "t",
                    "layout": "AVERY_L7144",
                    "labels": [
                        {
                            "kind": "fastener",
                            "subtype": subtype,
                            "spec": {**spec, "hardness_class": "200 HV"},
                        }
                    ],
                }
            )
        assert "hardness_class" in str(error.value.detail)


# Presentation --------------------------------------------------------------------


def test_example_presentation_matches_the_contract():
    spec = _decode(
        **_std("plain_washer"),
        material="steel",
        finish="zinc_clear",
        hardness_class="200 HV",
    ).spec
    content = present_fastener(None, spec)
    assert content.title == "M6"
    assert content.secondary_text == "ISO 7089 Plain Washer"
    assert content.specification_lines == (
        "ID = 6.4 mm · OD = 12 mm",
        "Thickness = 1.6 mm",
        "Steel · Clear zinc · 200 HV",
    )
    assert "P =" not in " ".join(content.specification_lines)


def test_illustrative_dimensions_are_not_printed_and_explicit_ones_are():
    generic = present_fastener(None, _decode("small_series_plain_washer").spec)
    assert generic.title == "M6" and generic.specification_lines == ()
    assert generic.secondary_text == "Small Series Plain Washer"
    partial = present_fastener(
        None, _decode(dimensions={"thickness": "1.2 mm"}, material="brass").spec
    )
    assert partial.specification_lines == ("Thickness = 1.2 mm", "Brass")


@pytest.mark.parametrize(
    ("subtype", "size", "expected_lines"),
    [
        ("hex_nut", {"thread": "M4"}, ("P = 0.7 mm", "Steel · Zinc-plated")),
        ("plain_washer", {"nominal_size": "M4"}, ("Steel · Zinc-plated",)),
        (
            "plain_washer",
            {
                "nominal_size": "M4",
                "dimensions": {"inner_diameter": "4 mm", "outer_diameter": "8 mm"},
                "supplier": "Core Electronics",
                "supplier_part_number": "GB-2801-0004-0008",
            },
            ("M4 · ID = 4 mm · OD = 8 mm", "Steel · Zinc-plated", "Core Electronics"),
        ),
    ],
)
def test_generic_zinc_finish_validates_presents_and_renders(
    subtype, size, expected_lines, tmp_path
):
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "Zinc-plated fastener",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "fastener",
                    "subtype": subtype,
                    "spec": {**size, "material": "steel", "finish": "zinc_plated"},
                }
            ],
        }
    )
    label = job.labels[0]
    assert isinstance(label, fastener_label_t)
    assert label.spec.finish is finish_t.ZINC_PLATED
    content = present_fastener(label.part_number, label.spec)
    assert content.specification_lines == expected_lines

    plan = preflight_job(job)
    illustration = plan.pages[0].labels[0].illustrations[0]
    body = ZINC_PLATED.body
    assert body.red == body.green == body.blue
    assert any(
        isinstance(primitive, (circle_t, path_t))
        and primitive.fill is not None
        and primitive.fill.colour == body
        for primitive in illustration.primitives
    )
    output = tmp_path / "zinc-plated.pdf"
    render_pdf(output, plan)
    assert output.read_bytes().startswith(b"%PDF-")


def test_part_number_precedence():
    spec = _decode(
        **_std("plain_washer"), supplier="Supply", supplier_part_number="SPN-1"
    )
    content = present_fastener(None, spec.spec)
    assert content.title == "SPN-1"
    assert content.specification_lines[0] == "M6 · ID = 6.4 mm · OD = 12 mm"
    content = present_fastener("MPN-1", spec.spec)
    assert content.title == "MPN-1"
    assert content.specification_lines[-1] == "Supply SPN-1"
    assert present_fastener(None, _decode().spec).title == "M6"


# Drawing -------------------------------------------------------------------------


@pytest.mark.parametrize("subtype", WASHERS)
def test_face_view_is_right_aligned_at_nominal_scale_with_the_edge_to_its_left(
    subtype,
):
    geometry, drawing = _compose(WIDE, subtype, **_std(subtype))
    assert drawing.scale == NOMINAL_SCALE and drawing.edge_view
    face = max(
        (primitive_bounds(p) for p in drawing.primitives if isinstance(p, circle_t)),
        key=lambda box: box.right,
    )
    edge = min(
        (primitive_bounds(p) for p in drawing.primitives),
        key=lambda box: box.left,
    )
    assert face.right == pytest.approx(WIDE.right - DATUM_CLEARANCE, abs=0.2)
    assert edge.right < face.left
    # Both views share one physical scale.
    outer = geometry.outer_diameter.value_mm * NOMINAL_SCALE * MM
    assert face.height == pytest.approx(outer, abs=0.5)
    assert edge.height == pytest.approx(outer, abs=0.5)
    assert edge.width == pytest.approx(
        geometry.thickness.value_mm * NOMINAL_SCALE * MM, abs=0.5
    )


def test_the_bore_is_clear_and_open():
    _, drawing = _compose(WIDE, **_std("plain_washer"))
    circles = [p for p in drawing.primitives if isinstance(p, circle_t)]
    assert circles[-1].fill is not None and circles[-1].fill.colour == OPEN_BORE


def test_chamfer_is_restrained_and_only_on_the_chamfered_form():
    geometry, drawing = _compose(
        WIDE, "chamfered_plain_washer", **_std("chamfered_plain_washer")
    )
    assert geometry.chamfer is not None and not geometry.chamfer.printable
    assert (
        geometry.chamfer.value_mm
        <= 0.25
        * (geometry.outer_diameter.value_mm - geometry.inner_diameter.value_mm)
        / 2.0
        + 1e-9
    )
    assert len([p for p in drawing.primitives if isinstance(p, circle_t)]) == 3
    assert [p for p in drawing.primitives if isinstance(p, path_t)]  # cut corners
    plain_geometry, plain = _compose(WIDE, **_std("plain_washer"))
    assert plain_geometry.chamfer is None
    assert len([p for p in plain.primitives if isinstance(p, circle_t)]) == 2


def test_edge_view_is_dropped_rather_than_reducing_the_face_view():
    narrow = rect_t(0.0, 0.0, 18.0, 40.0)
    _, drawing = _compose(narrow, nominal_size="M6")
    assert drawing.scale == NOMINAL_SCALE and not drawing.edge_view
    assert _compose(WIDE, nominal_size="M6")[1].edge_view
    # A very thin washer's edge would read as a stroke and is omitted.
    _, thin = _compose(WIDE, **_std("plain_washer"), nominal_size="M2")
    assert thin.scale == NOMINAL_SCALE and not thin.edge_view


def test_reduced_scale_is_quantised_and_marked():
    short = rect_t(0.0, 0.0, 120.0, 14.0)
    _, drawing = _compose(
        short,
        "large_series_plain_washer",
        **_std("large_series_plain_washer"),
        nominal_size="M12",
    )
    percent = round(drawing.scale * 100)
    assert drawing.scale < NOMINAL_SCALE and percent % SCALE_STEP_PERCENT == 0
    marks = [p for p in drawing.primitives if isinstance(p, text_run_t)]
    assert [mark.text for mark in marks] == [f"{percent}%"]
    for primitive in drawing.primitives:
        assert short.contains(primitive_bounds(primitive))


def test_unreadably_small_scale_is_rejected():
    with pytest.raises(ValueError, match="minimum legible scale"):
        _compose(
            rect_t(0.0, 0.0, 120.0, 3.0),
            "large_series_plain_washer",
            nominal_size="M12",
        )


# Example and gallery ---------------------------------------------------------------


@pytest.mark.parametrize("layout", get_paper_layouts())
def test_example_job_plans_within_bounds_on_every_layout(layout):
    job = load_job_config(EXAMPLE)
    plan = preflight_job(replace(job, layout=layout))
    labels = [label for page in plan.pages for label in page.labels]
    drawn = [label for label in labels if label.illustrations]
    assert len(drawn) == len(job.labels)
    for label in drawn:
        for illustration in label.illustrations:
            for primitive in illustration.primitives:
                assert label.clip.contains(primitive_bounds(primitive))


def test_example_and_gallery_cover_every_washer_form():
    job = load_job_config(EXAMPLE)
    assert {label.spec.subtype.value for label in job.labels} == set(WASHERS)
    standards = {
        label.spec.standard.identity.designation
        for label in job.labels
        if label.spec.standard is not None
    }
    assert standards == set(WASHERS.values())
    gallery = washer_comparison_job()
    assert {label["subtype"] for label in gallery["labels"]} == set(WASHERS)
    decode_schema_v1(gallery)


def test_explicit_thickness_can_grow_an_illustrative_outer_diameter():
    geometry = _decode(dimensions={"thickness": "20 mm"}).spec.washer
    assert geometry.thickness.value_mm == 20.0
    assert geometry.thickness.provenance is provenance_t.EXPLICIT
    assert geometry.outer_diameter.value_mm > geometry.thickness.value_mm
    assert geometry.outer_diameter.provenance is provenance_t.ILLUSTRATIVE
