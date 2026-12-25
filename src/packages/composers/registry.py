"""Deterministic registrations for the package composers."""

from src.packages.composers.api import (
    composer_registration_t,
    package_composer_registry_t,
)
from src.packages.composers.axial import compose_axial_cylindrical
from src.packages.composers.bpw34 import compose_bpw34
from src.packages.composers.capacitor_bodies import (
    compose_box,
    compose_capacitor_bead,
    compose_capacitor_disc,
    compose_capacitor_drop,
    compose_radial_can,
)
from src.packages.composers.led_round import compose_led_round
from src.packages.composers.melf import compose_melf
from src.packages.composers.press_pack import compose_press_pack
from src.packages.composers.round_can import compose_round_can_underside
from src.packages.composers.smd_two_terminal import compose_two_terminal_smd
from src.packages.composers.smd_three_terminal import compose_three_terminal_smd
from src.packages.composers.to220 import compose_to220
from src.packages.composers.to92 import compose_to92
from src.packages.composers.transistor_bodies import (
    compose_to204,
    compose_to218,
    compose_to225,
    compose_to243,
    compose_to247,
    compose_to264,
)
from src.packages.models import package_composer_id_t


PACKAGE_COMPOSERS = package_composer_registry_t(
    (
        composer_registration_t(
            package_composer_id_t("axial-cylindrical"), compose_axial_cylindrical
        ),
        composer_registration_t(
            package_composer_id_t("two-terminal-smd"), compose_two_terminal_smd
        ),
        composer_registration_t(
            package_composer_id_t("round-can"), compose_round_can_underside
        ),
        composer_registration_t(package_composer_id_t("melf"), compose_melf),
        composer_registration_t(package_composer_id_t("led-round"), compose_led_round),
        composer_registration_t(
            package_composer_id_t("three-terminal-smd"), compose_three_terminal_smd
        ),
        composer_registration_t(package_composer_id_t("to220"), compose_to220),
        composer_registration_t(
            package_composer_id_t("capacitor-disc"), compose_capacitor_disc
        ),
        composer_registration_t(
            package_composer_id_t("capacitor-bead"), compose_capacitor_bead
        ),
        composer_registration_t(
            package_composer_id_t("capacitor-drop"), compose_capacitor_drop
        ),
        composer_registration_t(
            package_composer_id_t("press-pack"), compose_press_pack
        ),
        composer_registration_t(
            package_composer_id_t("radial-can"), compose_radial_can
        ),
        composer_registration_t(package_composer_id_t("box"), compose_box),
        composer_registration_t(package_composer_id_t("bpw34"), compose_bpw34),
        composer_registration_t(package_composer_id_t("to92"), compose_to92),
        composer_registration_t(package_composer_id_t("to204"), compose_to204),
        composer_registration_t(package_composer_id_t("to218"), compose_to218),
        composer_registration_t(package_composer_id_t("to225"), compose_to225),
        composer_registration_t(package_composer_id_t("to243"), compose_to243),
        composer_registration_t(package_composer_id_t("to247"), compose_to247),
        composer_registration_t(package_composer_id_t("to264"), compose_to264),
    )
)
