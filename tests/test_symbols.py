from dataclasses import FrozenInstanceError
import json
from pathlib import Path

import pytest

from src.config.models import decode_schema_v1
from src.drawing.primitives import (
    primitive_bounds,
    rectangle_t,
    validate_primitive_bounds,
)
from src.planning.geometry import rect_t
from src.symbols.catalogue import (
    SYMBOL_CATALOGUE,
    symbol_catalogue_t,
    symbol_definition_t,
)
from src.symbols.composers.api import (
    symbol_composer_registration_t,
    symbol_composer_registry_t,
)
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.composers.resistor import compose_resistor
from src.symbols.models import (
    fixed_symbol_parameters_t,
    bjt_symbol_parameters_t,
    capacitor_function_t,
    capacitor_polarisation_t,
    channel_t,
    directionality_t,
    diode_symbol_parameters_t,
    fet_mode_t,
    igbt_symbol_parameters_t,
    jfet_symbol_parameters_t,
    mosfet_symbol_parameters_t,
    polarity_t,
    supported_symbol_request_t,
    symbol_composer_id_t,
    symbol_id_t,
)
from src.symbols.resolution import (
    resolve_capacitor_symbol,
    resolve_diode_symbol,
    resolve_resistor_symbol,
    resolve_transistor_symbol,
)

BOUNDS = rect_t(0, 0, 80, 60)


def compose(request):
    return SYMBOL_COMPOSERS.resolve(request.composer_id)(request.parameters, BOUNDS)


def test_ids_parameters_requests_and_plans_are_immutable():
    request = resolve_transistor_symbol("bjt", polarity=polarity_t.PNP)
    assert isinstance(request, supported_symbol_request_t)
    with pytest.raises(FrozenInstanceError):
        setattr(request.parameters, "polarity", polarity_t.NPN)
    plan = compose(request)
    with pytest.raises(FrozenInstanceError):
        plan.primitives = ()


def test_duplicate_catalogue_and_composer_registrations_fail():
    definition = symbol_definition_t(
        symbol_id_t("x"), symbol_composer_id_t("x"), object
    )
    with pytest.raises(ValueError, match="duplicate symbol"):
        symbol_catalogue_t((definition, definition))
    registration = symbol_composer_registration_t(
        symbol_composer_id_t("x"),
        lambda parameters, bounds: compose(resolve_diode_symbol("standard")),
    )
    with pytest.raises(ValueError, match="duplicate symbol composer"):
        symbol_composer_registry_t((registration, registration))


def test_every_catalogue_entry_has_a_registered_composer():
    for definition in SYMBOL_CATALOGUE.definitions:
        assert SYMBOL_COMPOSERS.resolve(definition.composer_id)


@pytest.mark.parametrize(
    ("subtype", "symbol_id"),
    (
        ("fixed", "resistor.fixed"),
        ("adjustable", "resistor.adjustable"),
        ("variable", "resistor.adjustable"),
        ("rheostat", "resistor.adjustable"),
        ("preset", "resistor.preset"),
        ("trimmer_resistor", "resistor.preset"),
        ("potentiometer", "resistor.potentiometer"),
        ("trimmer_potentiometer", "resistor.trimmer_potentiometer"),
        ("trimmer", "resistor.trimmer_potentiometer"),
    ),
)
def test_resistor_semantic_aliases_resolve_explicitly(subtype, symbol_id):
    request = resolve_resistor_symbol(subtype)
    assert isinstance(request, supported_symbol_request_t)
    assert request.symbol_id.value == symbol_id


def test_distinct_resistor_forms_have_distinct_bounded_plans():
    requests = tuple(
        resolve_resistor_symbol(subtype)
        for subtype in (
            "fixed",
            "adjustable",
            "preset",
            "potentiometer",
            "trimmer_potentiometer",
        )
    )
    plans = tuple(compose(request) for request in requests)
    assert len(set(plans)) == len(plans)
    for symbol_plan in plans:
        validate_primitive_bounds(symbol_plan.primitives, BOUNDS)


def test_unknown_resistor_semantics_fail_without_default():
    with pytest.raises(ValueError, match="unsupported resistor"):
        resolve_resistor_symbol("unknown")


@pytest.mark.parametrize(
    "subtype",
    (
        "standard",
        "rectifier",
        "signal",
        "fast_recovery",
        "zener",
        "schottky",
        "led",
        "photodiode",
        "varactor",
    ),
)
def test_every_shipped_diode_subtype_is_explicit(subtype):
    assert isinstance(resolve_diode_symbol(subtype), supported_symbol_request_t)


def test_tvs_directionality_selects_distinct_canonical_results():
    uni = resolve_diode_symbol("tvs", directionality_t.UNIDIRECTIONAL)
    bi = resolve_diode_symbol("tvs", directionality_t.BIDIRECTIONAL)
    assert uni.symbol_id != bi.symbol_id
    assert compose(uni) != compose(bi)


def test_unknown_diode_semantics_fail():
    with pytest.raises(ValueError):
        resolve_diode_symbol("unknown")


