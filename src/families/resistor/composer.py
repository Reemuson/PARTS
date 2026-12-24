"""Pure combined resistor illustration composition from prepared typed content."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import partial

from src.packages.materials import TIN_LEAD
from src.drawing.primitives import (
    gradient_stop_t,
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
    smd_finish_t,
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
ZERO_OHM_BAND_WIDTH_FRACTION = 0.09
# Band layout in units of one ordinary band width. IEC 60062 asks for a
# tolerance band at least 1.5 times as wide as the others; the gaps and end
# margins are drawing choices that keep the reading direction clear.
TOLERANCE_BAND_WIDTH_RATIO = 1.5
_BAND_GAP_RATIO = 0.65
_TOLERANCE_GAP_RATIO = 1.15
# (reading end, far end) margins. An axial body's ends are rounded, so its
# bands stand further in than between the flat cap edges of a MELF.
_AXIAL_END_RATIOS = (0.80, 0.90)
_MELF_END_RATIOS = (0.55, 0.70)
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


def _rgb(value: str) -> colour_t:
    """Return the colour of one six-digit sRGB hexadecimal value."""
    return colour_t(*(int(value[at : at + 2], 16) / 255.0 for at in (0, 2, 4)))


_COATINGS = {
    package_body_colour_t.TAN: _rgb("DCC5A1"),
    package_body_colour_t.BLUE: _rgb("A9C6D2"),
    package_body_colour_t.BLACK: colour_t(0.28, 0.27, 0.26),
    package_body_colour_t.NATURAL: colour_t(0.80, 0.63, 0.46),
    package_body_colour_t.METALLIC: colour_t(0.70, 0.71, 0.72),
}
# Material-cue band colours, muted like real lacquer. Brown, yellow, violet,
# grey and white are the print-first alternatives: they keep apart the pairs
# brown/gold, yellow/gold, violet/blue, grey/silver and white/silver. Silver is
# darker than the material cue so that it stands out on the blue coating.
COLOURS = {
    resistor_colour_t.BLACK: _rgb("232427"),
    resistor_colour_t.BROWN: _rgb("663825"),
    resistor_colour_t.RED: _rgb("C92E32"),
    resistor_colour_t.ORANGE: _rgb("E97824"),
    resistor_colour_t.YELLOW: _rgb("F5D344"),
    resistor_colour_t.GREEN: _rgb("36874C"),
    resistor_colour_t.BLUE: _rgb("245CA4"),
    resistor_colour_t.VIOLET: _rgb("71368F"),
    resistor_colour_t.GREY: _rgb("5F646A"),
    resistor_colour_t.WHITE: _rgb("FBFAF5"),
    resistor_colour_t.GOLD: _rgb("AB8135"),
    resistor_colour_t.SILVER: _rgb("9CA1A6"),
}


def _sheen(*stops: tuple[float, str]) -> tuple[gradient_stop_t, ...]:
    return tuple(gradient_stop_t(at, _rgb(value)) for at, value in stops)


# Top-to-bottom shading of a metallic band: one soft highlight above a darker
# underside, following the body's curvature. The highlight stays darker than
# the coatings, or the band would seem to have a gap.
_METALLIC_SHEEN = {
    resistor_colour_t.GOLD: _sheen(
        (0.0, "9D752D"), (0.28, "C9A356"), (0.58, "AB8135"), (1.0, "765620")
    ),
    resistor_colour_t.SILVER: _sheen(
        (0.0, "8F949A"), (0.28, "BABFC4"), (0.58, "969BA1"), (1.0, "666C73")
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
        colour = _body_colour(body, instance)
        plan = compose_axial_cylindrical(
            instance,
            axial_appearance_t(
                colour,
                TIN_LEAD,
                surface_finish_t(instance.finish.value),
                instance.material,
                body_palette=_coating_palette(colour),
                body_outline=_AXIAL_BODY_OUTLINE,
            ),
            package_annotation_t(body_bands=resistor_body_bands(body)),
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
        colour = _body_colour(body, instance)
        plan = compose_melf(
            instance,
            cylindrical_appearance_t(
                colour,
                appearance.termination_colour,
                appearance.material,
                body_palette=_coating_palette(colour),
            ),
            package_annotation_t(
                body_bands=resistor_body_bands(body, _MELF_END_RATIOS)
            ),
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
    appearance = body_termination_appearance_t(
        body_colour, termination_colour, finish=smd_finish_t.CHIP_RESISTOR
    )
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
    encoding: band_encoding_t, instance: resolved_package_instance_t
) -> colour_t:
    """Return the chosen coating, or tan for four bands and blue for five."""
    coating = instance.body_colour_override
    if coating is None:
        coating = (
            package_body_colour_t.TAN
            if isinstance(encoding, (four_band_encoding_t, zero_ohm_encoding_t))
            else package_body_colour_t.BLUE
        )
    return _COATINGS[coating]


def resistor_body_bands(
    encoding: band_encoding_t,
    end_ratios: tuple[float, float] = _AXIAL_END_RATIOS,
) -> tuple[body_band_t, ...]:
    """Prepare ordered physical bands without exposing encoding policy to packages.

    An unspecified tolerance leaves its position empty instead of inventing a
    band, so the significant-digit grouping still reads in the right direction.
    """
    if isinstance(encoding, zero_ohm_encoding_t):
        return (_body_band(0.5, ZERO_OHM_BAND_WIDTH_FRACTION, resistor_colour_t.BLACK),)
    code = (*encoding.significant_colours, encoding.multiplier_colour)
    reading_end, far_end = end_ratios
    unit = 1.0 / (
        reading_end
        + len(code)
        + (len(code) - 1) * _BAND_GAP_RATIO
        + _TOLERANCE_GAP_RATIO
        + TOLERANCE_BAND_WIDTH_RATIO
        + far_end
    )
    bands = [
        _body_band(
            (reading_end + 0.5 + index * (1.0 + _BAND_GAP_RATIO)) * unit,
            unit,
            colour,
        )
        for index, colour in enumerate(code)
    ]
    if encoding.tolerance_colour is not None:
        width = TOLERANCE_BAND_WIDTH_RATIO * unit
        bands.append(
            _body_band(
                1.0 - far_end * unit - width / 2.0,
                width,
                encoding.tolerance_colour,
            )
        )
    return tuple(bands)


def _body_band(position: float, width: float, colour: resistor_colour_t) -> body_band_t:
    return body_band_t(
        position, width, COLOURS[colour], _METALLIC_SHEEN.get(colour, ())
    )


def _coating_palette(colour: colour_t) -> tuple[colour_t, colour_t, colour_t]:
    def shade(scale: float, offset: float) -> colour_t:
        return colour_t(
            colour.red * scale + offset,
            colour.green * scale + offset,
            colour.blue * scale + offset,
        )

    return shade(0.95, 0.025), shade(0.86, 0.14), shade(0.85, 0.0)
