"""Pure component-neutral MELF package composition."""

from __future__ import annotations

from src.drawing.primitives import primitive_t
from src.drawing.styles import colour_t, stroke_t
from src.packages.annotations import (
    cylindrical_appearance_t,
    package_annotation_t,
    package_appearance_t,
    prepared_text_t,
)
from src.packages.helpers.body_bands import compose_body_bands
from src.packages.helpers.cylindrical_body import (
    compose_cylindrical_body_gradient,
    resolve_cylindrical_polarity_band_colour,
)
from src.packages.helpers.annotations import CAPTION_GAP, package_plan
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
)
from src.packages.models import (
    axial_cylindrical_geometry_t,
    package_material_t,
    resolved_package_instance_t,
)
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

_BAND_OUTLINE = stroke_t(colour_t(0.2, 0.2, 0.2, 0.5), 0.3)
_BODY_UNDER_CAP = 0.40
_BAND_WIDTH_BODY_RATIO = 0.16
# Drawn step from cap to body, within the D1 tolerance of Vishay 28963.
_CAPPED_BODY_DIAMETER_RATIO = 0.94
# An outline is at most this fraction of a band, so colour shows between its
# edges; thinner than the minimum it is dropped.
_BAND_OUTLINE_WIDTH_FRACTION = 0.2
_MINIMUM_BAND_OUTLINE_WIDTH = 0.1


