"""Shared physical material colours (docs/visual-design.md §6).

One definition per material, used by every family and composer. Values are
the recovered legacy palette. Electrical symbol connections are not physical
material and stay black (``src.symbols.composers.common``).
"""

from src.drawing.styles import colour_t

# Tin-plated leads and wires (legacy metallic lead base, #BFBFBF).
TIN_LEAD = colour_t(0.75, 0.75, 0.75)
# Solder-coated SMD terminations and pads.
SOLDER_TERMINAL = colour_t(0.80, 0.80, 0.80)
# Exposed metal mounting tabs (TO-220, TO-218 heat spreaders).
TAB_METAL = colour_t(0.82, 0.82, 0.82)
# Nickel-plated metal cans and their rolled rim.
CAN_NICKEL = colour_t(0.78, 0.77, 0.76)
CAN_RIM = colour_t(0.68, 0.67, 0.66)
# Moulded epoxy bodies.
EPOXY = colour_t(0.12, 0.12, 0.12)
# Moulding recesses, scallops, divots and lobes (shadowed epoxy). The tone
# keeps about 2:1 contrast with the body so the feature survives printing.
MOULD_RECESS = colour_t(0.34, 0.34, 0.34)


def bevel_colour(colour: colour_t) -> colour_t:
    """A body colour as a slanted face catches the light (illustrative)."""
    # Lightens epoxy 0.12 to the 0.30 edge-bevel tone.
    lighten = 0.205
    return colour_t(
        *(
            channel + (1.0 - channel) * lighten
            for channel in (colour.red, colour.green, colour.blue)
        )
    )


# Bevelled edge of a moulded epoxy face, to two decimals.
_EPOXY_BEVEL = bevel_colour(EPOXY)
EDGE_BEVEL = colour_t(
    *(
        round(channel, 2)
        for channel in (_EPOXY_BEVEL.red, _EPOXY_BEVEL.green, _EPOXY_BEVEL.blue)
    )
)
# Through holes and mounting holes.
HOLE = colour_t(1.0, 1.0, 1.0)
# Glass (axial signal diodes): orange body family.
GLASS_TOP = colour_t(0.90, 0.40, 0.10)
GLASS_MIDDLE = colour_t(0.78, 0.32, 0.06)
GLASS_BOTTOM = colour_t(0.40, 0.16, 0.03)
# Dipped ceramic (#e2ad58) and its coating ink/rim (#c27f49).
CERAMIC = colour_t(0.886, 0.678, 0.345)
CERAMIC_INK = colour_t(0.761, 0.498, 0.286)
