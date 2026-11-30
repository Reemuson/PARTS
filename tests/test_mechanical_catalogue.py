"""Structural checks of registered data, independent of source verification."""

from dataclasses import fields, replace
from decimal import Decimal

import pytest

from src.mechanical import standards as registry
from src.mechanical.asme import ASME_B18_3_FLAT_PROFILE
from src.mechanical.forms import (
    FORMS,
    component_form_t,
    head_shape_t,
    nut_form_t,
    point_shape_t,
    washer_form_t,
)
from src.mechanical.nuts import nut_request_t, resolve_nut
from src.mechanical.resolution import resolve_screw, screw_request_t, standard_row
from src.mechanical.sources import dimension_meaning_t as meaning_t
from src.mechanical.standard_types import (
    geometry_profile_t,
    nut_dimension_row_t,
    thread_rule_t,
)
from src.mechanical.standards import ISO_4032_PROFILE, ISO_7089_PROFILE
from src.mechanical.standards import PRODUCT_STANDARDS, resolve_standard
from src.mechanical.threads import (
    parse_nominal_size,
    parse_thread,
    thread_family_t,
    thread_role_t,
    thread_series_t,
    unified_pitches,
)
from src.mechanical.washers import resolve_washer, washer_request_t

STANDARDS = tuple(
    standard for group in PRODUCT_STANDARDS.values() for standard in group
)


def test_profile_rejects_rows_for_another_component_family():
    with pytest.raises(ValueError, match="requires nut_dimension_row_t rows"):
        replace(ISO_4032_PROFILE, rows=ISO_7089_PROFILE.rows)


def test_washer_profile_rejects_thread_coverage():
    with pytest.raises(
        ValueError, match="thread coverage rules require a headed screw"
    ):
        replace(ISO_7089_PROFILE, thread_rule=thread_rule_t.TABLE_LT)


UNIFIED_SERIES = {thread_series_t.COARSE: "UNC", thread_series_t.FINE: "UNF"}
THREAD_RULE_FIELDS = {
    thread_rule_t.TABLE_LT: (
        "thread_length_min",
        "thread_length_max",
        "grip_table_end",
    ),
    thread_rule_t.BUTTON: ("full_thread_length", "thread_length_min"),
    thread_rule_t.HEX_LT: ("thread_length", "thread_length_long"),
    thread_rule_t.ISO_CAP: (
        "thread_length",
        "full_thread_length",
        "first_partial_length",
    ),
}


def test_registry_keys_and_selection_are_unambiguous():
    seen = set()
    for name, standards in PRODUCT_STANDARDS.items():
        assert standards
        for standard in standards:
            identity, profile = standard.identity, standard.profile
            assert identity.designation == name
            assert identity.edition.isdecimal() and len(identity.edition) == 4
            assert FORMS[profile.subtype] is profile.form
            key = (name, identity.edition, profile.subtype, profile.style)
            assert key not in seen
            seen.add(key)
            assert (
                resolve_standard(name, identity.edition, profile.form, profile.style)
                is standard
            )
            if standard.equivalence is not None:
                adoption = standard.equivalence
                target = resolve_standard(
                    adoption.adopts.designation,
                    adoption.adopts.edition,
                    profile.form,
                    profile.style,
                )
                assert target.equivalence is None and target.profile is profile
                assert adoption.relation.strip()
                assert adoption.evidence and all(
                    item.strip() for item in adoption.evidence
                )


def required_dimensions(profile: geometry_profile_t) -> tuple[str, ...]:
    form = profile.form
    common: tuple[str, ...]
    if isinstance(form, washer_form_t):
        common = (
            "inner_diameter",
            "outer_diameter",
            "thickness",
            "inner_diameter_max",
            "outer_diameter_min",
            "thickness_min",
            "thickness_max",
        )
        return common + (
            ("inner_diameter_min", "outer_diameter_max")
            if profile.thread_family is thread_family_t.UNIFIED
            else ()
        )
    if isinstance(form, nut_form_t):
        common = ("across_flats", "across_corners", "nut_height")
        if profile.thread_family is thread_family_t.ISO_METRIC:
            return common + ("bearing_diameter",)
        return (
            common
            + ("across_flats_min", "nut_height_min")
            + (("across_flats_max",) if profile.thread_class is None else ())
        )
    if form.head is head_shape_t.HEADLESS:
        common = ("socket_size", "socket_depth", "point_diameter")
        unified = profile.thread_family is thread_family_t.UNIFIED
        if unified:
            common += ("socket_depth_min_length",)
        if form.point is point_shape_t.DOG:
            common += (
                "point_length",
                "point_length_min" if unified else "point_length_short",
            )
        if unified and form.point is point_shape_t.CONE:
            common += ("cone_angle_length",)
        return common
    if form.head is head_shape_t.HEXAGON:
        common = ("head_height", "across_flats", "across_corners")
    else:
        common = ("head_height", "head_diameter", "socket_size", "socket_depth")
    if form.head is head_shape_t.FLANGED_BUTTON:
        common += ("flange_diameter", "flange_thickness")
    if profile.thread_rule is not None:
        common += THREAD_RULE_FIELDS[profile.thread_rule]
    return common