def compose_melf(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if not isinstance(instance.geometry, axial_cylindrical_geometry_t):
        raise TypeError("MELF composer requires axial cylindrical geometry")
    if not isinstance(appearance, cylindrical_appearance_t):
        raise TypeError("MELF composer requires a cylindrical appearance")
    if not isinstance(visual_profile, package_visual_profile_t):
        raise TypeError("MELF composer requires a package visual profile")
    if len(instance.topology.terminals) != 2:
        raise ValueError("MELF composer requires explicit two-terminal topology")

    geometry = instance.geometry
    body_length_mm = float(geometry.body_length_mm)
    body_diameter_mm = float(geometry.body_diameter_mm)
    if geometry.cap_length_mm is None:
        raise ValueError("MELF outlines need an end-cap length")
    layout = _enclosed_caps(
        bounds,
        body_length_mm,
        body_diameter_mm,
        float(geometry.cap_length_mm),
        visual_profile,
    )
    body, left_end_cap, right_end_cap, end_cap_width, visible_body = layout
    centre_x = body.left + body.width / 2.0
    centre_y = body.bottom + body.height / 2.0

    primitives: list[primitive_t] = [
        compose_cylindrical_body_gradient(
            body,
            appearance.body_colour,
            appearance.material,
            palette=appearance.body_palette,
        ),
    ]
    primitives.extend(
        compose_body_bands(
            annotation.body_bands,
            visible_body,
            outline=_band_outline(annotation, visible_body),
        )
    )
    terminal_ids = tuple(item.terminal_id for item in instance.topology.terminals)
    if annotation.polarity_band is not None:
        try:
            band_terminal_index = terminal_ids.index(
                annotation.polarity_band.terminal_id
            )
        except ValueError as error:
            raise ValueError(
                "polarity band terminal is not in package topology"
            ) from error
        band_width = min(
            body.width * _BAND_WIDTH_BODY_RATIO,
            visible_body.width,
        )
        band_left = _band_left(
            visible_body,
            band_width,
            band_terminal_index,
        )
        primitives.append(
            filled_rect(
                rect_t(
                    band_left,
                    visible_body.bottom,
                    band_width,
                    visible_body.height,
                ),
                resolve_cylindrical_polarity_band_colour(
                    appearance.body_colour,
                    appearance.termination_colour,
                    annotation.polarity_band.colour,
                    appearance.material,
                ),
            )
        )
    if annotation.body_marking is not None:
        primitives.append(
            centred_prepared_text(
                annotation.body_marking,
                point_t(centre_x, centre_y),
            )
        )
    primitives.extend(
        (
            compose_cylindrical_body_gradient(
                left_end_cap,
                appearance.termination_colour,
                package_material_t.METAL,
            ),
            compose_cylindrical_body_gradient(
                right_end_cap,
                appearance.termination_colour,
                package_material_t.METAL,
            ),
        )
    )
    captions = {
        caption.terminal_id: caption for caption in annotation.terminal_captions
    }
    if set(captions).difference(terminal_ids):
        raise ValueError("terminal caption is not in package topology")
    for terminal_index, terminal_id in enumerate(terminal_ids):
        caption = captions.get(terminal_id)
        if caption is None:
            continue
        primitives.append(
            _caption_primitive(
                caption.prepared_text,
                terminal_index,
                left_end_cap,
                right_end_cap,
                end_cap_width,
                centre_y,
                bounds,
            )
        )
    return package_plan(primitives, bounds)


_cap_layout_t = tuple[rect_t, rect_t, rect_t, float, rect_t]


def _enclosed_caps(
    bounds: rect_t,
    length_mm: float,
    diameter_mm: float,
    cap_mm: float,
    profile: package_visual_profile_t,
) -> _cap_layout_t:
    """Caps inside the length and diameter envelope, with a stepped body."""
    fitted, scale = fit_physical_rect(bounds, length_mm, diameter_mm, profile)
    cap = cap_mm * scale
    height = fitted.height * _CAPPED_BODY_DIAMETER_RATIO
    bottom = fitted.bottom + (fitted.height - height) / 2.0
    exposed = rect_t(fitted.left + cap, bottom, fitted.width - 2.0 * cap, height)
    # The body runs a little under each cap to avoid a seam.
    under = min(_BODY_UNDER_CAP, cap)
    body = rect_t(exposed.left - under, bottom, exposed.width + 2.0 * under, height)
    left = rect_t(fitted.left, fitted.bottom, cap, fitted.height)
    right = rect_t(fitted.right - cap, fitted.bottom, cap, fitted.height)
    return body, left, right, cap, exposed


def _band_outline(
    annotation: package_annotation_t, visible_body: rect_t
) -> stroke_t | None:
    """Thin the band outline on narrow bands, and drop it on the narrowest."""
    if not annotation.body_bands:
        return None
    narrowest = visible_body.width * min(
        band.width_fraction for band in annotation.body_bands
    )
    width = min(_BAND_OUTLINE.width, narrowest * _BAND_OUTLINE_WIDTH_FRACTION)
    if width < _MINIMUM_BAND_OUTLINE_WIDTH:
        return None
    return stroke_t(_BAND_OUTLINE.colour, width)


def _band_left(
    visible_body: rect_t,
    band_width: float,
    terminal_index: int,
) -> float:
    """Place the polarity band immediately inboard of the selected end cap."""
    if terminal_index == 0:
        return visible_body.left
    return visible_body.right - band_width


def _caption_primitive(
    text: prepared_text_t,
    terminal_index: int,
    left_end_cap: rect_t,
    right_end_cap: rect_t,
    end_cap_width: float,
    centre_y: float,
    bounds: rect_t,
) -> primitive_t:
    """Place one prepared caption beside its end cap using the old offsets."""
    if text.width > bounds.width or text.height > bounds.height:
        raise ValueError("terminal caption exceeds package bounds")
    gap = CAPTION_GAP
    if terminal_index == 0:
        desired_centre_x = left_end_cap.left - gap - text.width / 2.0
    else:
        desired_centre_x = right_end_cap.right + gap + text.width / 2.0
    centre_x = min(
        bounds.right - text.width / 2.0,
        max(bounds.left + text.width / 2.0, desired_centre_x),
    )
    centre_text_y = min(
        bounds.top - text.height / 2.0,
        max(bounds.bottom + text.height / 2.0, centre_y),
    )
    return centred_prepared_text(text, point_t(centre_x, centre_text_y))
