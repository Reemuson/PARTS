"""WP-05b socket head cap screw proof slice (docs/mechanical-fasteners.md)."""

from __future__ import annotations

from src.mechanical.threads import metric_size

from dataclasses import replace
from decimal import Decimal

import pytest

from src.config.models import decode_schema_v1
from src.families.fastener.models import fastener_label_t
from src.core.errors import config_error_t
from src.drawing.primitives import text_run_t
from src.families.api import family_layout_t
from src.families.fastener.handler import FASTENER_FAMILY
from src.families.fastener.presentation import present_fastener
from src.mechanical.properties import finish_t, material_t
from src.mechanical.appearance import (
    BLACK_OXIDE,
    STAINLESS,
    UNSPECIFIED,
    appearance_for,
)
from src.mechanical.resolution import (
    provenance_t,
    screw_geometry_t,
    thread_coverage_t,
)
from src.mechanical.side_profile import NOMINAL_SCALE, compose_screw
from src.mechanical.standards import dimension_meaning_t, resolve_standard
from src.mechanical.threads import parse_thread, thread_series_t
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t
from src.core.fonts import load_font_family


def _job(*labels: dict, layout: str = "AVERY_L7144") -> dict:
    return {"schema_version": 1, "title": "t", "layout": layout, "labels": list(labels)}


def _screw(**spec) -> dict:
    label: dict = {"kind": "fastener", "subtype": "socket_cap_screw"}
    if "part_number" in spec:
        label["part_number"] = spec.pop("part_number")
    label["spec"] = {"thread": "M4", "length": "12 mm", **spec}
    return label


def _decode(**spec) -> fastener_label_t:
    label = decode_schema_v1(_job(_screw(**spec))).labels[0]
    assert isinstance(label, fastener_label_t)
    return label


# Threads ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "pitch", "series", "display"),
    [
        ("M3", "0.5", thread_series_t.COARSE, "M3"),
        ("M4", "0.7", thread_series_t.COARSE, "M4"),
        ("M5", "0.8", thread_series_t.COARSE, "M5"),
        ("M6", "1", thread_series_t.COARSE, "M6"),
        ("M4x0.7", "0.7", thread_series_t.COARSE, "M4"),
        ("M5x0.5", "0.5", thread_series_t.FINE, "M5×0.5"),
        ("M6×0.75", "0.75", thread_series_t.FINE, "M6×0.75"),
    ],
)
def test_iso_metric_designations(text, pitch, series, display):
    thread = parse_thread(text)
    assert thread.pitch_mm == Decimal(pitch)
    assert thread.series is series
    assert thread.text == display


@pytest.mark.parametrize(
    "text", ["M4x0.6", "M16", "M8x1.5", "1/4-20", "1/4-20 UNEF", "4"]
)
def test_unregistered_threads_are_rejected(text):
    with pytest.raises(ValueError):
        parse_thread(text)


# Standards and resolution -------------------------------------------------


def test_as_1420_shares_iso_4762_profile_but_keeps_its_identity():
    iso = resolve_standard("ISO 4762", None)
    as_ = resolve_standard("AS 1420", None)
    assert as_.profile is iso.profile
    assert as_.identity.designation == "AS 1420"
    assert as_.identity.edition == "2008"
    assert as_.equivalence is not None and as_.equivalence.adopts == iso.identity
    with pytest.raises(ValueError, match="edition"):
        resolve_standard("ISO 4762", "1997")


def test_standard_dimensions_keep_meaning_and_source():
    row = resolve_standard("ISO 4762", "2004").profile.rows[metric_size(Decimal("4"))]
    assert row.head_diameter.meaning is dimension_meaning_t.MAXIMUM
    assert row.socket_size.meaning is dimension_meaning_t.NOMINAL
    assert row.socket_depth.meaning is dimension_meaning_t.MINIMUM
    assert row.thread_length.meaning is dimension_meaning_t.REFERENCE
    assert row.head_diameter.source.citation


