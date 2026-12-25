"""Diode-family package, annotation, appearance, and symbol planning policy."""

from dataclasses import replace
from decimal import Decimal

from src.packages.materials import SOLDER_TERMINAL, TIN_LEAD, EPOXY as MATERIAL_EPOXY
from src.families.diode.models import diode_label_t
from src.drawing.styles import colour_t
from src.families.captions import (
    PIN_CAPTION_SIZE,
    compose_with_captions,
    prepare_pin_caption,
)
from src.families.api import (
    DETAILED_LAYOUT,
    illustration_regions,
    scale_strokes,
)
from src.families.api import family_label_t, family_layout_t
from src.families.contract import PACKAGE_CLASS_BY_ID, supports_composer
from src.families.diode.presentation import present_diode
from src.families.models import quantity_t
from src.packages.annotations import (
    axial_appearance_t,
    body_lead_appearance_t,
    body_termination_appearance_t,
    cylindrical_appearance_t,
    package_annotation_t,
    polarity_band_t,
    round_can_appearance_t,
    round_lens_appearance_t,
    smd_finish_t,
    surface_finish_t,
    terminal_caption_t,
)
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.models import (
    package_geometry_kind_t,
    package_material_t,
    resolved_package_instance_t,
)
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    package_visual_profile_t,
)
from src.packages.visual_profiles import nominal_package_profile
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import drawable_package_instance, label_content_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import approved_no_symbol_t, supported_symbol_request_t

BLACK, SILVER = colour_t(0, 0, 0), TIN_LEAD
BLUE, WHITE = colour_t(0.12, 0.25, 0.75), colour_t(0.95, 0.95, 0.95)
_DARK_MARK = colour_t(0.25, 0.28, 0.3)
# Legacy moulded-body materials (docs/visual-design.md §6).
EPOXY = MATERIAL_EPOXY
SMD_TERMINATION = SOLDER_TERMINAL
SMD_OUTLINE = colour_t(0.20, 0.20, 0.20)
SMD_STRIPE = colour_t(0.60, 0.60, 0.60)
_LED_BODY_EDGE = colour_t(0.55, 0.55, 0.55)
_PHOTODIODE_BODY = colour_t(0.86, 0.93, 0.96)
TAN = colour_t(0.7, 0.5, 0.3)


# Names of the terminal that takes the polarity band; some makers write C.
_CATHODE_ROLES = frozenset({"K", "C"})


class diode_family_handler_t:
    family_id = "diode"
    layout = DETAILED_LAYOUT
    captions_pins = True

    def layout_for(
        self, label: family_label_t, content: label_content_t
    ) -> family_layout_t:
        return self.layout

    def present(self, label: family_label_t) -> label_content_t:
        if not isinstance(label, diode_label_t):
            raise TypeError("diode handler requires a diode label")
        return present_diode(label)

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float = 1.0,
    ) -> tuple[illustration_plan_t, ...]:
        if not isinstance(label, diode_label_t):
            raise TypeError("diode handler requires a diode label")
        symbol_bounds, package_bounds = illustration_regions(bounds)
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
            raise TypeError("unresolved diode symbol result")
        instance = drawable_package_instance(label)
        if instance is not None:
            plans.append(
                compose_with_captions(
                    lambda size: _compose_package(
                        label,
                        instance,
                        package_bounds,
                        font_name,
                        metrics,
                        layout_scale,
                        size,
                    ),
                    PIN_CAPTION_SIZE * layout_scale,
                )
            )
        return tuple(plans)


