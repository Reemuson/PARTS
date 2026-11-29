"""Exact length conversion and PDF point scale."""

from decimal import Decimal

MM_PER_INCH = Decimal("25.4")
POINTS_PER_INCH = 72.0
POINTS_PER_MM = POINTS_PER_INCH / float(MM_PER_INCH)
