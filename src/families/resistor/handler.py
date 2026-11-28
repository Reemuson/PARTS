"""Resistor-family planning policy and specialised illustration ownership."""

from decimal import Decimal

from src.packages.materials import TIN_LEAD
from src.config.models import resistor_label_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.families.api import family_label_t, family_layout_t, text_mode_t
from src.families.resistor.composer import (
    compose_axial_resistor_illustration,
    compose_melf_resistor_illustration,
    compose_resistor_illustration,
    compose_smd_code_row,
    compose_smd_resistor_illustration,
    prepared_resistor_illustration_t,
    prepared_smd_code_t,
)
from src.families.resistor.encodings import calculate_resistor_encodings
from src.families.resistor.illustration import build_resistor_illustration_content
from src.families.resistor.models import printed_marking_t, smd_code_scheme_t
from src.families.resistor.presentation import present_resistor
from src.packages.annotations import cylindrical_appearance_t
from src.packages.models import package_material_t, resolved_package_instance_t
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import drawable_package_instance, label_content_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import approved_no_symbol_t, supported_symbol_request_t

BLACK = colour_t(0.0, 0.0, 0.0)
SILVER = TIN_LEAD
SMD_MARKING_GREY = colour_t(0.85, 0.85, 0.85)
BODY_COLOURS = {
    "black": BLACK,
    "blue": colour_t(0.12, 0.25, 0.75),
    "metallic": SILVER,
    "natural": colour_t(0.95, 0.95, 0.95),
    "tan": colour_t(0.7, 0.5, 0.3),
}
CODE_FONT_SIZE = 7.0
MINIMUM_CODE_FONT_SIZE = 4.5
CODE_GAP = 2.0
CODE_ROW_INSET = 4.0
# Legacy generic resistor: value column beside side-by-side band bodies.
GENERIC_LAYOUT = family_layout_t(0.50, text_mode_t.VALUE)
_OHM_FACTORS = {"Ω": Decimal(1), "kΩ": Decimal(1000), "MΩ": Decimal(1000000)}


class resistor_family_handler_t:
    family_id = "resistor"
    layout = family_layout_t(0.34)

    def layout_for(self, label: family_label_t) -> family_layout_t:
        """Legacy generic identification layout for value-only resistors.

        A fixed resistor without a package whose specification lines only
        repeat its value shows one large value beside the band bodies and
        codes. Anything with more data keeps the detailed layout, so no
        information is dropped.
        """
        if not isinstance(label, resistor_label_t):
            raise TypeError("resistor handler requires a resistor label")
        content = present_resistor(label)
        if (
            label.subtype == "fixed"
            and label.package_instance is None
            and set(content.specification_lines) <= {content.title}
        ):
            return GENERIC_LAYOUT
        return self.layout

    def present(self, label: family_label_t) -> label_content_t:
        if not isinstance(label, resistor_label_t):
            raise TypeError("resistor handler requires a resistor label")
        return present_resistor(label)

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float = 1.0,
    ) -> tuple[illustration_plan_t, ...]:
        if not isinstance(label, resistor_label_t):
            raise TypeError("resistor handler requires a resistor label")
        _validate_package_compatibility(drawable_package_instance(label))
        if label.subtype != "fixed":
            return self._compose_adjustable(label, bounds)
        prepared = _prepare_fixed_illustration(
            label,
            font_name,
            metrics,
            bounds.width - CODE_ROW_INSET,
            CODE_FONT_SIZE * layout_scale,
        )
        return _compose_fixed_package(label, prepared, bounds, font_name, metrics)

    @staticmethod
    def _compose_adjustable(
        label: resistor_label_t,
        bounds: rect_t,
    ) -> tuple[illustration_plan_t, ...]:
        """Render adjustable resistor symbols until physical packages are catalogued."""
        if label.package_instance is not None:
            raise ValueError(
                "physical potentiometer and trimmer packages are not yet catalogued"
            )
        if isinstance(label.symbol, supported_symbol_request_t):
            return (
                SYMBOL_COMPOSERS.resolve(label.symbol.composer_id)(
                    label.symbol.parameters,
                    bounds,
                ),
            )
        if isinstance(label.symbol, approved_no_symbol_t):
            return ()
        raise TypeError("unresolved resistor symbol result")


def _validate_package_compatibility(
    instance: resolved_package_instance_t | None,
) -> None:
    if instance is None:
        return
    if instance.composer_id.value not in {
        "axial-cylindrical",
        "melf",
        "two-terminal-smd",
    }:
        raise ValueError("package is incompatible with resistor-family semantics")


def resistance_ohms(label: resistor_label_t) -> Decimal:
    """Return the label resistance in ohms."""
    return label.spec.resistance.magnitude * _OHM_FACTORS[label.spec.resistance.unit]


def _prepare_fixed_illustration(
    label: resistor_label_t,
    font_name: str,
    metrics: font_metrics_t,
    available_width: float,
    nominal: float = 7.0,
) -> prepared_resistor_illustration_t:
    """Calculate reference encodings without assuming a tolerance.

    The reference-code row is fitted to ``available_width`` here, during
    preflight, so composition receives final text sizes.
    """
    tolerance = None if label.spec.tolerance is None else label.spec.tolerance.magnitude
    encodings = calculate_resistor_encodings(resistance_ohms(label), tolerance)
    content = build_resistor_illustration_content(encodings)
    texts = tuple(code.text for code in content.smd_codes)
    font_size = _fitted_code_font_size(
        texts, font_name, metrics, available_width, nominal
    )
    codes = tuple(
        _prepared_code(code.text, code.scheme, font_name, font_size, metrics, BLACK)
        for code in content.smd_codes
    )
    return prepared_resistor_illustration_t(content, codes)


