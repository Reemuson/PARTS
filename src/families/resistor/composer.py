"""Pure combined resistor illustration composition from prepared typed content."""

from dataclasses import dataclass, replace

from src.packages.materials import TIN_LEAD
from src.drawing.primitives import (
    primitive_t,
    text_run_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.families.resistor.models import (
    band_encoding_t,
    four_band_encoding_t,
    resistor_colour_t,
    resistor_illustration_content_t,
    smd_code_scheme_t,
    zero_ohm_encoding_t,
)
from src.packages.annotations import (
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
from src.packages.helpers.banded_axial import (
    axial_band_appearance_t,
    banded_axial_appearance_t,
    compose_banded_axial_body,
)
from src.packages.models import resolved_package_instance_t
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

BLACK = colour_t(0.0, 0.0, 0.0)
LEAD = stroke_t(TIN_LEAD, 1.2)
OUTLINE = stroke_t(colour_t(0.18, 0.18, 0.18, 0.55), 0.45)
BAND_OUTLINE = stroke_t(colour_t(0.2, 0.2, 0.2, 0.5), 0.3)
BAND_WIDTH_BODY_FRACTION = 0.07

FOUR_BAND_BODY_TOP = colour_t(1.0, 1.0, 251.0 / 255.0)
FOUR_BAND_BODY_BOTTOM = colour_t(242.0 / 255.0, 239.0 / 255.0, 163.0 / 255.0)
FIVE_BAND_BODY_TOP = colour_t(245.0 / 255.0, 252.0 / 255.0, 1.0)
FIVE_BAND_BODY_BOTTOM = colour_t(119.0 / 255.0, 193.0 / 255.0, 211.0 / 255.0)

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


# Legacy generic body: about 1.7 : 1, nearly filling its column.
GENERIC_BODY_ASPECT = 1.7
GENERIC_BODY_WIDTH_FRACTION = 0.97
GENERIC_CODE_GAP = 1.0


@dataclass(frozen=True, slots=True)
class _resistor_illustration_layout_t:
    body_rows: tuple[tuple[band_encoding_t, rect_t], ...]
    code_primitives: tuple[primitive_t, ...]


def compose_axial_resistor_illustration(
    prepared: prepared_resistor_illustration_t,
    instance: resolved_package_instance_t,
    bounds: rect_t,
    visual_profile: axial_visual_profile_t,
) -> package_primitive_plan_t:
    """Render the available four- and five-band encodings on one axial package."""
    if instance.composer_id.value != "axial-cylindrical":
        raise ValueError("axial resistor illustration requires an axial package")
    primitives: list[primitive_t] = []
    for body, body_bounds in _body_rows(prepared.content.bodies, bounds):
        plan = compose_axial_cylindrical(
            instance,
            axial_appearance_t(
                _body_colour(body),
                TIN_LEAD,
                surface_finish_t(instance.finish.value),
                instance.material,
            ),
            package_annotation_t(body_bands=resistor_body_bands(body)),
            body_bounds,
            visual_profile,
        )
        primitives.extend(plan.primitives)
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def compose_resistor_illustration(
    prepared: prepared_resistor_illustration_t, bounds: rect_t
) -> package_primitive_plan_t:
    layout = _layout_resistor_illustration(prepared, bounds)
    primitives: list[primitive_t] = []
    for body, body_bounds in layout.body_rows:
        primitives.extend(
            compose_banded_axial_body(
                _banded_appearance(body),
                body_bounds,
                body_aspect_ratio=GENERIC_BODY_ASPECT,
                leads=False,
                body_width_fraction=GENERIC_BODY_WIDTH_FRACTION,
            )
        )
    primitives.extend(layout.code_primitives)
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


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
        marking_style = replace(
            code.style,
            fill=fill_t(marking_colour),
        )

        marking = prepared_text_t(
            text=code.text,
            width=code.width,
            height=code.height,
            style=marking_style,
            baseline_from_bottom=code.baseline_from_bottom,
        )

    return compose_two_terminal_smd(
        instance,
        body_termination_appearance_t(
            body_colour,
            termination_colour,
        ),
        package_annotation_t(body_marking=marking),
        bounds,
        visual_profile,
    )


def _layout_resistor_illustration(
    prepared: prepared_resistor_illustration_t,
    bounds: rect_t,
) -> _resistor_illustration_layout_t:
    """Legacy generic layout: band bodies side by side, codes centred below."""
    margin = 1.0
    if bounds.width <= 2 * margin + 20 or bounds.height <= 2 * margin + 12:
        raise ValueError("resistor illustration bounds are too small")
    body_count = max(len(prepared.content.bodies), 1)
    code_height = max((item.height for item in prepared.codes), default=0.0)
    code_band = code_height + margin if prepared.codes else 0.0
    # Bodies sit just above the codes, as one group centred vertically.
    body_height = min(
        (bounds.height - 2 * margin - code_band) * 0.62,
        (bounds.width - 2 * margin) / body_count / GENERIC_BODY_ASPECT,
    )
    group = body_height + GENERIC_CODE_GAP + code_band
    bottom = bounds.bottom + (bounds.height - group) / 2.0
    column = (bounds.width - 2 * margin) / body_count
    body_rows: list[tuple[band_encoding_t, rect_t]] = []
    for index, body in enumerate(prepared.content.bodies):
        body_rows.append(
            (
                body,
                rect_t(
                    bounds.left + margin + column * index,
                    bottom + code_band + GENERIC_CODE_GAP,
                    column,
                    body_height,
                ),
            )
        )
    code_primitives = _code_row_primitives(
        prepared.codes, bounds.left, bounds.width, bottom
    )
    return _resistor_illustration_layout_t(tuple(body_rows), code_primitives)


def compose_smd_code_row(
    codes: tuple[prepared_smd_code_t, ...],
    bounds: rect_t,
) -> package_primitive_plan_t:
    """Centre prepared reference codes on one row inside ``bounds``."""
    result = package_primitive_plan_t(
        _code_row_primitives(codes, bounds.left, bounds.width, bounds.bottom + 2.0)
    )
    validate_primitive_bounds(result.primitives, bounds)
    return result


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
    encoding: band_encoding_t,
) -> tuple[body_band_t, ...]:
    """Prepare ordered physical bands without exposing encoding policy to packages.

    Band positions follow the conventional four- and five-band layouts. An
    unspecified tolerance leaves its position empty instead of inventing a
    band, so the significant-digit grouping still reads in the right direction.
    """
    if isinstance(encoding, zero_ohm_encoding_t):
        return (_body_band(0.5, resistor_colour_t.BLACK),)
    colours = (
        *encoding.significant_colours,
        encoding.multiplier_colour,
        encoding.tolerance_colour,
    )
    positions = (
        (0.15, 0.30, 0.45, 0.62, 0.84)
        if len(colours) == 5
        else (0.18, 0.36, 0.58, 0.82)
    )
    return tuple(
        _body_band(position, colour)
        for position, colour in zip(positions, colours, strict=True)
        if colour is not None
    )


def _body_band(position: float, colour: resistor_colour_t) -> body_band_t:
    return body_band_t(
        position,
        BAND_WIDTH_BODY_FRACTION,
        COLOURS[colour],
        METALLIC_ROWS.get(colour, ()),
    )


def _banded_appearance(
    encoding: band_encoding_t,
) -> banded_axial_appearance_t:
    bands = resistor_body_bands(encoding)
    if isinstance(encoding, (four_band_encoding_t, zero_ohm_encoding_t)):
        top_colour = FOUR_BAND_BODY_TOP
        bottom_colour = FOUR_BAND_BODY_BOTTOM
    else:
        top_colour = FIVE_BAND_BODY_TOP
        bottom_colour = FIVE_BAND_BODY_BOTTOM
    return banded_axial_appearance_t(
        top_colour,
        bottom_colour,
        LEAD,
        OUTLINE,
        BAND_OUTLINE,
        tuple(
            axial_band_appearance_t(band.colour, band.highlight_rows) for band in bands
        ),
        tuple(band.centre_fraction for band in bands),
    )
