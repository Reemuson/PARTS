"""Generic placement of prepared package terminal captions."""

from src.drawing.primitives import line_t, primitive_t, validate_primitive_bounds
from src.drawing.styles import colour_t, stroke_t
from src.packages.annotations import package_annotation_t
from src.packages.annotations import prepared_text_t
from src.packages.helpers.placement import centred_prepared_text
from src.packages.models import resolved_package_instance_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


def append_terminal_captions(
    primitives: list[primitive_t],
    instance: resolved_package_instance_t,
    annotation: package_annotation_t,
    positions: tuple[point_t, ...],
) -> None:
    terminals = instance.topology.terminals
    if len(terminals) != len(positions):
        raise ValueError("terminal caption positions do not match package topology")
    ids = tuple(terminal.terminal_id for terminal in terminals)
    captions = {
        caption.terminal_id: caption for caption in annotation.terminal_captions
    }
    if set(captions).difference(ids):
        raise ValueError("terminal caption is not in package topology")
    for terminal, position in zip(terminals, positions, strict=True):
        caption = captions.get(terminal.terminal_id)
        if caption is not None:
            primitives.append(centred_prepared_text(caption.prepared_text, position))


CAPTION_GAP = 1.0
SPREAD_CAPTION_GAP = 3.0
CAPTION_LEADER = stroke_t(colour_t(0.45, 0.45, 0.45), 0.3)


def caption_row_height(annotation: package_annotation_t) -> float:
    """Return the vertical space a lead-caption row needs, or zero."""
    if not annotation.terminal_captions:
        return 0.0
    return max(item.prepared_text.height for item in annotation.terminal_captions) + (
        CAPTION_GAP
    )


def append_lead_caption_row(
    primitives: list[primitive_t],
    instance: resolved_package_instance_t,
    annotation: package_annotation_t,
    lead_ends: tuple[point_t, ...],
    bounds: rect_t,
) -> None:
    """Place terminal captions on one row below the lead ends without overlap.

    Each caption starts centred under its lead. Where neighbouring captions
    would collide they are pushed apart in terminal order, the row is kept
    inside ``bounds``, and a thin leader joins a displaced caption to its lead.
    Captions that cannot fit raise instead of overlapping.
    """
    terminals = instance.topology.terminals
    if len(terminals) != len(lead_ends):
        raise ValueError("terminal caption positions do not match package topology")
    by_terminal = {item.terminal_id: item for item in annotation.terminal_captions}
    if set(by_terminal).difference(item.terminal_id for item in terminals):
        raise ValueError("terminal caption is not in package topology")
    placed = [
        (end, by_terminal[terminal.terminal_id].prepared_text)
        for terminal, end in zip(terminals, lead_ends, strict=True)
        if terminal.terminal_id in by_terminal
    ]
    if not placed:
        return
    lefts: list[float] = []
    for end, text in placed:
        left = end.x - text.width / 2.0
        if lefts:
            previous = placed[len(lefts) - 1][1]
            left = max(left, lefts[-1] + previous.width + CAPTION_GAP)
        lefts.append(left)
    overflow = lefts[-1] + placed[-1][1].width - bounds.right
    if overflow > 0.0:
        lefts = [left - overflow for left in lefts]
    if lefts[0] < bounds.left - 1e-9:
        raise ValueError("terminal captions do not fit below the package")
    row_top = min(end.y for end, _ in placed) - CAPTION_GAP / 2.0
    for (end, text), left in zip(placed, lefts, strict=True):
        centre = point_t(left + text.width / 2.0, row_top - text.height / 2.0)
        if abs(centre.x - end.x) > 0.25:
            primitives.append(
                line_t(end, point_t(centre.x, row_top), CAPTION_LEADER)
            )
        primitives.append(centred_prepared_text(text, centre))


def append_spread_caption_row(
    primitives: list[primitive_t],
    captions: tuple[tuple[point_t, prepared_text_t], ...],
    bounds: rect_t,
    centre_y: float,
) -> None:
    """Place one ordered caption row with a readable minimum gap."""
    if not captions:
        return
    lefts: list[float] = []
    for anchor, text in captions:
        left = anchor.x - text.width / 2.0
        if lefts:
            previous = captions[len(lefts) - 1][1]
            left = max(left, lefts[-1] + previous.width + SPREAD_CAPTION_GAP)
        lefts.append(left)
    overflow = lefts[-1] + captions[-1][1].width - bounds.right
    if overflow > 0.0:
        lefts = [left - overflow for left in lefts]
    if lefts[0] < bounds.left - 1e-9:
        raise ValueError("terminal captions do not fit below the package")

    for (anchor, text), left in zip(captions, lefts, strict=True):
        centre = point_t(left + text.width / 2.0, centre_y)
        if abs(centre.x - anchor.x) > 0.25:
            primitives.append(
                line_t(
                    anchor,
                    point_t(centre.x, centre_y + text.height / 2.0),
                    CAPTION_LEADER,
                )
            )
        primitives.append(centred_prepared_text(text, centre))


def package_plan(
    primitives: list[primitive_t], bounds: rect_t
) -> package_primitive_plan_t:
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result