def _compose_package(
    label: diode_label_t,
    instance: resolved_package_instance_t,
    bounds: rect_t,
    font: str,
    metrics: font_metrics_t,
    layout_scale: float,
    caption_size: float | None,
):
    if not supports_composer("diode", instance.composer_id.value):
        raise ValueError("package is incompatible with diode-family semantics")
    terminals = {
        item.terminal_id.value: item.terminal_id for item in instance.topology.terminals
    }
    captions = tuple(
        terminal_caption_t(
            terminals[assignment.terminal],
            prepare_pin_caption(assignment.function, font, metrics, caption_size),
        )
        for assignment in label.pinout
        if caption_size is not None
    )
    cathodes = tuple(
        terminals[assignment.terminal]
        for assignment in label.pinout
        if assignment.function.strip().upper() in _CATHODE_ROLES
    )
    annotation = package_annotation_t(
        captions,
        polarity_band=(
            None
            if not cathodes
            else polarity_band_t(
                cathodes[0],
                _band_colour(label, instance),
            )
        ),
    )
    physical = nominal_package_profile(layout_scale)
    glass = instance.material is package_material_t.GLASS
    profile = (
        axial_visual_profile_t(
            physical,
            Decimal("0.65"),
            Decimal("0.12"),
            minimum_lead_extension_body_ratio=Decimal("0.2"),
            # Illustrative: glass has rounder shoulders than epoxy.
            corner_radius_diameter_ratio=Decimal("0.3" if glass else "0.04"),
            band_inset_body_ratio=Decimal("0.08" if glass else "0.07"),
        )
        if instance.definition.geometry_kind
        is package_geometry_kind_t.AXIAL_CYLINDRICAL
        and instance.composer_id.value != "melf"
        else _physical_profile(instance, physical)
    )
    return PACKAGE_COMPOSERS.resolve(instance.composer_id)(
        instance, _appearance(label, instance), annotation, bounds, profile
    )


def _physical_profile(
    instance: resolved_package_instance_t, nominal: package_visual_profile_t
) -> package_visual_profile_t:
    """The nominal profile, except where it would leave the part unreadable."""
    package_id = instance.definition.package_id.value
    if PACKAGE_CLASS_BY_ID.get(package_id) in {"chip", "led_surface"}:
        # As for chip resistors and capacitors.
        return package_visual_profile_t("diode-chip", Decimal("8"), Decimal("2"))
    if instance.composer_id.value in {"bpw34", "press-pack"}:
        # A 5 mm body would hide its cathode mark; a press-pack fills its space.
        return replace(nominal, maximum_fit_scale=Decimal("2"))
    return nominal


# Emission bands for indicator LEDs by peak or dominant wavelength (nm).
# Boundaries follow the conventional CIE hue names used in LED datasheets.
_LED_EMISSION_COLOURS = (
    (Decimal("400"), colour_t(0.55, 0.30, 0.85)),  # ultraviolet: violet
    (Decimal("450"), colour_t(0.40, 0.25, 0.90)),  # violet / royal blue
    (Decimal("500"), colour_t(0.15, 0.40, 0.95)),  # blue
    (Decimal("570"), colour_t(0.10, 0.75, 0.25)),  # green
    (Decimal("590"), colour_t(0.98, 0.85, 0.10)),  # yellow
    (Decimal("610"), colour_t(1.00, 0.55, 0.05)),  # orange / amber
    (Decimal("760"), colour_t(0.90, 0.10, 0.10)),  # red
)
_INFRARED_LENS = colour_t(0.30, 0.30, 0.35)
_UNKNOWN_LENS = colour_t(0.93, 0.93, 0.93)
_WATER_CLEAR_TINT = 0.35
_NM_FACTORS = {"nm": Decimal(1), "µm": Decimal(1000), "um": Decimal(1000)}
# Accepted spellings of a water-clear lens, compared without case or
# separators. Any other lens text is drawn as diffused.
_WATER_CLEAR_NAMES = frozenset({"waterclear", "clear"})


def _is_water_clear(label: diode_label_t) -> bool:
    lens = label.spec.values.get("lens")
    if not isinstance(lens, str):
        return False
    return "".join(lens.replace("-", " ").split()).casefold() in _WATER_CLEAR_NAMES