def _fitted_code_font_size(
    texts: tuple[str, ...],
    font_name: str,
    metrics: font_metrics_t,
    available_width: float,
    nominal: float = 7.0,
) -> float:
    if not texts:
        return nominal
    width = sum(metrics.text_width(text, font_name, nominal) for text in texts)
    gaps = CODE_GAP * (len(texts) - 1)
    if width + gaps <= available_width:
        return nominal
    fitted = nominal * (available_width - gaps) / width
    if fitted < MINIMUM_CODE_FONT_SIZE:
        raise ValueError("resistor reference codes do not fit the label")
    return fitted


def _prepared_code(
    text: str,
    scheme: smd_code_scheme_t,
    font_name: str,
    font_size: float,
    metrics: font_metrics_t,
    colour: colour_t,
) -> prepared_smd_code_t:
    ascent, descent = metrics.ascent_descent(font_name, font_size)
    return prepared_smd_code_t(
        text=text,
        width=metrics.text_width(text, font_name, font_size),
        height=ascent - descent,
        style=text_style_t(font_name, font_size, fill_t(colour)),
        scheme=scheme,
        baseline_from_bottom=-descent,
    )


def _compose_fixed_package(
    label: resistor_label_t,
    prepared: prepared_resistor_illustration_t,
    bounds: rect_t,
    font_name: str,
    metrics: font_metrics_t,
) -> tuple[illustration_plan_t, ...]:
    instance = drawable_package_instance(label)
    if instance is None:
        return (compose_resistor_illustration(prepared, bounds),)
    package_bounds, code_plan = _split_code_row(prepared, bounds)
    composer_id = instance.composer_id.value
    if composer_id == "axial-cylindrical":
        package = _compose_axial(prepared, instance, package_bounds)
    elif composer_id == "melf":
        package = _compose_melf(prepared, instance, package_bounds)
    elif composer_id == "two-terminal-smd":
        package = _compose_chip(label, instance, package_bounds, font_name, metrics)
    else:
        raise ValueError("package is incompatible with resistor-family semantics")
    return (package,) if code_plan is None else (package, code_plan)


def _split_code_row(
    prepared: prepared_resistor_illustration_t,
    bounds: rect_t,
) -> tuple[rect_t, illustration_plan_t | None]:
    """Reserve one bottom row for reference codes below a physical package."""
    if not prepared.codes:
        return bounds, None
    row_height = max(item.height for item in prepared.codes) + 2 * CODE_GAP
    row = rect_t(bounds.left, bounds.bottom, bounds.width, row_height)
    package = rect_t(
        bounds.left,
        bounds.bottom + row_height,
        bounds.width,
        bounds.height - row_height,
    )
    return package, compose_smd_code_row(prepared.codes, row)


def _compose_axial(
    prepared: prepared_resistor_illustration_t,
    instance: resolved_package_instance_t,
    bounds: rect_t,
) -> illustration_plan_t:
    return compose_axial_resistor_illustration(
        prepared,
        instance,
        bounds,
        axial_visual_profile_t(
            package_visual_profile_t(
                "resistor-axial",
                Decimal("4"),
                Decimal("2"),
            ),
            Decimal("0.65"),
            Decimal("0.12"),
        ),
    )


def _compose_melf(
    prepared: prepared_resistor_illustration_t,
    instance: resolved_package_instance_t,
    bounds: rect_t,
) -> illustration_plan_t:
    material = (
        package_material_t.CERAMIC
        if instance.material is package_material_t.UNSPECIFIED
        else instance.material
    )
    return compose_melf_resistor_illustration(
        prepared,
        instance,
        cylindrical_appearance_t(
            BODY_COLOURS[instance.body_colour.value],
            SILVER,
            material,
        ),
        bounds,
        package_visual_profile_t(
            "package-miniature",
            Decimal("4"),
            Decimal("2"),
        ),
    )


def _compose_chip(
    label: resistor_label_t,
    instance: resolved_package_instance_t,
    bounds: rect_t,
    font_name: str,
    metrics: font_metrics_t,
) -> illustration_plan_t:
    """Draw a chip carrying only its actual printed marking.

    Unmarked and unspecified markings both leave the body blank; calculated
    codes appear separately as references, never as an invented marking.
    """
    code = None
    marking = label.spec.marking
    if isinstance(marking, printed_marking_t):
        code = _prepared_code(
            marking.code.text,
            marking.code.scheme,
            font_name,
            CODE_FONT_SIZE,
            metrics,
            SMD_MARKING_GREY,
        )
    return compose_smd_resistor_illustration(
        code,
        instance,
        bounds,
        package_visual_profile_t(
            "resistor-chip",
            Decimal("8"),
            Decimal("2"),
        ),
        body_colour=BLACK,
        termination_colour=SILVER,
        marking_colour=SMD_MARKING_GREY,
    )


RESISTOR_FAMILY = resistor_family_handler_t()
