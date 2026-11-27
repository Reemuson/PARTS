"""Generic placement of prepared package terminal captions."""

from src.drawing.primitives import primitive_t, validate_primitive_bounds
from src.packages.annotations import package_annotation_t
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


def package_plan(
    primitives: list[primitive_t], bounds: rect_t
) -> package_primitive_plan_t:
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result