FIELD_MEANINGS = {
    "head_height": {meaning_t.MAXIMUM, meaning_t.NOMINAL, meaning_t.REFERENCE},
    "head_diameter": {meaning_t.MAXIMUM},
    "socket_size": {meaning_t.NOMINAL},
    "socket_depth": {meaning_t.MINIMUM},
    "flange_diameter": {meaning_t.MAXIMUM},
    "flange_thickness": {meaning_t.MAXIMUM},
    "across_flats": {meaning_t.BASIC, meaning_t.MAXIMUM},
    "across_corners": {meaning_t.MINIMUM},
    "point_diameter": {meaning_t.MAXIMUM},
    "point_length": {meaning_t.MINIMUM, meaning_t.MAXIMUM},
    "point_length_short": {meaning_t.MINIMUM},
    "socket_depth_long": {meaning_t.MINIMUM},
    "first_partial_length": {meaning_t.NOMINAL},
    "nut_height": {meaning_t.MAXIMUM},
    "bearing_diameter": {meaning_t.MINIMUM},
    "hex_body_height_min": {meaning_t.MINIMUM},
    "inner_diameter": {meaning_t.BASIC, meaning_t.NOMINAL},
    "outer_diameter": {meaning_t.BASIC, meaning_t.NOMINAL},
    "thickness": {meaning_t.BASIC, meaning_t.NOMINAL},
    "thread_length": {meaning_t.REFERENCE},
    "thread_length_long": {meaning_t.REFERENCE},
    "grip_table_end": {meaning_t.REFERENCE},
    "full_thread_length": {meaning_t.MAXIMUM, meaning_t.NOMINAL},
    "thread_length_over_200": {meaning_t.REFERENCE},
    "socket_depth_min_length": {meaning_t.MINIMUM},
    "cone_angle_length": {meaning_t.MINIMUM},
}

ORDERED_DIMENSIONS = (
    ("across_flats_min", "across_flats_max"),
    ("nut_height_min", "nut_height"),
    ("point_length_min", "point_length"),
    (
        "point_length_short",
        "point_length_short_max",
        "point_length",
        "point_length_long_max",
    ),
    ("wrenching_height_min", "hex_body_height_min", "nut_height"),
    ("full_thread_length", "first_partial_length"),
    ("socket_depth", "socket_depth_long"),
    ("inner_diameter_min", "inner_diameter", "inner_diameter_max"),
    ("outer_diameter_min", "outer_diameter", "outer_diameter_max"),
    ("thickness_min", "thickness", "thickness_max"),
    ("thread_length_min", "thread_length_max"),
    ("thread_length", "thread_length_long", "thread_length_over_200"),
)


def assert_source(source):
    assert source.source_id.strip()
    assert source.citation.strip()
    assert source.limitation.strip()


