"""Transistor-family package and symbol planning policy."""

from decimal import Decimal

from src.config.models import transistor_label_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.families.api import family_label_t, family_layout_t
from src.families.transistor.presentation import present_transistor
from src.packages.annotations import body_lead_appearance_t, package_annotation_t, prepared_text_t, terminal_caption_t, round_can_appearance_t
from src.packages.composers.registry import PHASE_3_COMPOSERS
from src.packages.models import resolved_package_instance_t
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import label_content_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import approved_no_symbol_t, supported_symbol_request_t

BLACK = colour_t(0, 0, 0)


class transistor_family_handler_t:
    family_id = "transistor"
    layout = family_layout_t(0.60)

    def present(self, label: family_label_t) -> label_content_t:
        if not isinstance(label, transistor_label_t):
            raise TypeError("transistor handler requires a transistor label")
        return present_transistor(label)

    def compose_illustrations(self, label, bounds: rect_t, font_name: str, metrics: font_metrics_t):
        if not isinstance(label, transistor_label_t):
            raise TypeError("transistor handler requires a transistor label")
        half = (bounds.height - 3.0) / 2.0
        package_bounds = rect_t(bounds.left, bounds.bottom, bounds.width, half)
        symbol_bounds = rect_t(bounds.left, bounds.bottom + half + 3.0, bounds.width, half)
        plans = []
        if isinstance(label.symbol, supported_symbol_request_t):
            plans.append(SYMBOL_COMPOSERS.resolve(label.symbol.composer_id)(label.symbol.parameters, symbol_bounds))
        elif not isinstance(label.symbol, approved_no_symbol_t):
            raise TypeError("unresolved transistor symbol result")
        if label.package_instance is not None:
            captions = tuple(terminal_caption_t(
                next(item.terminal_id for item in label.package_instance.topology.terminals if item.terminal_id.value == assignment.terminal),
                prepared_text_t(assignment.function, metrics.text_width(assignment.function, font_name, 4.5), 5.4, text_style_t(font_name, 4.5, fill_t(BLACK))),
            ) for assignment in label.pinout)
            annotation = package_annotation_t(captions)
            appearance = (round_can_appearance_t(BLACK, BLACK, BLACK)
                if label.package_instance.composer_id.value == "round-can"
                else body_lead_appearance_t(BLACK, BLACK))
            plans.append(PHASE_3_COMPOSERS.resolve(label.package_instance.composer_id)(label.package_instance, appearance, annotation, package_bounds, package_visual_profile_t("package-miniature", Decimal("3"), Decimal("1"))) )
        return tuple(plans)


TRANSISTOR_FAMILY = transistor_family_handler_t()