def test_standard_derived_geometry_and_provenance():
    spec = _decode(standard={"id": "ISO 4762"}).spec
    geometry = spec.geometry
    assert geometry.head.diameter.value_mm == 7.0
    assert geometry.head.diameter.provenance is provenance_t.STANDARD_DERIVED
    assert geometry.external_minor_diameter.provenance is provenance_t.CALCULATED
    # Reference b is not an actual thread length: drawing only.
    assert geometry.threaded_length.provenance is provenance_t.ILLUSTRATIVE
    assert not geometry.threaded_length.printable


def test_no_standard_uses_illustrative_proportions():
    geometry = _decode().spec.geometry
    assert geometry.head.diameter.provenance is provenance_t.ILLUSTRATIVE
    assert not geometry.head.diameter.printable


def test_explicit_override_within_limits_is_explicit():
    spec = _decode(
        standard={"id": "ISO 4762"}, dimensions={"head_diameter": "6.9 mm"}
    ).spec
    geometry = spec.geometry
    assert geometry.head.diameter.value_mm == pytest.approx(6.9)
    assert geometry.head.diameter.provenance is provenance_t.EXPLICIT


@pytest.mark.parametrize(
    ("spec", "message"),
    [
        ({"thread": "M4x0.5", "standard": {"id": "ISO 4762"}}, "coarse-pitch"),
        (
            {"standard": {"id": "ISO 4762"}, "dimensions": {"head_diameter": "7.5 mm"}},
            "exceeds the standard maximum",
        ),
        (
            {"standard": {"id": "AS 1420"}, "dimensions": {"socket_depth": "1 mm"}},
            "below the standard minimum",
        ),
        ({"property_class": "A2-70", "material": "steel"}, "does not apply"),
        ({"thread_length": "14 mm"}, "thread_length"),
        ({"thread_coverage": "full", "thread_length": "8 mm"}, "fully threaded"),
        ({"thread_coverage": "partial", "thread_length": "12 mm"}, "partially"),
        ({"dimensions": {"head_diameter": "3 mm"}}, "major diameter"),
        ({"standard": {"id": "ISO 4762", "edition": "1997"}}, "edition"),
    ],
)
def test_contradictions_are_rejected_with_actionable_errors(spec, message):
    with pytest.raises(config_error_t) as error:
        _decode(**spec)
    assert message in str(error.value.detail)


def test_reference_differences_are_not_nonconformance():
    # Socket size is nominal and b is reference: differing values are allowed.
    _decode(
        standard={"id": "ISO 4762"},
        dimensions={"socket_size": "2.5 mm"},
        thread_coverage="partial",
        thread_length="10 mm",
    )


def test_fine_pitch_without_standard_is_accepted():
    assert _decode(thread="M5x0.5").spec.standard is None


@pytest.mark.parametrize(
    "extra",
    [{"package": {"id": "0805"}}, {"pinout": {"1": "A"}}, {"symbol": "x"}],
)
def test_electrical_properties_are_rejected(extra):
    with pytest.raises(config_error_t):
        decode_schema_v1(_job({**_screw(), **extra}))


def test_electrical_spec_fields_are_rejected():
    with pytest.raises(config_error_t):
        decode_schema_v1(_job(_screw(rated_voltage="50 V")))


# Material and appearance ---------------------------------------------------


def test_material_inferred_from_property_class_only():
    spec = _decode(property_class="A4-80").spec
    assert spec.material is material_t.STAINLESS_A4 and spec.material_inferred
    assert spec.finish is None
    assert _decode(property_class="12.9").spec.material is material_t.STEEL


def test_finish_and_material_are_independent_in_appearance():
    assert appearance_for(material_t.STEEL, finish_t.BLACK_OXIDE) is BLACK_OXIDE
    assert appearance_for(material_t.STAINLESS_A2, None) is STAINLESS
    assert appearance_for(material_t.STEEL, None) is UNSPECIFIED


# Presentation --------------------------------------------------------------


def test_intrinsic_title_and_standard_prefixed_designation():
    label = _decode(standard={"id": "AS 1420"}, property_class="8.8")
    content = present_fastener(label.part_number, label.spec)
    assert content.title == "M4 × 12"
    assert content.secondary_text == "AS 1420 Socket Head Cap Screw"
    assert content.specification_lines[0] == "P = 0.7 mm · 8.8"
    assert not any("1420" in line for line in content.specification_lines)
    assert not any(
        "2008" in line
        for line in (content.secondary_text, *content.specification_lines)
    )