@pytest.mark.parametrize(
    "standard",
    STANDARDS,
    ids=lambda s: f"{s.identity.designation}-{s.profile.profile_id}",
)
def test_registered_rows_have_dimensions_and_resolve(standard):
    profile = standard.profile
    form = profile.form
    assert profile.profile_id.strip() and profile.rows
    if profile.thread_class is not None:
        role = (
            thread_role_t.INTERNAL
            if isinstance(form, nut_form_t)
            else thread_role_t.EXTERNAL
        )
        assert profile.thread_class.role is role
        assert profile.thread_source is not None
    if profile.thread_source is not None:
        assert_source(profile.thread_source)
    if profile.head_angle_deg is not None:
        assert (
            isinstance(form, component_form_t) and form.head is head_shape_t.COUNTERSUNK
        )
        assert 0 < profile.head_angle_deg < 180
    if profile.cone_angles is not None:
        assert isinstance(form, component_form_t) and form.point is point_shape_t.CONE
        assert all(0 < angle < 180 for angle in profile.cone_angles)

    for size, row in profile.rows.items():
        assert size.family is profile.thread_family
        assert parse_nominal_size(size.text) == size
        for name in required_dimensions(profile):
            # Table 8 LTT for #3 is explicitly omitted pending source corroboration.
            if (
                profile is ASME_B18_3_FLAT_PROFILE
                and size.name == "#3"
                and name == "thread_length_max"
            ):
                continue
            assert getattr(row, name) is not None, (size.text, name)
        for field in fields(row):
            item = getattr(row, field.name)
            if item is None:
                continue
            meanings = FIELD_MEANINGS.get(field.name)
            if meanings is None:
                meanings = {
                    {"min": meaning_t.MINIMUM, "max": meaning_t.MAXIMUM}[
                        field.name.rsplit("_", 1)[1]
                    ]
                }
            assert item.value_mm.is_finite() and item.value_mm > 0
            assert item.meaning in meanings, (size.text, field.name)
            assert_source(item.source)
        for names in ORDERED_DIMENSIONS:
            values = [
                dimension.value_mm
                for name in names
                if (dimension := getattr(row, name, None)) is not None
            ]
            assert values == sorted(values), (size.text, names, values)

        if (
            isinstance(row, nut_dimension_row_t)
            and row.across_flats_min is not None
            and row.across_flats_max is None
        ):
            assert row.across_flats is not None
            assert row.across_flats.meaning is meaning_t.MAXIMUM
            assert row.across_flats_min.value_mm <= row.across_flats.value_mm
        if isinstance(form, washer_form_t):
            assert profile.thread_rule is None and profile.thread_class is None
            resolve_washer(washer_request_t(form, size, standard))
            continue
        if size.imperial:
            threads = tuple(
                parse_thread(f"{size.name}-{tpi} {UNIFIED_SERIES[series]}")
                for series, tpi in unified_pitches(size).items()
                if series in profile.thread_series
            )
        else:
            threads = (parse_thread(size.text),)
        assert threads
        for thread in threads:
            assert thread.size == size and thread.series in profile.thread_series
            assert standard_row(standard, form, size, thread) is row
            if isinstance(form, nut_form_t):
                resolve_nut(nut_request_t(form, thread, standard))
            else:
                # Leave ample room for the tabulated head or point.
                resolve_screw(
                    screw_request_t(form, thread, 10 * size.major_diameter_mm, standard)
                )


@pytest.mark.parametrize("form", FORMS.values(), ids=lambda form: form.subtype)
def test_every_component_form_has_feasible_generic_geometry(form):
    assert FORMS[form.subtype] is form
    assert form.designation.strip()
    assert set(form.illustrative) <= form.overrides
    assert all(value > 0 for value in form.illustrative.values())
    size = parse_nominal_size("M6")
    thread = parse_thread("M6")
    if isinstance(form, washer_form_t):
        resolve_washer(washer_request_t(form, size))
    elif isinstance(form, nut_form_t):
        resolve_nut(nut_request_t(form, thread))
    else:
        resolve_screw(screw_request_t(form, thread, Decimal(20)))


def test_default_edition_is_independent_of_registration_order(monkeypatch):
    name = "ISO 4762"
    original = resolve_standard(name, "2004")
    alternative = replace(original, identity=replace(original.identity, edition="2099"))
    for candidates in ((original, alternative), (alternative, original)):
        monkeypatch.setattr(registry, "PRODUCT_STANDARDS", {name: candidates})
        assert resolve_standard(name, None) is original
        assert resolve_standard(name, "2099") is alternative


def test_reordering_profiles_preserves_default_selection(monkeypatch):
    expected = {
        (name, item.profile.form.subtype, item.profile.style): item
        for name, group in PRODUCT_STANDARDS.items()
        for item in group
    }
    formless = {
        name: resolve_standard(name, None) for name in ("ASME B18.3", "ASME B18.2.1")
    }
    monkeypatch.setattr(
        registry,
        "PRODUCT_STANDARDS",
        {name: tuple(reversed(group)) for name, group in PRODUCT_STANDARDS.items()},
    )
    for (name, subtype, style), item in expected.items():
        assert resolve_standard(name, None, FORMS[subtype], style) is item
    for name, item in formless.items():
        assert resolve_standard(name, None) is item
