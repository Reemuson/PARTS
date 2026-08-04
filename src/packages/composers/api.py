"""Pure package composer and immutable registration contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from src.packages.annotations import package_annotation_t, package_appearance_t
from src.packages.models import package_composer_id_t, resolved_package_instance_t
from src.packages.visual_profiles import composer_visual_profile_t
from src.planning.geometry import rect_t
from src.planning.models import package_primitive_plan_t


class package_composer_t(Protocol):
    def __call__(
        self,
        instance: resolved_package_instance_t,
        appearance: package_appearance_t,
        annotation: package_annotation_t,
        bounds: rect_t,
        visual_profile: composer_visual_profile_t,
    ) -> package_primitive_plan_t: ...


@dataclass(frozen=True, slots=True)
class composer_registration_t:
    composer_id: package_composer_id_t
    compose: package_composer_t


@dataclass(frozen=True, slots=True)
class package_composer_registry_t:
    registrations: tuple[composer_registration_t, ...]

    def __post_init__(self) -> None:
        identities = tuple(item.composer_id for item in self.registrations)
        if len(set(identities)) != len(identities):
            raise ValueError("duplicate package composer registration")

    def resolve(self, composer_id: package_composer_id_t) -> package_composer_t:
        for registration in self.registrations:
            if registration.composer_id == composer_id:
                return registration.compose
        raise KeyError(composer_id.value)
