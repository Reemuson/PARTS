"""Resistor-family planning policy and specialised illustration ownership."""

from decimal import Decimal

from src.config.models import resistor_label_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.families.api import family_label_t, family_layout_t
from src.families.resistor.composer import (
    compose_axial_resistor_illustration,
    compose_melf_resistor_illustration,
    compose_resistor_illustration,
    compose_smd_resistor_illustration,
    prepared_resistor_illustration_t,
    prepared_smd_code_t,
)
from src.families.resistor.encodings import calculate_resistor_encodings
from src.families.resistor.illustration import build_resistor_illustration_content
from src.families.resistor.presentation import present_resistor
from src.families.resistor.models import smd_code_scheme_t
from src.packages.annotations import cylindrical_appearance_t
from src.packages.models import package_material_t, resolved_package_instance_t
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import label_content_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import approved_no_symbol_t, supported_symbol_request_t

BLACK = colour_t(0.0, 0.0, 0.0)
SILVER = colour_t(0.75, 0.75, 0.75)
SMD_MARKING_GREY = colour_t(0.85, 0.85, 0.85)
UNMARKED_CHIP_PACKAGES = frozenset({"01005", "0201", "0402"})
BODY_COLOURS = {
    "black": BLACK,
    "blue": colour_t(0.12, 0.25, 0.75),
    "metallic": SILVER,
    "natural": colour_t(0.95, 0.95, 0.95),
    "tan": colour_t(0.7, 0.5, 0.3),
}


class resistor_family_handler_t:
    family_id = "resistor"
    layout = family_layout_t(0.34)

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
    ) -> tuple[illustration_plan_t, ...]:
        if not isinstance(label, resistor_label_t):
            raise TypeError("resistor handler requires a resistor label")
        _validate_package_compatibility(label.package_instance)
        if label.subtype != "fixed":
            return self._compose_adjustable(label, bounds)
        prepared, tolerance = _prepare_fixed_illustration(
            label,
            font_name,
            metrics,
        )
        return _compose_fixed_package(
            prepared,
            tolerance,
            label.package_instance,
            bounds,
        )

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


def _prepare_fixed_illustration(
    label: resistor_label_t,
    font_name: str,
    metrics: font_metrics_t,
) -> tuple[prepared_resistor_illustration_t, Decimal]:
    factors = {"Ω": Decimal(1), "kΩ": Decimal(1000), "MΩ": Decimal(1000000)}
    tolerance = (
        label.spec.tolerance.magnitude
        if label.spec.tolerance is not None
        else Decimal(5)
    )
    encodings = calculate_resistor_encodings(
        label.spec.resistance.magnitude * factors[label.spec.resistance.unit],
        tolerance,
    )
    content = build_resistor_illustration_content(encodings)
    font_size = 7.0
    ascent, descent = metrics.ascent_descent(
        font_name,
        font_size,
    )

    style = text_style_t(
        font_name,
        font_size,
        fill_t(BLACK),
    )

    codes = tuple(
        prepared_smd_code_t(
            text=code.text,
            width=metrics.text_width(
                code.text,
                font_name,
                font_size,
            ),
            height=ascent - descent,
            style=style,
            scheme=code.scheme,
            baseline_from_bottom=-descent,
        )
        for code in content.smd_codes
    )
    return prepared_resistor_illustration_t(content, codes), tolerance


def _compose_fixed_package(
    prepared: prepared_resistor_illustration_t,
    tolerance: Decimal,
    instance: resolved_package_instance_t | None,
    bounds: rect_t,
) -> tuple[illustration_plan_t, ...]:
    if instance is None:
        return (compose_resistor_illustration(prepared, bounds),)
    composer_id = instance.composer_id.value
    if composer_id == "axial-cylindrical":
        return (_compose_axial(prepared, instance, bounds),)
    if composer_id == "melf":
        return (_compose_melf(prepared, instance, bounds),)
    if composer_id == "two-terminal-smd":
        return (_compose_chip(prepared, tolerance, instance, bounds),)
    raise ValueError("package is incompatible with resistor-family semantics")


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
    prepared: prepared_resistor_illustration_t,
    tolerance: Decimal,
    instance: resolved_package_instance_t,
    bounds: rect_t,
) -> illustration_plan_t:
    code = None
    if instance.definition.package_id.value not in UNMARKED_CHIP_PACKAGES:
        code = _preferred_smd_code(prepared.codes, tolerance)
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


def _preferred_smd_code(
    codes: tuple[prepared_smd_code_t, ...],
    tolerance_percent: Decimal,
) -> prepared_smd_code_t | None:
    """Choose a deterministic conventional marking for one physical chip."""
    preferred = (
        (
            smd_code_scheme_t.FOUR_DIGIT,
            smd_code_scheme_t.EIA96,
            smd_code_scheme_t.THREE_DIGIT,
        )
        if tolerance_percent <= Decimal("1")
        else (
            smd_code_scheme_t.THREE_DIGIT,
            smd_code_scheme_t.FOUR_DIGIT,
            smd_code_scheme_t.EIA96,
        )
    )
    by_scheme = {code.scheme: code for code in codes}
    return next(
        (by_scheme[scheme] for scheme in preferred if scheme in by_scheme),
        None,
    )


RESISTOR_FAMILY = resistor_family_handler_t()
