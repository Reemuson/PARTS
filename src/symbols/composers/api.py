"""Pure symbol composer and immutable registry contracts."""

from dataclasses import dataclass
from typing import Protocol

from src.planning.geometry import rect_t
from src.planning.models import symbol_primitive_plan_t
from src.symbols.models import symbol_composer_id_t, symbol_parameters_t


class symbol_composer_t(Protocol):
    def __call__(
        self, parameters: symbol_parameters_t, bounds: rect_t
    ) -> symbol_primitive_plan_t: ...


@dataclass(frozen=True, slots=True)
class symbol_composer_registration_t:
    composer_id: symbol_composer_id_t
    compose: symbol_composer_t


@dataclass(frozen=True, slots=True)
class symbol_composer_registry_t:
    registrations: tuple[symbol_composer_registration_t, ...]

    def __post_init__(self) -> None:
        ids = tuple(item.composer_id for item in self.registrations)
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate symbol composer registration")

    def resolve(self, composer_id: symbol_composer_id_t) -> symbol_composer_t:
        for item in self.registrations:
            if item.composer_id == composer_id:
                return item.compose
        raise KeyError(composer_id.value)
