"""Deterministic registrations for the Phase 3 package composers."""

from src.packages.composers.api import (
    composer_registration_t,
    package_composer_registry_t,
)
from src.packages.composers.axial import compose_axial_cylindrical
from src.packages.composers.round_can import compose_round_can_underside
from src.packages.composers.smd_two_terminal import compose_two_terminal_smd
from src.packages.models import package_composer_id_t


PHASE_3_COMPOSERS = package_composer_registry_t(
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
    )
)
