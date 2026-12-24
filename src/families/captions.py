"""Shared preparation of package pin captions (docs/visual-design.md §6)."""

from collections.abc import Callable, Iterable, Sequence

from src.core.fonts import load_regular_font
from src.drawing.primitives import text_run_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.packages.annotations import prepared_text_t
from src.packages.models import terminal_assignment_t
from src.planning.models import illustration_plan_t, package_primitive_plan_t
from src.planning.text_metrics import font_metrics_t

# Approved nominal pin-caption size on L7144 (regular weight).
PIN_CAPTION_SIZE = 3.5
# Sizes tried for a name too long for its package; the last is about 2.5 pt.
_CAPTION_STEPS = (1.0, 0.85, 0.7)
_BLACK = colour_t(0.0, 0.0, 0.0)


def prepare_pin_caption(
    text: str, font: str, metrics: font_metrics_t, size: float = PIN_CAPTION_SIZE
) -> prepared_text_t:
    """Measure one pin caption in the embedded regular face.

    ``font`` is the label (bold) face; captions use the approved regular
    weight instead, explicitly, with no system-font fallback.

    The box is the capital height with the baseline at its foot, so placement
    centres the ink (optical alignment) and not the empty descender space.
    Terminal names use capitals, digits and signs only.
    """
    del font
    font = load_regular_font()
    return prepared_text_t(
        text,
        metrics.text_width(text, font, size),
        metrics.cap_height(font, size),
        text_style_t(font, size, fill_t(_BLACK)),
        0.0,
    )


def compose_with_captions(
    compose: Callable[[float | None], package_primitive_plan_t], size: float
) -> package_primitive_plan_t:
    """Draw a package, giving up caption size before failing for a long name.

    ``compose`` draws with captions of the given size, or with none. Any name is
    a valid terminal name, so a long one must not reject the label; the planner
    reports what was reduced or left off (``caption_findings``).
    """
    failure: ValueError | None = None
    for size_or_none in (*(size * step for step in _CAPTION_STEPS), None):
        try:
            return compose(size_or_none)
        except ValueError as error:
            failure = failure or error
    assert failure is not None
    raise failure


def caption_findings(
    pinout: Sequence[terminal_assignment_t],
    plans: Iterable[illustration_plan_t],
    size: float,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return (size reductions, terminals whose name was left off)."""
    drawn = [
        run
        for plan in plans
        if isinstance(plan, package_primitive_plan_t)
        for run in plan.primitives
        if isinstance(run, text_run_t)
    ]
    names = {item.function.upper() for item in pinout}
    sizes = {run.style.font_size for run in drawn if run.text.upper() in names}
    if not sizes:
        return (), tuple(item.terminal for item in pinout)
    smallest = min(sizes)
    if smallest >= size - 1e-6:
        return (), ()
    return (f"pin names {size:.2f}->{smallest:.2f} pt",), ()
