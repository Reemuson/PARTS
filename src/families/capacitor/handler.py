"""Capacitor-family presentation, appearance, polarity and illustration policy.

The family decides component meaning; package composers own construction:

- Polarity convention by technology: aluminium electrolytic, polymer and
  supercapacitors mark the *negative* terminal with a stripe; tantalum marks
  the *positive* terminal with a band. The stripe/band is drawn only on bodies
  that carry one (radial can, box, axial can, moulded chip).
- Polarised parts show ``+`` and ``−`` lead captions; non-polarised parts show
  none.
- Generic dipped ceramics may show a calculated capacitance code. Physical
  marking data takes precedence.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

from src.packages.materials import CERAMIC, CERAMIC_INK, TIN_LEAD
from src.config.models import capacitor_label_t
from src.drawing.primitives import text_run_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.core.fonts import load_regular_font
from src.families.captions import PIN_CAPTION_SIZE, prepare_pin_caption
from src.planning.text_markup import knockout
from src.families.api import (
    DETAILED_LAYOUT,
    illustration_regions,
    illustration_split_t,
    scale_strokes,
)
from src.families.api import family_label_t, family_layout_t
from src.families.capacitor.encodings import capacitance_code
from src.families.models import printed_text_marking_t, quantity_t
from src.packages.annotations import (
    MIN_BODY_MARKING_SIZE,
    axial_appearance_t,
    body_lead_appearance_t,
    body_termination_appearance_t,
    package_annotation_t,
    polarity_band_t,
    prepared_text_t,
    surface_finish_t,
    terminal_caption_t,
)
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.helpers.placement import centred_prepared_text, scaled_to_fit
from src.packages.models import (
    package_definition_kind_t,
    resolved_package_instance_t,
    text_only_package_t,
)
from src.packages.visual_profiles import (
    nominal_package_profile,
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import illustration_plan_t, package_primitive_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import (
    capacitor_function_t,
    capacitor_polarisation_t,
    capacitor_technology_t,
    drawable_package_instance,
    format_quantity,
    label_content_t,
)
from src.presentation.presenters import present_capacitor
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import approved_no_symbol_t, supported_symbol_request_t

BLACK = colour_t(0.0, 0.0, 0.0)
SILVER = TIN_LEAD
LIGHT_STRIPE = colour_t(0.82, 0.82, 0.85)
TANTALUM_BAND = colour_t(0.40, 0.22, 0.08)
# Calculated reference code: specification size (docs/visual-design.md §2).
CODE_SIZE = 5.4
MARKING_SIZE = 6.0
_MARKING_LANE_FRACTION = 0.10
_CAPACITOR_SPLIT = illustration_split_t(0.52, 0.32, 0.90)
_RADIAL_CAN_SPLIT = illustration_split_t(0.44, 0.40, 1.0)
# Body colours per package default colour, chosen per technology below.
_BODY_COLOURS = {
    "tan": CERAMIC,  # established ceramic disc colour
    "black": colour_t(0.16, 0.16, 0.19),  # electrolytic sleeve
    "blue": colour_t(0.18, 0.33, 0.68),  # film box / axial sleeve
    "natural": colour_t(0.93, 0.93, 0.90),
    "metallic": SILVER,
}
# Legacy dipped-ceramic ink (#c27f49) for the established tan body (#e2ad58).
_CERAMIC_INK = CERAMIC_INK
_DIPPED_COMPOSERS = frozenset({"capacitor-disc", "capacitor-bead"})
# Documented small-package enlargement for dipped ceramics so on-body codes
# stay legible (docs/visual-design.md §6).
DIPPED_ENLARGEMENT = Decimal("1.5")
_MLCC_BODY = colour_t(0.78, 0.63, 0.45)
_TANTALUM_BODY = colour_t(0.93, 0.74, 0.22)
_STRIPED_COMPOSERS = frozenset(
    {"radial-can", "box", "axial-cylindrical", "two-terminal-smd"}
)
_SUPPORTED_COMPOSERS = _STRIPED_COMPOSERS | {"capacitor-disc", "capacitor-bead"}
_NEGATIVE_MARKED = frozenset(
    {
        capacitor_technology_t.ALUMINIUM_ELECTROLYTIC,
        capacitor_technology_t.SUPERCAPACITOR,
    }
)


class capacitor_family_handler_t:
    family_id = "capacitor"
    layout = DETAILED_LAYOUT

    def layout_for(self, label: family_label_t) -> family_layout_t:
        return self.layout

    def present(self, label: family_label_t) -> label_content_t:
        if not isinstance(label, capacitor_label_t):
            raise TypeError("capacitor handler requires a capacitor label")
        content = present_capacitor(label)
        if (
            label.part_number is None
            and content.capacitor_identity is not None
            and content.capacitor_identity.function is capacitor_function_t.FIXED
        ):
            tolerance = label.spec.values.get("tolerance")
            title = content.title
            if isinstance(tolerance, quantity_t):
                tolerance_text = f"\u00b1{format_quantity(tolerance)}"
                title = f"{title} {knockout(tolerance_text)}"
            specification_lines = content.specification_lines
        else:
            title = content.title
            specification_lines = _knockout_tolerance(content.specification_lines)
        return replace(
            content,
            title=title,
            secondary_text=_secondary_text(content, label),
            specification_lines=specification_lines,
        )

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float = 1.0,
    ) -> tuple[illustration_plan_t, ...]:
        if not isinstance(label, capacitor_label_t):
            raise TypeError("capacitor handler requires a capacitor label")
        instance = drawable_package_instance(label)
        split = (
            _RADIAL_CAN_SPLIT
            if instance is not None and instance.composer_id.value == "radial-can"
            else _CAPACITOR_SPLIT
        )
        symbol_bounds, package_bounds = illustration_regions(bounds, split)
        plans: list[illustration_plan_t] = []
        if isinstance(label.symbol, supported_symbol_request_t):
            plans.append(
                scale_strokes(
                    SYMBOL_COMPOSERS.resolve(label.symbol.composer_id)(
                        label.symbol.parameters, symbol_bounds
                    ),
                    layout_scale,
                    symbol_bounds,
                )
            )
        elif not isinstance(label.symbol, approved_no_symbol_t):
            raise TypeError("unresolved capacitor symbol result")
        marking = label.spec.marking
        generic_ceramic = (
            marking is None
            and instance is not None
            and instance.composer_id.value in _DIPPED_COMPOSERS
            and _technology(label)
            in {
                capacitor_technology_t.CERAMIC,
                capacitor_technology_t.CERAMIC_MULTILAYER,
            }
        )
        code = (
            None
            if isinstance(marking, printed_text_marking_t)
            else _reference_code(
                label,
                font_name,
                metrics,
                package_bounds.width,
                CODE_SIZE * layout_scale,
                compact_pf=generic_ceramic,
            )
        )
        lane_height = bounds.height * _MARKING_LANE_FRACTION
        outside = None if generic_ceramic else code
        package = None
        if instance is not None:
            package, fallback = _compose_package(
                label,
                instance,
                replace(package_bounds, bottom=package_bounds.bottom + lane_height),
                font_name,
                metrics,
                code if generic_ceramic else None,
                layout_scale,
            )
            if fallback is not None:
                outside = fallback
        if outside is not None:
            outside = scaled_to_fit(
                replace(outside, style=replace(outside.style, fill=fill_t(BLACK))),
                package_bounds.width - 2.0,
                lane_height - 0.5,
            )
            run = centred_prepared_text(
                outside,
                point_t(
                    package_bounds.left + package_bounds.width / 2.0,
                    package_bounds.bottom + lane_height / 2.0,
                ),
            )
            plans.append(package_primitive_plan_t((run,)))
        if package is not None:
            plans.append(package)
        return tuple(plans)


def _secondary_text(content: label_content_t, label: capacitor_label_t) -> str:
    """Classification and badges, plus a fixed-size package designation.

    Parametric bodies (disc, bead, radial can, box, axial) are drawn to their
    dimensions, so their generic designation adds nothing.
    """
    # Legacy reversed (white-on-black) dielectric/class tags.
    parts = [
        content.component_classification or "",
        *(knockout(badge) for badge in content.badges),
    ]
    record = label.package_instance
    if isinstance(record, text_only_package_t):
        parts.append(record.printable_designation.value)
    instance = drawable_package_instance(label)
    if (
        instance is not None
        and instance.definition.kind is not package_definition_kind_t.PARAMETRIC
    ):
        parts.append(instance.definition.printable_designation.value)
    return "  ".join(part for part in parts if part)


def _knockout_tolerance(lines: tuple[str, ...]) -> tuple[str, ...]:
    """Show the capacitance tolerance as a legacy knockout tag."""
    if not lines or not lines[0].startswith("C = "):
        return lines
    first = lines[0]
    index = first.find(" ±")
    if index < 0:
        return lines
    return (first[: index + 1] + knockout(first[index + 1 :]), *lines[1:])


def _technology(label: capacitor_label_t) -> capacitor_technology_t:
    identity = present_capacitor(label).capacitor_identity
    assert identity is not None
    return identity.technology


def _is_polarised(label: capacitor_label_t) -> bool:
    identity = present_capacitor(label).capacitor_identity
    assert identity is not None
    return identity.polarisation is capacitor_polarisation_t.POLARISED


def _compose_package(
    label: capacitor_label_t,
    instance: resolved_package_instance_t,
    bounds: rect_t,
    font: str,
    metrics: font_metrics_t,
    calculated_marking: prepared_text_t | None = None,
    layout_scale: float = 1.0,
) -> tuple[package_primitive_plan_t, prepared_text_t | None]:
    composer_id = instance.composer_id.value
    if composer_id not in _SUPPORTED_COMPOSERS:
        raise ValueError("package is incompatible with capacitor-family semantics")
    technology = _technology(label)
    annotation = package_annotation_t(
        _captions(label, instance, font, metrics, layout_scale),
        polarity_band=_polarity_band(label, instance, technology),
        body_marking=(
            _body_marking(label, instance, technology, font, metrics)
            if calculated_marking is None
            else calculated_marking
        ),
        calculated_body_marking=calculated_marking is not None,
    )
    physical = (
        # Chips use the same larger chip profile as SMD resistors.
        package_visual_profile_t("capacitor-chip", Decimal("8"), Decimal("2"))
        if composer_id == "two-terminal-smd"
        else nominal_package_profile(layout_scale, DIPPED_ENLARGEMENT)
        if composer_id in _DIPPED_COMPOSERS
        else package_visual_profile_t("package-miniature", Decimal("4.5"), Decimal("1"))
    )
    profile: package_visual_profile_t | axial_visual_profile_t = physical
    if composer_id == "axial-cylindrical":
        profile = axial_visual_profile_t(physical, Decimal("0.65"), Decimal("0.12"))
    composer = PACKAGE_COMPOSERS.resolve(instance.composer_id)
    appearance = _appearance(instance, technology)
    plan = composer(instance, appearance, annotation, bounds, profile)
    marking = annotation.body_marking
    if marking is None:
        return plan, None
    runs = tuple(
        item
        for item in plan.primitives
        if isinstance(item, text_run_t)
        and item.text == marking.text
        and (
            annotation.calculated_body_marking or item.style.fill == marking.style.fill
        )
        and item.style.font_size < MIN_BODY_MARKING_SIZE
    )
    if not runs:
        return plan, None
    return (
        package_primitive_plan_t(
            tuple(item for item in plan.primitives if item not in runs)
        ),
        marking,
    )


def _body_colour(
    instance: resolved_package_instance_t, technology: capacitor_technology_t
) -> colour_t:
    if instance.composer_id.value == "two-terminal-smd":
        if technology is capacitor_technology_t.TANTALUM:
            return _TANTALUM_BODY
        return _MLCC_BODY
    if technology is capacitor_technology_t.TANTALUM:
        return _TANTALUM_BODY
    return _BODY_COLOURS[instance.body_colour.value]


def _appearance(
    instance: resolved_package_instance_t, technology: capacitor_technology_t
):
    body = _body_colour(instance, technology)
    composer_id = instance.composer_id.value
    if composer_id == "two-terminal-smd":
        return body_termination_appearance_t(body, SILVER)
    if composer_id == "axial-cylindrical":
        return axial_appearance_t(
            body, SILVER, surface_finish_t(instance.finish.value), instance.material
        )
    if composer_id in _DIPPED_COMPOSERS:
        return body_lead_appearance_t(body, SILVER, _dipped_ink(body))
    return body_lead_appearance_t(body, SILVER)


def _dipped_ink(body: colour_t) -> colour_t:
    """Rim and coating-sleeve colour of a dipped ceramic (legacy ink)."""
    if body == _BODY_COLOURS["tan"]:
        return _CERAMIC_INK
    return colour_t(body.red * 0.7, body.green * 0.7, body.blue * 0.7)


def _terminal_with(label: capacitor_label_t, function: str):
    instance = drawable_package_instance(label)
    assert instance is not None
    for assignment in label.pinout:
        if assignment.function == function:
            return next(
                item.terminal_id
                for item in instance.topology.terminals
                if item.terminal_id.value == assignment.terminal
            )
    raise ValueError(f"polarised capacitor pinout has no {function!r} terminal")


def _polarity_band(
    label: capacitor_label_t,
    instance: resolved_package_instance_t,
    technology: capacitor_technology_t,
) -> polarity_band_t | None:
    if not _is_polarised(label) or instance.composer_id.value not in _STRIPED_COMPOSERS:
        return None
    if technology is capacitor_technology_t.TANTALUM:
        return polarity_band_t(_terminal_with(label, "+"), TANTALUM_BAND)
    if technology in _NEGATIVE_MARKED:
        return polarity_band_t(_terminal_with(label, "-"), LIGHT_STRIPE)
    return None


def _captions(
    label: capacitor_label_t,
    instance: resolved_package_instance_t,
    font: str,
    metrics: font_metrics_t,
    layout_scale: float = 1.0,
) -> tuple[terminal_caption_t, ...]:
    if not _is_polarised(label):
        return ()
    # Captions use the regular face; check the minus glyph there.
    minus = "−" if metrics.has_glyph("−", load_regular_font()) else "-"
    terminals = {
        item.terminal_id.value: item.terminal_id for item in instance.topology.terminals
    }
    captions = [
        terminal_caption_t(
            terminals[assignment.terminal],
            prepare_pin_caption(
                minus if assignment.function == "-" else assignment.function,
                font,
                metrics,
                PIN_CAPTION_SIZE * layout_scale,
            ),
        )
        for assignment in label.pinout
    ]
    return tuple(captions)


def _body_marking(
    label: capacitor_label_t,
    instance: resolved_package_instance_t,
    technology: capacitor_technology_t,
    font: str,
    metrics: font_metrics_t,
) -> prepared_text_t | None:
    marking = label.spec.marking
    if not isinstance(marking, printed_text_marking_t):
        return None
    body = _body_colour(instance, technology)
    return _prepared(marking.text, font, MARKING_SIZE, metrics, _contrast_ink(body))


def _contrast_ink(body: colour_t) -> colour_t:
    luminance = 0.299 * body.red + 0.587 * body.green + 0.114 * body.blue
    return colour_t(0.95, 0.95, 0.95) if luminance < 0.5 else colour_t(0.1, 0.1, 0.1)


def _reference_code(
    label: capacitor_label_t,
    font: str,
    metrics: font_metrics_t,
    width: float,
    nominal: float = 5.4,
    *,
    compact_pf: bool = False,
) -> prepared_text_t | None:
    capacitance = label.spec.values.get("capacitance")
    tolerance = label.spec.values.get("tolerance")
    if not isinstance(capacitance, quantity_t):
        return None
    code = capacitance_code(
        capacitance,
        tolerance if isinstance(tolerance, quantity_t) else None,
        compact_pf=compact_pf,
    )
    if code is None:
        return None
    size = nominal
    while metrics.text_width(code, font, size) > width and size > 4.0:
        size -= 0.5
    return _prepared(code, font, size, metrics, BLACK)


def _prepared(
    text: str, font: str, size: float, metrics: font_metrics_t, colour: colour_t
) -> prepared_text_t:
    ascent, descent = metrics.ascent_descent(font, size)
    return prepared_text_t(
        text,
        metrics.text_width(text, font, size),
        ascent - descent,
        text_style_t(font, size, fill_t(colour)),
        -descent,
    )


CAPACITOR_FAMILY = capacitor_family_handler_t()
