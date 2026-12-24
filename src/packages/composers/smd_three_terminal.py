"""Generic three-terminal SMD physical package composition."""

from decimal import Decimal

from src.drawing.primitives import primitive_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.annotations import (
    CAPTION_GAP,
    append_lead_caption_row,
    append_terminal_captions,
    caption_row_height,
    package_plan,
)
from src.packages.helpers.placement import (
    filled_rect,
    fit_physical_rect,
    moulded_face,
)
from src.packages.models import (
    resolved_package_instance_t,
    three_terminal_smd_geometry_t,
)
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    enlarged_package_profile,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# Small-package enlargement; the planned bounds still limit the fit.
_ENLARGEMENT = Decimal("2")
# Bevelled moulded border round the darker top face, as legacy drew it and as
# maker renders show the drafted sides (width illustrative). No pin-1 dot: the
# maker package drawings show none and it could imply a pin the part lacks.
_BORDER_MM = 0.17


def compose_three_terminal_smd(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if (
        not isinstance(instance.geometry, three_terminal_smd_geometry_t)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(visual_profile, package_visual_profile_t)
    ):
        raise TypeError(
            "three-terminal SMD composer received incompatible physical inputs"
        )
    g = instance.geometry
    if len(instance.topology.terminals) != 3:
        raise ValueError("three-terminal SMD composer requires three terminals")
    # Captions sit beyond the pads: one row below and one above the body.
    caption = caption_row_height(annotation)
    package_bounds = rect_t(
        bounds.left, bounds.bottom + caption, bounds.width, bounds.height - 2 * caption
    )
    fitted, scale = fit_physical_rect(
        package_bounds,
        float(g.body_width_mm),
        float(g.body_height_mm + g.bottom_pad_height_mm + g.top_pad_height_mm),
        enlarged_package_profile(visual_profile, _ENLARGEMENT),
        padding=0.1,
    )
    bw, bh = float(g.body_width_mm) * scale, float(g.body_height_mm) * scale
    body = rect_t(
        fitted.left + (fitted.width - bw) / 2,
        # The top and bottom leads differ in length on SOT-323.
        fitted.bottom + float(g.bottom_pad_height_mm) * scale,
        bw,
        bh,
    )
    pw, ph, pitch = (
        float(g.bottom_pad_width_mm) * scale,
        float(g.bottom_pad_height_mm) * scale,
        float(g.bottom_pad_pitch_mm) * scale,
    )
    topw, toph, cx = (
        float(g.top_pad_width_mm) * scale,
        float(g.top_pad_height_mm) * scale,
        body.left + body.width / 2,
    )
    pads = (
        rect_t(cx - pitch / 2 - pw / 2, fitted.bottom, pw, ph),
        rect_t(cx + pitch / 2 - pw / 2, fitted.bottom, pw, ph),
        rect_t(cx - topw / 2, fitted.top - toph, topw, toph),
    )
    primitives: list[primitive_t] = [
        *(filled_rect(item, appearance.lead_colour) for item in pads),
        *moulded_face(body, _BORDER_MM * scale, appearance.body_colour),
    ]
    offset = CAPTION_GAP + (caption - CAPTION_GAP) / 2.0
    terminal_ids = tuple(item.terminal_id for item in instance.topology.terminals)
    centres = tuple(pad.left + pad.width / 2 for pad in pads)
    top_only = package_annotation_t(
        tuple(
            item
            for item in annotation.terminal_captions
            if item.terminal_id == terminal_ids[2]
        )
    )
    append_terminal_captions(
        primitives,
        instance,
        top_only,
        (
            point_t(centres[0], pads[0].bottom),
            point_t(centres[1], pads[1].bottom),
            point_t(centres[2], pads[2].top + offset),
        ),
    )
    append_lead_caption_row(
        primitives,
        instance,
        package_annotation_t(
            tuple(
                item
                for item in annotation.terminal_captions
                if item.terminal_id != terminal_ids[2]
            )
        ),
        tuple(point_t(x, pad.bottom) for x, pad in zip(centres, pads, strict=True)),
        bounds,
    )
    return package_plan(primitives, bounds)
