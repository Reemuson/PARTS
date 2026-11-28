"""Capacitor-family presentation, appearance, polarity and illustration policy.

The family decides component meaning; package composers own construction:

- Polarity convention by technology: aluminium electrolytic, polymer and
  supercapacitors mark the *negative* terminal with a stripe; tantalum marks
  the *positive* terminal with a band. The stripe/band is drawn only on bodies
  that carry one (radial can, box, axial can, moulded chip).
- Polarised parts show ``+`` and ``−`` lead captions; non-polarised parts show
  none.
- The body shows only an actual printed marking (``spec.marking``). The
  calculated capacitance code is a separate reference row.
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
    scale_strokes,
)
from src.families.api import family_label_t, family_layout_t
from src.families.capacitor.encodings import capacitance_code
from src.families.models import printed_text_marking_t, quantity_t
from src.packages.annotations import (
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
from src.packages.models import (
    package_definition_kind_t,
    resolved_package_instance_t,
    text_only_package_t,
)
from src.packages.visual_profiles import (
    legacy_package_profile,
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import illustration_plan_t, package_primitive_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import (
    capacitor_polarisation_t,
    capacitor_technology_t,
    drawable_package_instance,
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
GAP = 2.0
# External annotation distinguishing calculated codes from confirmed markings.
REFERENCE_TEXT = "REF."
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
        return replace(
            content,
            secondary_text=_secondary_text(content, label),
            specification_lines=_knockout_tolerance(content.specification_lines),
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
        symbol_bounds, package_bounds = illustration_regions(bounds)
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
        code = _reference_code(
            label, font_name, metrics, bounds.width, CODE_SIZE * layout_scale
        )
        instance = drawable_package_instance(label)
        marking = label.spec.marking
        # Marking provenance (docs/visual-design.md §7):
        # printed -> confirmed marking on the body, no reference code;
        # unspecified on a dipped ceramic -> calculated code on the body as a
        #   generic identification, with an external REF. label;
        # otherwise (unmarked body, or other bodies) -> external REF. + code.
        reference_on_body = (
            code is not None
            and marking is None
            and instance is not None
            and instance.composer_id.value in _DIPPED_COMPOSERS
        )
        if isinstance(marking, printed_text_marking_t) or reference_on_body:
            code_for_row = None
        else:
            code_for_row = code
        reference = prepare_pin_caption(
            REFERENCE_TEXT, font_name, metrics, PIN_CAPTION_SIZE * layout_scale
        )
        if code_for_row is not None:
            row_height = max(code_for_row.height, reference.height) + GAP
            plans.append(
                _code_row(
                    reference,
                    code_for_row,
                    rect_t(
                        package_bounds.left,
                        package_bounds.bottom,
                        package_bounds.width,
                        row_height,
                    ),
                )
            )
            package_bounds = rect_t(
                package_bounds.left,
                package_bounds.bottom + row_height,
                package_bounds.width,
                package_bounds.height - row_height,
            )
        if instance is not None:
            plans.append(
                _compose_package(
                    label,
                    instance,
                    package_bounds,
                    font_name,
                    metrics,
                    (code, reference) if reference_on_body and code else None,
                    layout_scale,
                )
            )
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
    reference: tuple[prepared_text_t, prepared_text_t] | None = None,
    layout_scale: float = 1.0,
) -> illustration_plan_t:
    """``reference`` is (calculated code, ``REF.`` label) for on-body use."""
    composer_id = instance.composer_id.value
    if composer_id not in _SUPPORTED_COMPOSERS:
        raise ValueError("package is incompatible with capacitor-family semantics")
    technology = _technology(label)
    annotation = package_annotation_t(
        _captions(label, instance, font, metrics, layout_scale),
        polarity_band=_polarity_band(label, instance, technology),
        body_marking=(
            _body_marking(label, instance, technology, font, metrics)
            if reference is None
            else _on_body_ink(reference[0], _body_colour(instance, technology))
        ),
        reference_label=None if reference is None else reference[1],
    )
    physical = (
        # Chips use the same larger chip profile as SMD resistors.
        package_visual_profile_t("capacitor-chip", Decimal("8"), Decimal("2"))
        if composer_id == "two-terminal-smd"
        else legacy_package_profile(layout_scale, DIPPED_ENLARGEMENT)
        if composer_id in _DIPPED_COMPOSERS
        else package_visual_profile_t("package-miniature", Decimal("4.5"), Decimal("1"))
    )
    profile: package_visual_profile_t | axial_visual_profile_t = physical
    if composer_id == "axial-cylindrical":
        profile = axial_visual_profile_t(physical, Decimal("0.65"), Decimal("0.12"))
    return PACKAGE_COMPOSERS.resolve(instance.composer_id)(
        instance, _appearance(instance, technology), annotation, bounds, profile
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


def _on_body_ink(text: prepared_text_t, body: colour_t) -> prepared_text_t:
    return replace(text, style=replace(text.style, fill=fill_t(_contrast_ink(body))))


def _reference_code(
    label: capacitor_label_t,
    font: str,
    metrics: font_metrics_t,
    width: float,
    nominal: float = 5.4,
) -> prepared_text_t | None:
    capacitance = label.spec.values.get("capacitance")
    tolerance = label.spec.values.get("tolerance")
    if not isinstance(capacitance, quantity_t):
        return None
    code = capacitance_code(
        capacitance, tolerance if isinstance(tolerance, quantity_t) else None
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


def _code_row(
    reference: prepared_text_t, code: prepared_text_t, bounds: rect_t
) -> package_primitive_plan_t:
    """External ``REF.`` + calculated code, centred on one row."""
    width = reference.width + GAP + code.width
    height = max(reference.height, code.height)
    left = bounds.left + (bounds.width - width) / 2.0
    bottom = bounds.bottom + GAP / 2.0
    runs = []
    for item in (reference, code):
        item_bottom = bottom + (height - item.height) / 2.0
        runs.append(
            text_run_t(
                item.text,
                point_t(left, item_bottom + item.baseline_from_bottom),
                rect_t(left, item_bottom, item.width, item.height),
                item.style,
            )
        )
        left += item.width + GAP
    return package_primitive_plan_t(tuple(runs))


CAPACITOR_FAMILY = capacitor_family_handler_t()
