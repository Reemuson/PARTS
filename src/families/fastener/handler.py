"""Fastener-family handler: stacked layout and side-profile illustration."""

from __future__ import annotations

from src.families.api import family_label_t, family_layout_t
from src.families.fastener.models import fastener_spec_t
from src.families.fastener.presentation import present_fastener
from src.mechanical.appearance import appearance_for
from src.mechanical.nut_drawing import compose_nut
from src.mechanical.nuts import nut_geometry_t
from src.mechanical.side_profile import compose_screw
from src.mechanical.washer_drawing import compose_washer
from src.mechanical.washers import washer_geometry_t
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t, package_primitive_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import label_content_t

# Content-height text above a full-width illustration that keeps at least 29 %
# of the cell height (the former fixed 71 % text region is now the maximum).
STACKED_LAYOUT = family_layout_t(1.0, stacked_illustration_floor=0.29)


def _spec(label: family_label_t) -> fastener_spec_t:
    spec = getattr(label, "spec", None)
    if not isinstance(spec, fastener_spec_t):
        raise TypeError("fastener handler requires a fastener label")
    return spec


class fastener_family_handler_t:
    family_id = "fastener"
    layout = STACKED_LAYOUT
    captions_pins = False

    def present(self, label: family_label_t) -> label_content_t:
        return present_fastener(getattr(label, "part_number", None), _spec(label))

    def layout_for(
        self, label: family_label_t, content: label_content_t
    ) -> family_layout_t:
        return self.layout

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float = 1.0,
    ) -> tuple[illustration_plan_t, ...]:
        spec = _spec(label)
        appearance = appearance_for(spec.material, spec.finish)
        geometry = spec.geometry
        arguments = (appearance, bounds, font_name, metrics, layout_scale)
        if isinstance(geometry, nut_geometry_t):
            return (
                package_primitive_plan_t(compose_nut(geometry, *arguments).primitives),
            )
        if isinstance(geometry, washer_geometry_t):
            return (
                package_primitive_plan_t(
                    compose_washer(geometry, *arguments).primitives
                ),
            )
        profile = compose_screw(geometry, *arguments)
        return (package_primitive_plan_t(profile.primitives),)


FASTENER_FAMILY = fastener_family_handler_t()
