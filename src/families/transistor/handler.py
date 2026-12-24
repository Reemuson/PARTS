"""Transistor-family package and symbol planning policy."""

from src.packages.orientation import resolve_view_turn
from src.packages.materials import TIN_LEAD, EPOXY as MATERIAL_EPOXY
from src.families.transistor.models import transistor_label_t
from src.drawing.styles import colour_t
from src.families.api import (
    DEFAULT_SPLIT,
    DETAILED_LAYOUT,
    METAL_CAN_SPLIT,
    family_label_t,
    family_layout_t,
    illustration_regions,
    scale_strokes,
)
from src.families.captions import (
    PIN_CAPTION_SIZE,
    compose_with_captions,
    prepare_pin_caption,
)
from src.families.transistor.presentation import present_transistor
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    round_can_appearance_t,
    terminal_caption_t,
)
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.visual_profiles import nominal_package_profile
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import drawable_package_instance, label_content_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import approved_no_symbol_t, supported_symbol_request_t

BLACK = colour_t(0, 0, 0)
# Legacy moulded-epoxy body and tinned-lead greys (docs/visual-design.md §6).
EPOXY = MATERIAL_EPOXY
SILVER = TIN_LEAD
_METAL_CAN_COMPOSERS = frozenset({"round-can", "to204"})
BODY_COLOURS = {"black": EPOXY, "metallic": SILVER}


class transistor_family_handler_t:
    family_id = "transistor"
    layout = DETAILED_LAYOUT
    captions_pins = True

    def layout_for(
        self, label: family_label_t, content: label_content_t
    ) -> family_layout_t:
        return self.layout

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
        layout_scale: float = 1.0,
    ):
        if not isinstance(label, transistor_label_t):
            raise TypeError("transistor handler requires a transistor label")
        instance = drawable_package_instance(label)
        symbol_bounds, package_bounds = illustration_regions(
            bounds,
            METAL_CAN_SPLIT
            if instance is not None
            and instance.composer_id.value in _METAL_CAN_COMPOSERS
            else DEFAULT_SPLIT,
        )
        plans: list[illustration_plan_t] = []
        if isinstance(label.symbol, supported_symbol_request_t):
            plans.append(
                scale_strokes(
                    SYMBOL_COMPOSERS.resolve(label.symbol.composer_id)(
                        label.symbol.parameters, symbol_bounds
                    ),
                    layout_scale,
                    symbol_bounds,
                )
            )
        elif not isinstance(label.symbol, approved_no_symbol_t):
            raise TypeError("unresolved transistor symbol result")
        if instance is not None:
            turn = resolve_view_turn(
                instance.definition.geometry_kind,
                tuple(item.terminal_id.value for item in instance.topology.terminals),
                {item.terminal: item.function for item in label.pinout},
            )
            plans.append(
                compose_with_captions(
                    lambda size: PACKAGE_COMPOSERS.resolve(instance.composer_id)(
                        instance,
                        _appearance(instance),
                        package_annotation_t(
                            ()
                            if size is None
                            else _captions(label, font_name, metrics, size),
                            view_turn=turn,
                        ),
                        package_bounds,
                        nominal_package_profile(layout_scale),
                    ),
                    PIN_CAPTION_SIZE * layout_scale,
                )
            )
        return tuple(plans)


def _captions(
    label: transistor_label_t,
    font_name: str,
    metrics: font_metrics_t,
    size: float,
):
    """Prepare upper-case pin-function captions (E, B, C, G, D, S, MT1...)."""
    instance = drawable_package_instance(label)
    assert instance is not None
    terminals = {
        item.terminal_id.value: item.terminal_id for item in instance.topology.terminals
    }
    captions = [
        terminal_caption_t(
            terminals[assignment.terminal],
            prepare_pin_caption(
                assignment.function.upper(),
                font_name,
                metrics,
                size,
            ),
        )
        for assignment in label.pinout
    ]
    return tuple(captions)


def _appearance(instance):
    body = BODY_COLOURS.get(instance.body_colour.value, EPOXY)
    if instance.composer_id.value == "round-can":
        return round_can_appearance_t(SILVER, SILVER, BLACK)
    return body_lead_appearance_t(body, SILVER)


TRANSISTOR_FAMILY = transistor_family_handler_t()
