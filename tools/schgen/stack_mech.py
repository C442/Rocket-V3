"""Shared mechanics of the 3-board avionics stack (Power/IO bottom, Core middle, RF top).

Every board layout (tools/pcbgen) takes outline, holes, notches and the stack-connector positions from here, so
the three boards stay mechanically identical. Coordinates are KiCad board coordinates in mm, seen from the TOP
(forward / nose side). ANG = polar angle in degrees, counter-clockwise seen from the top, 0 deg = +X.

+X (ANG 0) is the HARNESS SIDE: the board-to-board harnesses (power J601/J602 <-> core, core J603/J604 <-> RF)
run up along this side of the stack.
"""
import math

CX, CY = 100.0, 100.0          # board centre in the .kicad_pcb
R_BOARD = 35.0                 # outline radius (Ø70.0 mm), airframe 76 mm ID -> ~3 mm to the wall
THICKNESS = 1.6
STANDOFF = 12.0                # board-to-board spacing (M2.5 standoffs)
# Below the stack (Ben, 2026-12-07): ~16 mm standoffs from the Power/IO bottom side to the mission board, so the
# vertical JST GH plugs + cable bends fit; the mission board gets a notch at ANG 180 for the XT30 battery lead.
STANDOFF_BELOW = 16.0
MISSION_NOTCH_ANG = 180.0

# 4x M2.5 on a Ø60 bolt circle, on the diagonals so the 4 quadrants (0/90/180/270 deg) stay free for connectors
HOLE_R = 30.0
HOLE_ANGLES = (45.0, 135.0, 225.0, 315.0)
HOLE_DRILL = 2.7               # NPTH
HOLE_KEEPOUT = 6.0             # Ø keep-out for screw head / standoff

# Cable pass-through notches in the rim: (angle, width along the rim, depth into the board).
# None yet: the Power/IO board is the bottom board, all its cables leave aft from its bottom side, and every
# rim quadrant is taken by connectors (servo 90/270, input 180, CAN/EXP 0). A notch only pays off where a cable
# has to pass a board (core/RF); it gets defined here when that case exists and is then cut in every board.
NOTCHES = ()

EDGE_CLEAR = 0.5               # copper to board edge (JLCPCB: >= 0.3)


def polar(r, ang):
    """(x, y) board coordinates of radius r at angle ang (deg, CCW seen from the top, 0 = +X)."""
    a = math.radians(ang)
    return CX + r * math.cos(a), CY - r * math.sin(a)


def holes():
    return [polar(HOLE_R, a) for a in HOLE_ANGLES]


# Stack connectors Power/IO J601/J602 (top side) <-> Core J601/J602 (bottom side): JST GH 15p vertical,
# straight 1:1 harnesses on the harness side. Both lie tangential at ANG 0; J601 outer, J602 inner, with a
# ~2.7 mm channel between them for the escape vias of the outer row.
# (radius of the connector centre, angle) - the pin row faces the board centre.
# Core board (Ben, 2026-12-07): its mating connectors on the bottom side are offset sideways from these positions
# (not straight above), so two mated plugs fit in the 12 mm gap and the 1:1 cables form a short loop.
STACK_CONN = {"J601": (28.9, 0.0), "J602": (19.5, 0.0)}