def _water_clear_emission(label: diode_label_t) -> colour_t | None:
    """Emission colour for a water-clear lens glow, when the colour is known."""
    if not _is_water_clear(label):
        return None
    wavelength = label.spec.values.get("wavelength")
    if not isinstance(wavelength, quantity_t):
        return None
    nanometres = wavelength.magnitude * _NM_FACTORS.get(wavelength.unit, Decimal(0))
    if nanometres <= 0:
        return None
    return next(
        (item for limit, item in _LED_EMISSION_COLOURS if nanometres < limit),
        _INFRARED_LENS,
    )


def led_lens_colour(label: diode_label_t) -> colour_t:
    """Return a lens colour from the stated wavelength and lens type.

    A diffused lens takes the emission colour; a water-clear lens is drawn
    as a light tint of it. Without a wavelength the lens stays neutral rather
    than implying a colour.
    """
    wavelength = label.spec.values.get("wavelength")
    if not isinstance(wavelength, quantity_t):
        return _UNKNOWN_LENS
    nanometres = wavelength.magnitude * _NM_FACTORS.get(wavelength.unit, Decimal(0))
    if nanometres <= 0:
        return _UNKNOWN_LENS
    colour = next(
        (item for limit, item in _LED_EMISSION_COLOURS if nanometres < limit),
        _INFRARED_LENS,
    )
    if _is_water_clear(label):
        return colour_t(
            *(
                1.0 - _WATER_CLEAR_TINT * (1.0 - channel)
                for channel in (colour.red, colour.green, colour.blue)
            )
        )
    return colour


def _appearance(label: diode_label_t, instance: resolved_package_instance_t):
    body = {
        "black": BLACK,
        "blue": BLUE,
        "metallic": SILVER,
        "natural": WHITE,
        "tan": TAN,
    }[instance.body_colour.value]
    if (
        instance.definition.geometry_kind is package_geometry_kind_t.AXIAL_CYLINDRICAL
        and instance.composer_id.value != "melf"
    ):
        return axial_appearance_t(
            body,
            SILVER,
            surface_finish_t(instance.finish.value),
            instance.material,
        )
    if instance.composer_id.value == "melf":
        return cylindrical_appearance_t(body, SILVER, instance.material)
    if instance.composer_id.value == "two-terminal-smd":
        if label.subtype == "led":
            return _surface_led_appearance(label, instance)
        # Legacy moulded SMD diode: epoxy body, outline, light terminations.
        return body_termination_appearance_t(
            EPOXY if body == BLACK else body,
            SMD_TERMINATION,
            SMD_OUTLINE,
            smd_finish_t.MOULDED,
        )
    if instance.composer_id.value == "round-can":
        return round_can_appearance_t(body, SILVER, BLACK)
    if instance.composer_id.value == "led-round":
        return round_lens_appearance_t(
            led_lens_colour(label),
            SILVER,
            _water_clear_emission(label),
            water_clear=_is_water_clear(label),
        )
    if instance.composer_id.value == "bpw34":
        return body_lead_appearance_t(_PHOTODIODE_BODY, SILVER)
    return body_lead_appearance_t(EPOXY if body == BLACK else body, SILVER)


def _surface_led_appearance(
    label: diode_label_t, instance: resolved_package_instance_t
) -> body_termination_appearance_t:
    finish = {
        "PLCC-2-3528": smd_finish_t.LED_ROUND_CAVITY,
        "LED-2835": smd_finish_t.LED_WINDOW,
    }.get(instance.definition.package_id.value, smd_finish_t.LED_CHIP)
    return body_termination_appearance_t(
        WHITE,
        SMD_TERMINATION,
        _LED_BODY_EDGE,
        finish,
        led_lens_colour(label),
    )


DIODE_FAMILY = diode_family_handler_t()


def _band_colour(
    label: diode_label_t, instance: resolved_package_instance_t
) -> colour_t:
    if instance.composer_id.value == "bpw34":
        return _DARK_MARK
    if instance.composer_id.value == "two-terminal-smd":
        return _DARK_MARK if label.subtype == "led" else SMD_STRIPE
    return WHITE
