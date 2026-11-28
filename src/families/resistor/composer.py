"""Pure combined resistor illustration composition from prepared typed content."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import partial

from src.packages.materials import TIN_LEAD
from src.drawing.primitives import (
    primitive_t,
    primitive_bounds,
    text_run_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.families.resistor.models import (
    band_encoding_t,
    four_band_encoding_t,
    resistor_colour_t,
    resistor_illustration_content_t,
    smd_code_scheme_t,
    zero_ohm_encoding_t,
)
from src.packages.annotations import (
    MIN_BODY_MARKING_SIZE,
    axial_appearance_t,
    body_band_t,
    body_termination_appearance_t,
    cylindrical_appearance_t,
    package_annotation_t,
    prepared_text_t,
    surface_finish_t,
)
from src.packages.composers.axial import compose_axial_cylindrical
from src.packages.composers.melf import compose_melf
from src.packages.composers.smd_two_terminal import compose_two_terminal_smd
from src.packages.helpers.placement import centred_prepared_text, scaled_to_fit
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.models import (
    package_body_colour_t,
    package_reference_t,
    resolved_package_instance_t,
)
from src.packages.resolution import resolve_package_reference
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

BLACK = colour_t(0.0, 0.0, 0.0)
BAND_WIDTH_BODY_FRACTION = 0.09
_REFERENCE_GAP = 3.0
_CHIP_MARKING_GAP = 1.5

_NOMINAL_AXIAL = resolve_package_reference(
    package_reference_t("RES-AXIAL"), SHIPPED_PACKAGE_CATALOGUE
)
_AXIAL_PROFILE = axial_visual_profile_t(
    package_visual_profile_t("resistor-axial", Decimal("4"), Decimal("2")),
    Decimal("0.30"),
    Decimal("0.19"),
)
_AXIAL_BODY_OUTLINE = colour_t(0.19, 0.18, 0.16, 0.46)
_AXIAL_COATINGS = {
    package_body_colour_t.TAN: colour_t(0.89, 0.81, 0.66),
    package_body_colour_t.BLUE: colour_t(0.59, 0.74, 0.80),
    package_body_colour_t.BLACK: colour_t(0.28, 0.27, 0.26),
    package_body_colour_t.NATURAL: colour_t(0.80, 0.63, 0.46),
    package_body_colour_t.METALLIC: colour_t(0.70, 0.71, 0.72),
}
_AXIAL_METALS = {
    resistor_colour_t.GOLD: colour_t(0.76, 0.61, 0.23),
    resistor_colour_t.SILVER: colour_t(0.68, 0.70, 0.72),
}

COLOURS = {
    resistor_colour_t.BLACK: colour_t(0.0, 0.0, 0.0),
    resistor_colour_t.BROWN: colour_t(150.0 / 255.0, 75.0 / 255.0, 0.0),
    resistor_colour_t.RED: colour_t(1.0, 48.0 / 255.0, 48.0 / 255.0),
    resistor_colour_t.ORANGE: colour_t(1.0, 165.0 / 255.0, 0.0),
    resistor_colour_t.YELLOW: colour_t(1.0, 1.0, 0.0),
    resistor_colour_t.GREEN: colour_t(0.0, 1.0, 0.0),
    resistor_colour_t.BLUE: colour_t(0.0, 0.0, 1.0),
    resistor_colour_t.VIOLET: colour_t(197.0 / 255.0, 32.0 / 255.0, 246.0 / 255.0),
    resistor_colour_t.GREY: colour_t(128.0 / 255.0, 128.0 / 255.0, 128.0 / 255.0),
    resistor_colour_t.WHITE: colour_t(1.0, 1.0, 1.0),
    resistor_colour_t.GOLD: colour_t(1.0, 215.0 / 255.0, 0.0),
    resistor_colour_t.SILVER: colour_t(169.0 / 255.0, 169.0 / 255.0, 169.0 / 255.0),
}

# Rows are ordered from the bottom of the band to the top. These reproduce the
# old renderer's metallic highlight while retaining immutable primitives.
METALLIC_ROWS = {
    resistor_colour_t.GOLD: (
        colour_t(209.0 / 255.0, 176.0 / 255.0, 0.0),
        colour_t(1.0, 215.0 / 255.0, 0.0),
        colour_t(1.0, 229.0 / 255.0, 92.0 / 255.0),
        colour_t(1.0, 240.0 / 255.0, 160.0 / 255.0),
        colour_t(1.0, 229.0 / 255.0, 92.0 / 255.0),
        colour_t(1.0, 215.0 / 255.0, 0.0),
    ),
    resistor_colour_t.SILVER: (
        colour_t(123.0 / 255.0, 123.0 / 255.0, 123.0 / 255.0),
        colour_t(146.0 / 255.0, 146.0 / 255.0, 146.0 / 255.0),
        colour_t(169.0 / 255.0, 169.0 / 255.0, 169.0 / 255.0),
        colour_t(208.0 / 255.0, 208.0 / 255.0, 208.0 / 255.0),
        colour_t(169.0 / 255.0, 169.0 / 255.0, 169.0 / 255.0),
        colour_t(146.0 / 255.0, 146.0 / 255.0, 146.0 / 255.0),
    ),
}


@dataclass(frozen=True, slots=True)
class prepared_smd_code_t:
    text: str
    width: float
    height: float
    style: text_style_t
    scheme: smd_code_scheme_t = smd_code_scheme_t.THREE_DIGIT
    baseline_from_bottom: float = 0.0

    def __post_init__(self) -> None:
        if not self.text:
            raise ValueError("prepared SMD code must have text")
        if self.width <= 0.0 or self.height <= 0.0:
            raise ValueError("prepared SMD code dimensions must be positive")
        if not 0.0 <= self.baseline_from_bottom <= self.height:
            raise ValueError("SMD code baseline must lie within its text bounds")


@dataclass(frozen=True, slots=True)
class prepared_resistor_illustration_t:
    content: resistor_illustration_content_t
    codes: tuple[prepared_smd_code_t, ...]

    def __post_init__(self) -> None:
        if tuple(item.text for item in self.codes) != tuple(
            item.text for item in self.content.smd_codes
        ):
            raise ValueError("prepared SMD codes must match illustration content")


def compose_axial_resistor_illustration(
    prepared: prepared_resistor_illustration_t,
    instance: resolved_package_instance_t,
    bounds: rect_t,
) -> package_primitive_plan_t:
    """Compose axial bodies on the specified package or nominal reference outline."""
    if instance.composer_id.value != "axial-cylindrical":
        raise ValueError("axial resistor illustration requires an axial package")
    primitives: list[primitive_t] = []
    for body, body_bounds in _body_rows(prepared.content.bodies, bounds):
        coating = instance.body_colour_override
        if coating is None:
            coating = (
                package_body_colour_t.TAN
                if isinstance(body, (four_band_encoding_t, zero_ohm_encoding_t))
                else package_body_colour_t.BLUE
            )
        colour = _AXIAL_COATINGS[coating]
        plan = compose_axial_cylindrical(
            instance,
            axial_appearance_t(
                colour,
                TIN_LEAD,
                surface_finish_t(instance.finish.value),
                instance.material,
                body_palette=_axial_palette(colour),
                body_outline=_AXIAL_BODY_OUTLINE,
            ),
            package_annotation_t(body_bands=resistor_body_bands(body, axial=True)),
            body_bounds,
            _AXIAL_PROFILE,
        )
        primitives.extend(plan.primitives)
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def compose_resistor_illustration(
    prepared: prepared_resistor_illustration_t, bounds: rect_t
) -> package_primitive_plan_t:
    plans = compose_resistor_group(
        partial(_compose_generic_bodies, prepared),
        prepared.codes,
        bounds,
    )
    return package_primitive_plan_t(
        tuple(item for plan in plans for item in plan.primitives)
    )


def _compose_generic_bodies(
    prepared: prepared_resistor_illustration_t, bounds: rect_t
) -> package_primitive_plan_t:
    if not prepared.content.bodies:
        return package_primitive_plan_t(())
    height = min(
        bounds.height, 4.0 + len(prepared.content.bodies) * bounds.width * 0.30
    )
    compact = replace(
        bounds, height=height, bottom=bounds.bottom + (bounds.height - height) / 2
    )
    return compose_axial_resistor_illustration(prepared, _NOMINAL_AXIAL, compact)


def compose_melf_resistor_illustration(
    prepared: prepared_resistor_illustration_t,
    instance: resolved_package_instance_t,
    appearance: cylindrical_appearance_t,
    bounds: rect_t,
    visual_profile: package_visual_profile_t,
) -> package_primitive_plan_t:
    """Render available resistor band encodings on physical MELF bodies."""
    if instance.composer_id.value != "melf":
        raise ValueError("MELF resistor illustration requires a MELF package")
    primitives: list[primitive_t] = []
    for body, body_bounds in _body_rows(prepared.content.bodies, bounds):
        plan = compose_melf(
            instance,
            cylindrical_appearance_t(
                _body_colour(body),
                appearance.termination_colour,
                appearance.material,
            ),
            package_annotation_t(body_bands=resistor_body_bands(body)),
            body_bounds,
            visual_profile,
        )
        primitives.extend(plan.primitives)
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def compose_smd_resistor_illustration(
    code: prepared_smd_code_t | None,
    instance: resolved_package_instance_t,
    bounds: rect_t,
    visual_profile: package_visual_profile_t,
    *,
    body_colour: colour_t,
    termination_colour: colour_t,
    marking_colour: colour_t,
) -> package_primitive_plan_t:
    """Render one shared chip body with an optional package-appropriate code."""
    if instance.composer_id.value != "two-terminal-smd":
        raise ValueError("SMD resistor illustration requires a two-terminal chip")

    marking = None
    if code is not None:
        marking = prepared_text_t(
            text=code.text,
            width=code.width,
            height=code.height,
            style=replace(code.style, fill=fill_t(marking_colour)),
            baseline_from_bottom=code.baseline_from_bottom,
        )
    appearance = body_termination_appearance_t(body_colour, termination_colour)
    plan = compose_two_terminal_smd(
        instance,
        appearance,
        package_annotation_t(body_marking=marking),
        bounds,
        visual_profile,
    )
    if marking is None or all(
        run.style.font_size >= MIN_BODY_MARKING_SIZE
        for run in plan.primitives
        if isinstance(run, text_run_t)
    ):
        return plan
    outside = scaled_to_fit(
        replace(marking, style=replace(marking.style, fill=fill_t(BLACK))),
        bounds.width - 4.0,
        marking.height,
    )
    reserve = outside.height + _CHIP_MARKING_GAP
    package = compose_two_terminal_smd(
        instance,
        appearance,
        package_annotation_t(),
        rect_t(bounds.left, bounds.bottom, bounds.width, bounds.height - reserve),
        visual_profile,
    )
    top = max(primitive_bounds(item).top for item in package.primitives)
    caption = centred_prepared_text(
        outside,
        point_t(
            bounds.left + bounds.width / 2,
            top + _CHIP_MARKING_GAP + outside.height / 2,
        ),
    )
    result = package_primitive_plan_t((*package.primitives, caption))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def compose_resistor_group(
    compose_package: Callable[[rect_t], package_primitive_plan_t],
    codes: tuple[prepared_smd_code_t, ...],
    bounds: rect_t,
) -> tuple[package_primitive_plan_t, ...]:
    """Centre the visible package and any reference codes as one group."""
    code_height = max((item.height for item in codes), default=0.0)
    reserve = code_height + _REFERENCE_GAP if codes else 0.0
    package_bounds = replace(
        bounds,
        bottom=bounds.bottom + reserve,
        height=bounds.height - reserve,
    )
    package = compose_package(package_bounds)
    code_bottom = bounds.bottom + (bounds.height - code_height) / 2.0
    if package.primitives:
        extents = tuple(primitive_bounds(item) for item in package.primitives)
        bottom = min(item.bottom for item in extents) - reserve
        top = max(item.top for item in extents)
        code_bottom = bounds.bottom + (bounds.height - (top - bottom)) / 2.0
        offset = code_bottom - bottom
        package = compose_package(
            replace(package_bounds, bottom=package_bounds.bottom + offset)
        )
        validate_primitive_bounds(package.primitives, bounds)
    if not codes:
        return (package,)
    row = _code_row_primitives(codes, bounds.left, bounds.width, code_bottom)
    validate_primitive_bounds(row, bounds)
    return package, package_primitive_plan_t(row)


def _code_row_primitives(
    codes: tuple[prepared_smd_code_t, ...],
    left: float,
    width: float,
    bottom: float,
) -> tuple[primitive_t, ...]:
    """Place prepared codes left to right, centred, with fixed gaps."""
    gap = 2.0
    total = sum(item.width for item in codes) + gap * (len(codes) - 1)
    x = left + (width - total) / 2
    primitives: list[primitive_t] = []
    for item in codes:
        primitives.append(
            text_run_t(
                item.text,
                point_t(x, bottom + item.baseline_from_bottom),
                rect_t(x, bottom, item.width, item.height),
                item.style,
            )
        )
        x += item.width + gap
    return tuple(primitives)


def _body_rows(
    bodies: tuple[band_encoding_t, ...],
    bounds: rect_t,
) -> tuple[tuple[band_encoding_t, rect_t], ...]:
    """Allocate equal package rows without reserving reference-code space."""
    margin = 2.0
    if not bodies:
        raise ValueError("resistor package has no available band encoding")
    if bounds.width <= 2.0 * margin or bounds.height <= 2.0 * margin:
        raise ValueError("resistor illustration bounds are too small")
    row_height = (bounds.height - 2.0 * margin) / len(bodies)
    return tuple(
        (
            body,
            rect_t(
                bounds.left + margin,
                bounds.top - margin - row_height * (index + 1),
                bounds.width - 2.0 * margin,
                row_height,
            ),
        )
        for index, body in enumerate(bodies)
    )


def _body_colour(
    encoding: band_encoding_t,
) -> colour_t:
    """Return the established tan four-band or blue five-band base colour."""
    if isinstance(encoding, (four_band_encoding_t, zero_ohm_encoding_t)):
        return colour_t(0.95, 0.89, 0.58)
    return colour_t(0.47, 0.76, 0.83)


def resistor_body_bands(
    encoding: band_encoding_t, *, axial: bool = False
) -> tuple[body_band_t, ...]:
    """Prepare ordered physical bands without exposing encoding policy to packages.

    Band positions follow the conventional four- and five-band layouts. An
    unspecified tolerance leaves its position empty instead of inventing a
    band, so the significant-digit grouping still reads in the right direction.
    """
    if isinstance(encoding, zero_ohm_encoding_t):
        return (_body_band(0.5, resistor_colour_t.BLACK, axial=axial),)
    colours = (
        *encoding.significant_colours,
        encoding.multiplier_colour,
        encoding.tolerance_colour,
    )
    positions = (
        (0.14, 0.29, 0.44, 0.59, 0.84)
        if len(colours) == 5
        else (0.15, 0.34, 0.53, 0.83)
    )
    return tuple(
        _body_band(position, colour, axial=axial)
        for position, colour in zip(positions, colours, strict=True)
        if colour is not None
    )


def _body_band(
    position: float, colour: resistor_colour_t, *, axial: bool
) -> body_band_t:
    if axial and colour in _AXIAL_METALS:
        base = _AXIAL_METALS[colour]
        top, middle, bottom = _axial_palette(base)
        return body_band_t(
            position,
            BAND_WIDTH_BODY_FRACTION,
            base,
            (bottom, base, middle, middle, top, base),
        )
    return body_band_t(
        position,
        BAND_WIDTH_BODY_FRACTION,
        COLOURS[colour],
        METALLIC_ROWS.get(colour, ()),
    )


def _axial_palette(colour: colour_t) -> tuple[colour_t, colour_t, colour_t]:
    def shade(scale: float, offset: float) -> colour_t:
        return colour_t(
            colour.red * scale + offset,
            colour.green * scale + offset,
            colour.blue * scale + offset,
        )

    return shade(0.95, 0.025), shade(0.86, 0.14), shade(0.85, 0.0)