def test_no_standard_shows_only_component_designation():
    label = _decode()
    assert present_fastener(None, label.spec).secondary_text == "Socket Head Cap Screw"


def test_mpn_then_spn_precedence_and_both_identifiers():
    both = _decode(part_number="MPN-1", supplier="Sup", supplier_part_number="SPN-1")
    content = present_fastener(both.part_number, both.spec)
    assert content.title == "MPN-1"
    assert content.specification_lines[0].startswith("M4 × 12 · P = 0.7 mm")
    assert content.specification_lines[-1] == "Sup SPN-1"
    spn = _decode(supplier_part_number="SPN-1")
    assert present_fastener(None, spn.spec).title == "SPN-1"


def test_illustrative_thread_length_is_never_printed():
    label = _decode(standard={"id": "ISO 4762"}, length="40 mm")
    lines = present_fastener(None, label.spec).specification_lines
    assert not any(line.startswith("Thread Length") for line in lines)
    explicit = _decode(thread_coverage="partial", thread_length="8 mm")
    assert (
        "Thread Length = 8 mm"
        in present_fastener(None, explicit.spec).specification_lines
    )


# Layout and illustration ---------------------------------------------------


def test_stacked_layout_validation():
    with pytest.raises(ValueError):
        family_layout_t(0.67, stacked_illustration_floor=0.3)
    with pytest.raises(ValueError):
        family_layout_t(1.0, stacked_illustration_floor=1.0)
    with pytest.raises(ValueError):
        family_layout_t(1.0)


def _profile(length: str, bounds: rect_t):
    spec = _decode(standard={"id": "ISO 4762"}, thread="M6", length=length).spec
    return compose_screw(
        spec.screw,
        UNSPECIFIED,
        bounds,
        load_font_family(),
        reportlab_font_metrics_t(),
    )


def test_nominal_scale_and_common_tip_datum():
    bounds = rect_t(0.0, 0.0, 100.0, 20.0)
    short, long = _profile("10 mm", bounds), _profile("50 mm", bounds)
    assert short.scale == pytest.approx(NOMINAL_SCALE)
    assert long.scale == pytest.approx(NOMINAL_SCALE)
    assert not any(isinstance(item, text_run_t) for item in long.primitives)


def test_reduced_scale_shows_percentage_and_drops_end_view():
    profile = _profile("60 mm", rect_t(0.0, 0.0, 80.0, 20.0))
    assert profile.scale < NOMINAL_SCALE
    marks = [item for item in profile.primitives if isinstance(item, text_run_t)]
    assert len(marks) == 1 and marks[0].text.endswith("%")
    assert not profile.end_view


@pytest.mark.parametrize("layout", sorted(get_paper_layouts()))
def test_example_job_plans_on_every_layout(layout):
    from src.config.config_loader import load_job_config
    from pathlib import Path

    job = load_job_config(Path("config/examples/fasteners_iso4762.json"))
    plan = preflight_job(replace(job, layout=layout))
    labels = [
        label for page in plan.pages for label in page.labels if label.illustrations
    ]
    assert len(labels) == len(job.labels)


def test_handler_is_registered():
    from src.families.registry import FAMILY_HANDLERS

    assert FAMILY_HANDLERS.resolve(_decode()) is FASTENER_FAMILY
    assert _decode().spec.geometry.coverage is thread_coverage_t.UNSPECIFIED
    assert isinstance(_decode().spec.geometry, screw_geometry_t)


def test_explicit_dimension_is_not_rejected_by_illustrative_value():
    # Thin explicit head without a standard: the illustrative socket depth
    # (0.5 d = 3 mm) yields instead of rejecting the explicit head height.
    spec = _decode(thread="M6", dimensions={"head_height": "3 mm"}).spec
    geometry = spec.geometry
    assert geometry.drive.depth.provenance is provenance_t.ILLUSTRATIVE
    assert geometry.drive.depth.value_mm < geometry.head.height.value_mm


def test_explicit_contradiction_between_printable_values_is_rejected():
    with pytest.raises(config_error_t, match="Invalid fastener"):
        _decode(dimensions={"head_height": "3 mm", "socket_depth": "3 mm"})
