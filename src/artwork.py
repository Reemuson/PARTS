"""Public standalone package and schematic artwork, contract version 1."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Literal, Mapping

from src.api import analyze_label
from src.core.diagnostics import validation_report_t
from src.drawing.primitives import (
    primitive_bounds,
    primitive_t,
    rectangle_t,
    text_run_t,
)
from src.drawing.svg import render_svg, svg_text_error_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.models import package_definition_t, two_terminal_smd_geometry_t
from src.packages.reference_artwork import reference_package_label
from src.packages.resolution import package_geometry_fields
from src.planning.geometry import expand_rect, rect_t
from src.planning.models import package_primitive_plan_t
from src.symbols.catalogue import SYMBOL_CATALOGUE
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import (
    capacitor_function_t,
    capacitor_polarisation_t,
    channel_t,
    diode_junction_t,
    directionality_t,
    fet_mode_t,
    polarity_t,
    symbol_id_t,
    symbol_result_t,
    supported_symbol_request_t,
)
from src.symbols.resolution import (
    DUAL_DIODE_SUBTYPES,
    resolve_capacitor_symbol,
    resolve_diode_symbol,
    resolve_resistor_symbol,
    resolve_transistor_symbol,
)

ARTWORK_VERSION = 1


class artwork_error_t(ValueError):
    """A rejected artwork request. Use code and path for application logic."""

    def __init__(
        self,
        code: str,
        path: str,
        message: str,
        report: validation_report_t | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.path = path
        self.report = report

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "path": self.path,
            "message": str(self),
            "diagnostics": []
            if self.report is None
            else self.report.to_dict()["diagnostics"],
        }


@dataclass(frozen=True, slots=True)
class artwork_t:
    """One self-contained SVG document with declared viewport dimensions."""

    id: str
    kind: Literal["package", "symbol"]
    width: float
    height: float
    unit: Literal["px", "mm"]
    svg: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "artwork_version": ARTWORK_VERSION,
            "id": self.id,
            "kind": self.kind,
            "width": self.width,
            "height": self.height,
            "unit": self.unit,
            "media_type": "image/svg+xml",
            "svg": self.svg,
        }


def list_packages() -> list[dict[str, Any]]:
    """Discover canonical package IDs, including text-only entries."""
    catalogue = SHIPPED_PACKAGE_CATALOGUE
    records = []
    for definition in catalogue.definitions:
        policy = definition.refinement_policy
        records.append(
            {
                "id": definition.package_id.value,
                "designation": definition.printable_designation.value,
                "aliases": sorted(
                    alias.value
                    for alias in catalogue.aliases
                    if alias.canonical_id == definition.package_id
                ),
                "renderable": True,
                "scaling": ["fit", "physical"] if _physical(definition) else ["fit"],
                "terminals": [
                    terminal.terminal_id.value
                    for terminal in definition.topology.terminals
                ],
                "configuration": {
                    "format": "parts-job-v1-label",
                    "reference": reference_package_label(definition),
                    "package_fields": sorted(
                        package_geometry_fields(definition.geometry_kind)
                    )
                    if policy.allow_geometry
                    else [],
                    "material": policy.allow_material,
                    "finish": policy.allow_finish,
                    "geometry_required": policy.require_geometry,
                },
            }
        )
    records.extend(
        {
            "id": entry.package_id.value,
            "designation": entry.printable_designation.value,
            "aliases": [],
            "renderable": False,
            "scaling": [],
            "terminals": [],
            "configuration": None,
        }
        for entry in catalogue.text_only_records
    )
    return sorted(records, key=lambda item: item["id"])


def _choices(
    values: type[polarity_t]
    | type[channel_t]
    | type[fet_mode_t]
    | type[diode_junction_t],
) -> dict[str, Any]:
    choices = [item.value for item in values]
    return {"type": "string", "enum": choices, "default": choices[0]}


def _count(maximum: int) -> dict[str, Any]:
    return {"type": "integer", "minimum": 1, "maximum": maximum, "default": 1}


def _symbol_fields(symbol_id: str) -> dict[str, dict[str, Any]]:
    family, subtype = symbol_id.split(".", 1)
    if family == "diode" and subtype in DUAL_DIODE_SUBTYPES:
        return {"junction": _choices(diode_junction_t)}
    if family != "transistor":
        return {}
    if subtype in {"bjt", "darlington"}:
        return {
            "polarity": _choices(polarity_t),
            "base_count": _count(5),
            "collector_count": _count(3),
            "emitter_count": _count(3),
        }
    if subtype == "mosfet":
        return {
            "channel": _choices(channel_t),
            "mode": _choices(fet_mode_t),
            "gate_count": _count(3),
        }
    if subtype == "jfet":
        return {"channel": _choices(channel_t)}
    if subtype == "igbt":
        return {"channel": _choices(channel_t), "gate_count": _count(3)}
    return {}


def list_symbols() -> list[dict[str, Any]]:
    """Discover canonical symbol IDs and their independent configuration fields."""
    return [
        {
            "id": symbol_id,
            "family": symbol_id.split(".")[0],
            "scaling": ["fit"],
            "configuration": _symbol_fields(symbol_id),
        }
        for symbol_id in sorted(
            item.symbol_id.value for item in SYMBOL_CATALOGUE.definitions
        )
    ]


def _resolve_symbol(symbol_id: str, config: Mapping[str, Any]) -> symbol_result_t:
    family, subtype = symbol_id.split(".", 1)
    if family == "resistor":
        return resolve_resistor_symbol(subtype)
    if family == "diode":
        if subtype.startswith("tvs."):
            return resolve_diode_symbol("tvs", directionality_t(subtype.split(".")[1]))
        junction = (
            diode_junction_t(config["junction"]) if "junction" in config else None
        )
        return resolve_diode_symbol(subtype, junction=junction)
    if family == "capacitor":
        if subtype == "polarised":
            return resolve_capacitor_symbol(
                capacitor_function_t.FIXED, capacitor_polarisation_t.POLARISED
            )
        return resolve_capacitor_symbol(
            capacitor_function_t(subtype), capacitor_polarisation_t.NON_POLARISED
        )
    values = dict(config)
    for key, selector in (
        ("channel", channel_t),
        ("mode", fet_mode_t),
        ("polarity", polarity_t),
    ):
        if key in values:
            values[key] = selector(values[key])
    return resolve_transistor_symbol(subtype, **values)


def _object(configuration: Any) -> dict[str, Any]:
    if configuration is None:
        return {}
    if not isinstance(configuration, Mapping) or any(
        not isinstance(key, str) for key in configuration
    ):
        raise artwork_error_t("E_ARTWORK_CONFIG", "configuration", "Expected an object")
    return dict(configuration)


def _validate_id(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise artwork_error_t("E_ARTWORK_ID", "id", "Expected a catalogue ID")


def _fit_viewport(width: float | None, height: float | None) -> tuple[float, float]:
    values = []
    for name, value in (("width", width), ("height", height)):
        if value is None:
            value = 256
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not 1 <= value <= 4096
        ):
            raise artwork_error_t("E_ARTWORK_VIEWPORT", name, "Expected 1 to 4096 px")
        values.append(float(value))
    return values[0], values[1]


def render_symbol(
    symbol_id: str,
    *,
    configuration: Mapping[str, Any] | None = None,
    width: float | None = None,
    height: float | None = None,
) -> artwork_t:
    """Render one reference or configured symbol with uniform fit scaling."""
    _validate_id(symbol_id)
    try:
        SYMBOL_CATALOGUE.resolve(symbol_id_t(symbol_id))
    except KeyError as error:
        raise artwork_error_t("E_ARTWORK_ID", "id", "Unknown symbol ID") from error
    viewport = _fit_viewport(width, height)
    fields = _symbol_fields(symbol_id)
    supplied = _object(configuration)
    for key, value in supplied.items():
        field = fields.get(key)
        if field is None:
            raise artwork_error_t(
                "E_ARTWORK_CONFIG", f"configuration.{key}", "Unsupported selector"
            )
        if field["type"] == "integer":
            valid = type(value) is int and field["minimum"] <= value <= field["maximum"]
        else:
            valid = isinstance(value, str) and value in field["enum"]
        if not valid:
            raise artwork_error_t(
                "E_ARTWORK_CONFIG", f"configuration.{key}", "Invalid selector value"
            )
    values = {key: supplied.get(key, field["default"]) for key, field in fields.items()}
    request = _resolve_symbol(symbol_id, values)
    assert (
        isinstance(request, supported_symbol_request_t)
        and request.symbol_id.value == symbol_id
    )
    composer = SYMBOL_COMPOSERS.resolve(request.composer_id)
    plan = composer(request.parameters, rect_t(0, 0, 70, 59))
    return _render(symbol_id, "symbol", plan.primitives, viewport)


def _physical(definition: package_definition_t) -> bool:
    return definition.composer_id.value == "two-terminal-smd" and isinstance(
        definition.geometry, two_terminal_smd_geometry_t
    )


def render_package(
    package_id: str,
    *,
    configuration: Mapping[str, Any] | None = None,
    scaling: Literal["fit", "physical"] = "fit",
    width: float | None = None,
    height: float | None = None,
) -> artwork_t:
    """Render a catalogue package alone using its family artwork."""
    _validate_id(package_id)
    catalogue = SHIPPED_PACKAGE_CATALOGUE
    try:
        definition = catalogue.resolve(package_id)
    except KeyError as error:
        raise artwork_error_t("E_ARTWORK_ID", "id", "Unknown package ID") from error
    if not isinstance(definition, package_definition_t):
        raise artwork_error_t("E_ARTWORK_UNSUPPORTED", "id", "Package is text-only")
    if scaling == "fit":
        viewport = _fit_viewport(width, height)
    elif scaling == "physical" and _physical(definition):
        if width is not None or height is not None:
            raise artwork_error_t(
                "E_ARTWORK_VIEWPORT", "scaling", "Physical dimensions are intrinsic"
            )
        viewport = None
    else:
        raise artwork_error_t("E_ARTWORK_UNSUPPORTED", "scaling", "Unsupported scaling")

    canonical = definition.package_id.value
    label = (
        reference_package_label(definition)
        if configuration is None
        else _object(configuration)
    )
    raw_package = label.get("package", {})
    if not isinstance(raw_package, Mapping):
        raise artwork_error_t(
            "E_ARTWORK_CONFIG", "configuration.package", "Expected an object"
        )
    package = dict(raw_package)
    selected = package.get("id", canonical)
    try:
        matches = (
            isinstance(selected, str) and catalogue.resolve(selected) is definition
        )
    except KeyError:
        matches = False
    if not matches:
        raise artwork_error_t(
            "E_ARTWORK_CONFIG",
            "configuration.package.id",
            "Must identify the requested package",
        )
    label["package"] = package | {"id": canonical}
    analysis = analyze_label(label)
    if analysis.plan is None:
        raise artwork_error_t(
            "E_ARTWORK_CONFIG",
            "configuration",
            "Invalid package configuration",
            analysis.report,
        )
    for illustration in analysis.plan.illustrations:
        if isinstance(illustration, package_primitive_plan_t) and any(
            not isinstance(item, text_run_t) for item in illustration.primitives
        ):
            physical_scale = (
                _chip_mm_per_unit(definition, illustration) if viewport is None else 1.0
            )
            return _render(
                canonical, "package", illustration.primitives, viewport, physical_scale
            )
    raise artwork_error_t(
        "E_ARTWORK_UNSUPPORTED",
        "configuration",
        "This component has no drawable package",
    )


def _chip_mm_per_unit(
    definition: package_definition_t, illustration: package_primitive_plan_t
) -> float:
    # The two-terminal chip composer emits the opposed termination pads first.
    # Their outer edges give the known length even when captions enlarge the view.
    geometry = definition.geometry
    left, right = illustration.primitives[:2]
    assert isinstance(geometry, two_terminal_smd_geometry_t)
    assert isinstance(left, rectangle_t) and isinstance(right, rectangle_t)
    span = right.bounds.right - left.bounds.left
    return float(geometry.body_length_mm + 2 * geometry.pad_width_mm) / span


def _render(
    canonical: str,
    kind: Literal["package", "symbol"],
    primitives: tuple[primitive_t, ...],
    viewport: tuple[float, float] | None,
    mm_per_unit: float = 1.0,
) -> artwork_t:
    boxes = [primitive_bounds(item) for item in primitives]
    left, bottom = min(box.left for box in boxes), min(box.bottom for box in boxes)
    right, top = max(box.right for box in boxes), max(box.top for box in boxes)
    bounds = rect_t(left, bottom, right - left, top - bottom)
    bounds = expand_rect(bounds, max(bounds.width, bounds.height) * 0.04)
    unit: Literal["px", "mm"] = "px" if viewport is not None else "mm"
    width, height = viewport or (
        bounds.width * mm_per_unit,
        bounds.height * mm_per_unit,
    )
    assert isfinite(width) and isfinite(height)
    try:
        svg = render_svg(primitives, bounds, width, height, unit)
    except svg_text_error_t as error:
        raise artwork_error_t(
            "E_ARTWORK_CONFIG", "configuration", str(error)
        ) from error
    return artwork_t(canonical, kind, width, height, unit, svg)
