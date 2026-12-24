"""Explicit per-composer visual profiles; no universal package scale."""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class package_visual_profile_t:
    profile_id: str
    nominal_points_per_mm: Decimal
    maximum_fit_scale: Decimal
    stroke_scale: Decimal = Decimal("1")
    # Longest outline of a range that must stay ordered by drawn length.
    longest_outline_mm: Decimal | None = None

    def __post_init__(self) -> None:
        if not self.profile_id.strip():
            raise ValueError("visual profile ID must contain text")
        for name, value in (
            ("nominal points per millimetre", self.nominal_points_per_mm),
            ("maximum fit scale", self.maximum_fit_scale),
            ("stroke scale", self.stroke_scale),
        ):
            if not value.is_finite() or value <= 0:
                raise ValueError(f"{name} must be finite and positive")


@dataclass(frozen=True, slots=True)
class axial_visual_profile_t:
    physical_fit: package_visual_profile_t
    lead_extension_body_ratio: Decimal
    lead_width_body_ratio: Decimal
    # Leads may shorten to this ratio before the body loses nominal scale.
    minimum_lead_extension_body_ratio: Decimal | None = None
    corner_radius_diameter_ratio: Decimal = Decimal("0")
    band_inset_body_ratio: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        for name, value in (
            ("axial lead extension ratio", self.lead_extension_body_ratio),
            ("axial lead width ratio", self.lead_width_body_ratio),
        ):
            if not value.is_finite() or value <= 0:
                raise ValueError(f"{name} must be finite and positive")


composer_visual_profile_t = package_visual_profile_t | axial_visual_profile_t


# Approved nominal package scale (docs/visual-design.md §6): legacy 2.0 pt/mm,
# never enlarged beyond nominal, reduced only to fit the planned bounds.
NOMINAL_PACKAGE_PROFILE = package_visual_profile_t(
    "package-nominal", Decimal("2.0"), Decimal("1")
)


def nominal_package_profile(
    layout_scale: float, enlargement: Decimal = Decimal("1")
) -> package_visual_profile_t:
    """The approved 2.0 pt/mm nominal, scaled with the label layout scale.

    ``enlargement`` is the documented small-package exception (up to that
    multiple of nominal when space allows) for identification illustrations
    whose markings would otherwise be illegible (docs/visual-design.md §6).
    """
    if layout_scale == 1.0 and enlargement == 1:
        return NOMINAL_PACKAGE_PROFILE
    return package_visual_profile_t(
        "package-nominal",
        NOMINAL_PACKAGE_PROFILE.nominal_points_per_mm
        * Decimal(str(round(layout_scale, 6))),
        enlargement,
    )


def enlarged_package_profile(
    profile: package_visual_profile_t, factor: Decimal
) -> package_visual_profile_t:
    """Let a small package grow to ``factor`` x nominal where the bounds allow.

    A documented exception for recognition and pin legibility
    (docs/visual-design.md section 6); the planned bounds still limit the fit.
    """
    return replace(profile, maximum_fit_scale=max(profile.maximum_fit_scale, factor))