def test_transistor_family_polarity_channel_and_mode_routes_are_distinct():
    requests = (
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN),
        resolve_transistor_symbol("bjt", polarity=polarity_t.PNP),
        resolve_transistor_symbol("darlington", polarity=polarity_t.NPN),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.DEPLETION
        ),
        resolve_transistor_symbol("jfet", channel=channel_t.N),
        resolve_transistor_symbol("igbt", channel=channel_t.P),
        resolve_transistor_symbol("scr"),
        resolve_transistor_symbol("triac"),
    )
    plans = tuple(compose(item) for item in requests)
    assert len(set(plans)) == len(plans)
    assert isinstance(requests[0].parameters, bjt_symbol_parameters_t)
    assert requests[0].parameters.polarity is polarity_t.NPN
    assert requests[1].parameters.polarity is polarity_t.PNP


def test_no_non_npn_semantics_can_collapse_to_npn_request():
    npn = resolve_transistor_symbol("bjt", polarity=polarity_t.NPN)
    alternatives = (
        resolve_transistor_symbol("bjt", polarity=polarity_t.PNP),
        resolve_transistor_symbol("darlington", polarity=polarity_t.NPN),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
        ),
        resolve_transistor_symbol("jfet", channel=channel_t.N),
        resolve_transistor_symbol("igbt", channel=channel_t.N),
        resolve_transistor_symbol("scr"),
        resolve_transistor_symbol("triac"),
    )
    assert all(item != npn for item in alternatives)


@pytest.mark.parametrize(
    ("field", "value", "error"),
    (
        ("base_count", 0, ValueError),
        ("base_count", 6, ValueError),
        ("collector_count", 4, ValueError),
        ("emitter_count", 4, ValueError),
        ("emitter_count", True, TypeError),
        ("collector_count", 1.5, TypeError),
    ),
)
def test_bjt_terminal_multiplicity_is_typed_and_bounded(field, value, error):
    arguments = {field: value}
    with pytest.raises(error):
        bjt_symbol_parameters_t(polarity_t.NPN, **arguments)


def test_multiple_bjt_terminals_produce_deterministic_distinct_bounded_plans():
    single = resolve_transistor_symbol("bjt", polarity=polarity_t.NPN)
    multiple = resolve_transistor_symbol(
        "bjt",
        polarity=polarity_t.NPN,
        base_count=3,
        collector_count=2,
        emitter_count=3,
    )
    multiple_plan = compose(multiple)
    assert multiple_plan == compose(multiple)
    assert multiple_plan != compose(single)
    assert len(multiple_plan.primitives) > len(compose(single).primitives)
    validate_primitive_bounds(multiple_plan.primitives, BOUNDS)


def test_each_multiple_emitter_keeps_polarity_specific_arrow_geometry():
    npn = resolve_transistor_symbol("bjt", polarity=polarity_t.NPN, emitter_count=3)
    pnp = resolve_transistor_symbol("bjt", polarity=polarity_t.PNP, emitter_count=3)
    assert compose(npn) != compose(pnp)
    assert len(compose(npn).primitives) == len(compose(pnp).primitives)


def test_bjt_terminal_counts_cannot_leak_into_fet_resolution():
    with pytest.raises(ValueError, match="invalid for non-BJT"):
        resolve_transistor_symbol(
            "mosfet",
            channel=channel_t.N,
            mode=fet_mode_t.ENHANCEMENT,
            emitter_count=2,
        )


@pytest.mark.parametrize("gate_count", (0, 4, True, 1.5))
def test_insulated_gate_count_is_typed_and_bounded(gate_count):
    error = TypeError if isinstance(gate_count, (bool, float)) else ValueError
    with pytest.raises(error):
        mosfet_symbol_parameters_t(channel_t.N, fet_mode_t.ENHANCEMENT, gate_count)


def test_multiple_mosfet_gates_are_independent_deterministic_geometry():
    single = resolve_transistor_symbol(
        "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
    )
    double = resolve_transistor_symbol(
        "mosfet",
        channel=channel_t.N,
        mode=fet_mode_t.ENHANCEMENT,
        gate_count=2,
    )
    triple = resolve_transistor_symbol(
        "mosfet",
        channel=channel_t.N,
        mode=fet_mode_t.ENHANCEMENT,
        gate_count=3,
    )
    assert compose(single) != compose(double) != compose(triple)
    assert compose(triple) == compose(triple)
    # A single gate is one L path; each extra gate section adds a lead and plate.
    assert len(compose(double).primitives) == len(compose(single).primitives) + 3
    assert len(compose(triple).primitives) == len(compose(single).primitives) + 5
    validate_primitive_bounds(compose(triple).primitives, BOUNDS)


def test_insulated_gate_count_is_rejected_for_devices_without_insulated_gates():
    with pytest.raises(ValueError, match="invalid for BJT"):
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN, gate_count=2)
    with pytest.raises(ValueError, match="invalid for JFET"):
        resolve_transistor_symbol("jfet", channel=channel_t.N, gate_count=2)


