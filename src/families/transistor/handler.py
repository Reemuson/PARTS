"""Transistor-family package and symbol planning policy."""

from decimal import Decimal

from src.config.models import transistor_label_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.families.api import family_label_t, family_layout_t
from src.families.transistor.presentation import present_transistor
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    prepared_text_t,
    round_can_appearance_t,
    terminal_caption_t,
)
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import drawable_package_instance, label_content_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import approved_no_symbol_t, supported_symbol_request_t

BLACK = colour_t(0, 0, 0)
SILVER = colour_t(0.75, 0.75, 0.75)
BODY_COLOURS = {"black": BLACK, "metallic": SILVER}
CAPTION_SIZE = 6.0


class transistor_family_handler_t:
    family_id = "transistor"
    layout = family_layout_t(0.60)

    def present(self, label: family_label_t) -> label_content_t:
        if not isinstance(label, transistor_label_t):
            raise TypeError("transistor handler requires a transistor label")
        return present_transistor(label)

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
    ):
        if not isinstance(label, transistor_label_t):
            raise TypeError("transistor handler requires a transistor label")
        available_height = bounds.height - 3.0
        package_height = available_height * 0.55
        package_bounds = rect_t(
            bounds.left, bounds.bottom, bounds.width, package_height
        )
        symbol_bounds = rect_t(
            bounds.left,
            bounds.bottom + package_height + 3.0,
            bounds.width,
            available_height - package_height,
        )
        plans: list[illustration_plan_t] = []
        if isinstance(label.symbol, supported_symbol_request_t):
            plans.append(
                SYMBOL_COMPOSERS.resolve(label.symbol.composer_id)(
                    label.symbol.parameters, symbol_bounds
                )
            )
        elif not isinstance(label.symbol, approved_no_symbol_t):
            raise TypeError("unresolved transistor symbol result")
        instance = drawable_package_instance(label)
        if instance is not None:
            plans.append(
                PACKAGE_COMPOSERS.resolve(instance.composer_id)(
                    instance,
                    _appearance(instance),
                    package_annotation_t(_captions(label, font_name, metrics)),
                    package_bounds,
                    package_visual_profile_t(
                        "package-miniature", Decimal("4.5"), Decimal("1")
                    ),
                )
            )
        return tuple(plans)


def _captions(label: transistor_label_t, font_name: str, metrics: font_metrics_t):
    """Prepare upper-case pin-function captions (E, B, C, G, D, S, MT1...)."""
    instance = drawable_package_instance(label)
    assert instance is not None
    ascent, descent = metrics.ascent_descent(font_name, CAPTION_SIZE)
    style = text_style_t(font_name, CAPTION_SIZE, fill_t(BLACK))
    terminals = {
        item.terminal_id.value: item.terminal_id for item in instance.topology.terminals
    }
    captions = []
    for assignment in label.pinout:
        text = assignment.function.upper()
        captions.append(
            terminal_caption_t(
                terminals[assignment.terminal],
                prepared_text_t(
                    text,
                    metrics.text_width(text, font_name, CAPTION_SIZE),
                    ascent - descent,
                    style,
                    -descent,
                ),
            )
        )
    return tuple(captions)


def _appearance(instance):
    body = BODY_COLOURS.get(instance.body_colour.value, BLACK)
    if instance.composer_id.value == "round-can":
        return round_can_appearance_t(SILVER, SILVER, BLACK)
    return body_lead_appearance_t(body, SILVER)


TRANSISTOR_FAMILY = transistor_family_handler_t()