@pytest.mark.parametrize(
    "function,polarisation",
    (
        (capacitor_function_t.FIXED, capacitor_polarisation_t.NON_POLARISED),
        (capacitor_function_t.FIXED, capacitor_polarisation_t.POLARISED),
        (capacitor_function_t.VARIABLE, capacitor_polarisation_t.NON_POLARISED),
        (capacitor_function_t.TRIMMER, capacitor_polarisation_t.NON_POLARISED),
    ),
)
def test_capacitor_forms_are_explicit_and_visually_distinct(function, polarisation):
    request = resolve_capacitor_symbol(function, polarisation)
    assert isinstance(request, supported_symbol_request_t)
    assert compose(request)


def test_invalid_polarised_adjustable_capacitors_fail():
    for function in (capacitor_function_t.VARIABLE, capacitor_function_t.TRIMMER):
        with pytest.raises(ValueError):
            resolve_capacitor_symbol(function, capacitor_polarisation_t.POLARISED)


def test_unknown_symbol_selector_fails_without_fallback():
    with pytest.raises(ValueError):
        resolve_transistor_symbol("unknown")


def test_all_shipped_diode_and_transistor_labels_have_typed_requests():
    seen = set()
    for path in Path("tests/fixtures/jobs").glob("*.json"):
        job = decode_schema_v1(json.loads(path.read_text(encoding="utf-8")))
        for label in job.labels:
            if label is not None and label.kind in {"diode", "transistor"}:
                assert isinstance(label.symbol, supported_symbol_request_t)
                parameters = label.symbol.parameters
                selectors: tuple[str, ...] = ()
                if isinstance(parameters, bjt_symbol_parameters_t):
                    selectors = (parameters.polarity.value,)
                elif isinstance(parameters, mosfet_symbol_parameters_t):
                    selectors = (parameters.channel.value, parameters.mode.value)
                elif isinstance(
                    parameters, (jfet_symbol_parameters_t, igbt_symbol_parameters_t)
                ):
                    selectors = (parameters.channel.value,)
                elif isinstance(parameters, diode_symbol_parameters_t):
                    selectors = (parameters.directionality.value,)
                seen.add((label.kind, label.subtype, *selectors))
    assert seen == {
        ("diode", value, "unidirectional")
        for value in (
            "standard",
            "rectifier",
            "signal",
            "fast_recovery",
            "zener",
            "schottky",
            "led",
            "photodiode",
            "tvs",
            "varactor",
        )
    } | {
        ("diode", "tvs", "bidirectional"),
        ("transistor", "bjt", "npn"),
        ("transistor", "bjt", "pnp"),
        ("transistor", "darlington", "npn"),
        ("transistor", "darlington", "pnp"),
        ("transistor", "mosfet", "n", "enhancement"),
        ("transistor", "mosfet", "p", "enhancement"),
        ("transistor", "jfet", "n"),
        ("transistor", "igbt", "n"),
        ("transistor", "scr"),
        ("transistor", "triac"),
    }


def test_all_composed_geometry_is_finite_and_inside_bounds_including_strokes():
    requests = [
        resolve_diode_symbol("standard"),
        resolve_diode_symbol("zener"),
        resolve_diode_symbol("schottky"),
        resolve_diode_symbol("led"),
        resolve_diode_symbol("photodiode"),
        resolve_diode_symbol("varactor"),
        resolve_diode_symbol("tvs", directionality_t.BIDIRECTIONAL),
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN),
        resolve_transistor_symbol("bjt", polarity=polarity_t.PNP),
        resolve_transistor_symbol("darlington", polarity=polarity_t.NPN),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.DEPLETION
        ),
        resolve_transistor_symbol("jfet", channel=channel_t.N),
        resolve_transistor_symbol("igbt", channel=channel_t.N),
        resolve_transistor_symbol("scr"),
        resolve_transistor_symbol("triac"),
    ]
    for request in requests:
        plan = compose(request)
        validate_primitive_bounds(plan.primitives, BOUNDS)
        assert all(BOUNDS.contains(primitive_bounds(item)) for item in plan.primitives)


@pytest.mark.parametrize("bounds", (rect_t(0, 0, 0.5, 0.5), rect_t(0, 0, 1, 1)))
def test_unusable_bounds_fail_deterministically(bounds):
    request = resolve_diode_symbol("standard")
    with pytest.raises(ValueError, match="too small"):
        SYMBOL_COMPOSERS.resolve(request.composer_id)(request.parameters, bounds)


def test_composer_rejects_wrong_parameter_record():
    diode = resolve_diode_symbol("standard")
    bjt = resolve_transistor_symbol("bjt", polarity=polarity_t.NPN)
    with pytest.raises(TypeError):
        SYMBOL_COMPOSERS.resolve(diode.composer_id)(bjt.parameters, BOUNDS)


def test_resistor_body_is_one_closed_outline():
    # An open polyline left a notch where its ends met.
    body = [
        item
        for item in compose_resistor(
            fixed_symbol_parameters_t(), rect_t(0.0, 0.0, 40.0, 40.0)
        ).primitives
        if isinstance(item, rectangle_t)
    ]
    assert len(body) == 1 and body[0].stroke is not None
