"""Power/IO board placement (KiCad 9 python):  python pio_place.py

Zones follow the schematic blocks. Angles: CCW seen from the top, 0 deg = +X = harness side (stack_mech.py).

BOTTOM (aft, faces the mission board; every external cable leaves here, axially):
    90 deg   SERVO1-4 (J401-J404) on the rim, PTC fuses + series R + ESD radially inward
    270 deg  SERVO5-8 (J405-J408), same pattern
    180 deg  XT30 battery (J101), PAD umbilical (J102, 207.5 deg), ARM switch (J301, 150 deg)
    0 deg    EXP (J502, -13 deg) and CAN (J501, 23 deg) with the CAN transceiver, ESD and fuses inward
TOP (forward, under the core board):
    0 deg    stack connectors J601 (outer) / J602 (inner)
    180 deg  power input: eFuses U101 (battery) / U102 (pad), shunt R101 + INA228 U103
    90 deg   SERVO_A buck U301/L301, 270 deg SERVO_B buck U302/L302 (switch nodes far from J601/J602)
    centre   5 V buck U201/L201, 3V3 LDO U202, servo-enable logic U303
    rim      test points in two arcs (90 / 270 deg), status LEDs at 147-159 deg
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbgen  # noqa: E402
from pcbgen import M, Placement, text, _box  # noqa: E402
import pcbnew  # noqa: E402

AV = os.path.normpath(os.path.join(HERE, "..", ".."))
BOARD = os.path.join(AV, "power_io")
NET = os.path.join(BOARD, "output", "pcb.net")
PCB = os.path.join(BOARD, "power_io.kicad_pcb")
CLI = r"C:\Users\liesb\AppData\Local\Programs\KiCad\9.0\bin\kicad-cli.exe"

P = Placement()
TOP, BOT = "top", "bottom"

# ---------------------------------------------------------------- mechanics
for i, (x, y) in enumerate(M.holes(), 1):
    P.at("H%d" % i, x, y, 0, TOP)

# ---------------------------------------------------------------- bottom: servo outputs
# per channel: connector on the rim (pins inward), PTC fuse radial behind it (pad 1 = rail inward), series R in
# the gap on the pin-1 side; the 4-ch SIG ESD and the rail TVS sit on the centre line of each group.
SERVO_ANG = {"J401": 116.25, "J402": 98.75, "J403": 81.25, "J404": 63.75,
             "J405": 243.75, "J406": 261.25, "J407": 278.75, "J408": 296.25}
for j, a in SERVO_ANG.items():
    n = j[-1]
    P.polar(j, 30.5, a, BOT, face=(0, 1))                 # pin row towards the centre
    P.polar("F40" + n, 22.6, a, BOT, face=(-1, 0))        # pad 1 (SERVO rail) inward, pad 2 -> connector
    P.rel("R40" + n, j, -2.6, 4.1, 0)                     # right at pin 1
for u, d, a in (("U401", "D401", 90), ("U402", "D402", 270)):
    P.polar(u, 18.0, a, BOT, face=(0, 1))                 # between the two middle fuses
    P.polar(d, 14.5, a, BOT, face=(0, 1))

# ---------------------------------------------------------------- bottom: battery / pad / arm
x, y = M.polar(30.0, 180)
P.at("J101", x, y + 0.5, 90, BOT)                          # XT30 body centre 1.4 above the 180 deg axis (frames clear J102 / J301)
P.polar("J102", 30.0, 207.5, BOT, face=(0, 1))          # its frame clear of the XT30's
P.rel("D102", "J102", -0.9, 5.0, 0)                        # TVS on PAD_V_IN (pins 1/2)
P.rel("U104", "J102", 3.2, 5.0, 90)                        # UART ESD (pins 5/6)
P.rel("R110", "J102", 2.6, 7.6, 90)
P.rel("R111", "J102", 3.8, 7.6, 90)
P.polar("J301", 30.5, 150, BOT, face=(0, 1))
P.rel("D302", "J301", 0.6, 4.6, 0)
P.rel("R324", "J301", 0.6, 6.6, 90)

# ---------------------------------------------------------------- bottom: expansion (J502, -13 deg)
# local frame of J502: x along the pin row (pin n at -8.125 + 1.25 (n-1)), +y towards the centre.
# row y=5: TVS/ESD per pin group, row y=7.8: series R / I2C pull-ups under their pins, y=12: rail PTC fuses
P.polar("J502", 29.3, -13, BOT, face=(0, 1))
J5 = lambda n: -8.125 + 1.25 * (n - 1)
for ref, lx, ly, r in (("D502", -9.4, 6.0, 90), ("D503", -6.9, 6.0, 90), ("D504", -4.7, 5.0, 0),
                       ("U503", -1.25, 5.0, 90), ("U504", J5(11), 5.0, 90), ("D505", J5(14), 5.0, 0),
                       ("F502", -9.4, 11.2, 90), ("F503", -5.0, 11.2, 90), ("F504", J5(6) + 1.0, 11.2, 90),
                       ("R511", J5(9), 10.0, 90)):
    P.rel(ref, "J502", lx, ly, r)
for ref, pin in (("R512", 5), ("R513", 6), ("R504", 7), ("R505", 8), ("R506", 9),
                 ("R507", 11), ("R508", 12), ("R509", 13), ("R510", 14)):
    P.rel(ref, "J502", J5(pin), 7.8, 90)

# ---------------------------------------------------------------- bottom: CAN (J501, 23 deg)
P.polar("J501", 30.5, 25, BOT, face=(0, 1))
for ref, lx, ly, r in (("U502", -1.45, 5.3, 90), ("D501", 4.5, 4.6, 0), ("F501", 4.5, 9.0, 90),
                       ("JP501", -1.9, 5.3, 90), ("JP502", 1.0, 5.3, 90),
                       ("R502", -2.9, 12.0, 90), ("R503", 0.0, 12.0, 90), ("C503", -1.45, 13.8, 0),
                       ("U501", -2.8, 26.8, 270)):
    P.rel(ref, "J501", lx, ly, r)
P.pos.pop("F501"); P.rel("F501", "J501", 1.0, 9.4, 0)     # behind the jumpers: sector clear of H1 and EXP

# ---------------------------------------------------------------- top: stack connectors
for j, (r, a) in M.STACK_CONN.items():
    P.polar(j, r, a, TOP, face=(0, 1))

# ---------------------------------------------------------------- top: power input (180 deg)
P.at("U101", 78.4, 98.5, 0, TOP)                           # IN left (pin 5), OUT right (pin 6)
P.at("R101", 88.5, 94.6, 0, TOP)                           # shunt VBAT_EFUSE -> VBAT_PROT
P.at("U103", 95.0, 94.6, 0, TOP)                           # INA228 in line right of the shunt (Kelvin)
P.at("U102", 78.4, 109.5, 0, TOP)
# eFuse groups (U101 battery, U102 pad), each one rigid block in the IC frame: UVLO/OVLO divider as a column at
# the left pins (EN, OVLO), ITIMER / ILM / DVDT parts as a column at the right pins, input cap(s) above IN.
for u, k, cin in (("U101", 0, ("C101", "C102")), ("U102", 4, ("C105",))):
    n = lambda i: "%d" % (100 + k + i)
    for i, (ref, y) in enumerate((("R" + n(2), -1.05), ("R" + n(3), 0.0), ("R" + n(4), 1.05))):
        P.rel(ref, u, -2.55, y, 0)
    tim, ilm, dvdt = ("C103", "R105", "C104") if u == "U101" else ("C106", "R109", "C107")
    for ref, y in ((tim, -1.05), (ilm, 0.0), (dvdt, 1.05)):
        P.rel(ref, u, 3.15, y, 0)          # 0.6 mm gap: room for the GND pin 8 via
    for i, c in enumerate(cin):
        # C101 turned 180 deg: its VBAT_IN pad sits right above the IN bar, so IN and both caps join in one
        # solid copper area (no neck between a GND pad and the OUT bar)
        P.rel(c, u, 0.0 if len(cin) == 1 else (-1.6 + 3.2 * i), -2.35, 180 if c == "C101" else 0)
# VBAT_SENSE divider + filter (R112/R113, R114, C110 -> J601 pin 15): one row near the J601 end
for i, ref in enumerate(("R112", "R113", "R114", "C110")):
    P.at(ref, 106.0 + 1.25 * i, 92.0, 90, TOP)

# ---------------------------------------------------------------- top: servo bucks
# one row per buck (U301 local frame, U302 = the same turned 180 deg): output caps | L | IC | input caps,
# every cap upright with its GND pad on the PGND side (local -y) so one short top-layer PGND strip closes both
# the input loop (PVIN 10-12 / PGND 15-16) and the output loop; SS / FB parts below the IC (quiet side).
P.at("U301", 100.0, 77.0, 0, TOP)                          # SW pins 1-3 left, PVIN 10-12 right
P.at("U302", 100.0, 123.0, 180, TOP)
for u, k in (("U301", "30"), ("U302", "31")):
    L = "L301" if u == "U301" else "L302"
    P.rel(L, u, -4.8, 0.0, 180)
    for ref, lx, ly, r in ((k + "3", 2.7, -0.4, 90), (k + "1", 4.3, -0.4, 90), (k + "2", 6.4, -0.4, 90),
                           (k + "5", -8.4, -0.4, 90), (k + "6", -10.5, -0.4, 90), (k + "7", -12.6, -0.4, 90),
                           (k + "4", 1.6, 3.2, 90)):
        P.rel("C" + ref, u, lx, ly, r)
    P.rel("R" + k + "6", u, -0.6, 3.2, 270)                  # FB pad next to the FB pin, GND pad away
    P.rel("R" + k + "5", u, -1.8, 3.2, 90)

# ---------------------------------------------------------------- top: logic supplies, enable logic
# one row in the centre, power flowing towards J602: Cin | U201 | L201 | Cout (+5V) | U202 LDO | Cout (+3V3)
P.at("U201", 94.0, 101.8, 0, TOP)                          # VIN pins 2/3 left, SW/VOS right
for ref, lx, ly, r in (("C202", -2.2, 0.0, 90), ("C201", -3.9, 0.0, 90), ("L201", 4.0, 0.0, 0),
                       ("C203", 7.4, 0.0, 90), ("C204", 9.5, 0.0, 90), ("C205", 11.7, 0.0, 90),
                       ("U202", 15.0, 0.0, 0), ("C206", 18.3, 0.0, 90), ("C207", 20.0, 0.0, 90)):
    P.rel(ref, "U201", lx, ly, r)
P.at("U303", 110.4, 111.8, 0, TOP)

# ---------------------------------------------------------------- top: test points, LEDs (rim)
TP_TOP = ["TP606", "TP604", "TP601", "TP602", "TP603"]        # GND, SERVO_A, VBAT_PROT, +5V, +3V3
TP_BOT = ["TP607", "TP605", "TP608", "TP609"]                 # GND, SERVO_B, SDA, SCL
for i, t in enumerate(TP_TOP):
    P.polar(t, 31.8, 109.0 - i * 9.5, TOP, face=(0, 1))
for i, t in enumerate(TP_BOT):
    P.polar(t, 31.8, 251.0 + i * 9.5, TOP, face=(0, 1))
LED_ANG = (145, 152, 159)                                    # 8 deg pitch: room for the radial function label
for i, d in enumerate(("D601", "D602", "D603")):
    P.polar(d, 32.2, LED_ANG[i], TOP, face=(0, 1))              # LED at the rim, its resistor straight inward
    P.polar("R60%d" % (i + 1), 29.7, LED_ANG[i], TOP, face=(0, 1))

# ---------------------------------------------------------------- single-sided assembly
# JLC assembles the top only (Economic PCBA). The bottom keeps what Ben fits with a soldering iron: the cable
# connectors, the 1812 PTC fuses, the XT30 and the solder jumpers. Every other part that the bottom layout above
# put next to its connector moves to the top at the same spot (straight above its pads, one via apart).
BOTTOM_KEEP = {r for r in P.pos if P.pos[r][3] == BOT and (r[0] == "J" or r[0] == "F" or r.startswith("JP"))}
for r, (x, y, rot, side) in list(P.pos.items()):
    if side == BOT and r not in BOTTOM_KEEP:
        P.pos[r] = (x, y, rot, TOP)
# SOD-123F TVS diodes whose top spot is taken stay on the bottom (iron-friendly, big pads)
for r in ("D102", "D502", "D503"):
    x, y, rot, side = P.pos[r]
    P.pos[r] = (x, y, rot, BOT)
BOTTOM_KEEP |= {"D102", "D502", "D503", "D101"}


def top_rel(ref, base, lx, ly, rot=0.0):
    """Top-side part in the local frame of a (bottom) connector: same spot as P.rel, but on the top."""
    P.pos.pop(ref, None)
    P.rel(ref, base, lx, ly, rot)
    x, y, r, _ = P.pos[ref]
    P.pos[ref] = (x, y, r, TOP)


# servo series R: radial, just outside pin 1 (between the buck rows and the test-point ring); SIG ESD on the
# group centre line at the same radius
for j in SERVO_ANG:
    # outer channels (1, 4, 5, 8): 0.4 mm further out, clear of the buck frames' corners
    top_rel("R40" + j[-1], j, -1.25, 1.2 if j[-1] in "1458" else 1.6, 90)
for u, a in (("U401", 90), ("U402", 270)):
    P.pos.pop(u)
    P.polar(u, 28.0, a, TOP, face=(1, 0))
# rail TVS at the output side of its buck (A: left of L301, B: right of L302, point-symmetric rows)
for ref, x, y in (("D401", 84.1, 77.5), ("D402", 116.0, 122.5)):
    P.pos.pop(ref)
    P.at(ref, x, y, 90, TOP)
# umbilical UART: ESD array at the pin 5/6 end of J102, series R beside it (clear of the pad eFuse and H3)
for ref, x, y, r in (("U104", 78.6, 114.6, 90), ("R110", 81.6, 114.6, 90), ("R111", 82.9, 114.6, 90)):
    P.pos.pop(ref)
    P.at(ref, x, y, r, TOP)
# ARM: ESD + series R of the arming input inward of J301, between the status LEDs and the battery eFuse
for ref, x, y, r in (("D302", 83.2, 87.4, 90), ("R324", 84.8, 87.4, 90)):
    P.pos.pop(ref)
    P.at(ref, x, y, r, TOP)
# CAN: J501 sits under the stack connectors' end, so its protection and the transceiver move to the free top
# area between the servo A buck and J602: TVS D501 at the connector, CAN ESD U502, split termination R502 / R503 /
# C503 in one column, transceiver U501 beside it (its decoupling follows by `near`)
for ref, x, y, r in (("U502", 116.6, 84.5, 0), ("R502", 113.3, 81.6, 90), ("R503", 113.3, 83.6, 90),
                     ("C503", 113.3, 85.6, 90), ("U501", 108.5, 84.5, 0), ("D501", 121.6, 84.0, 90),
                     ("C501", 103.8, 85.1, 0), ("C502", 110.5, 88.6, 0), ("R501", 110.5, 80.8, 0)):
    P.pos.pop(ref, None)
    P.at(ref, x, y, r, TOP)
# EXP: J502's signal pins sit under J601, so its series R / pull-ups form one row and its ESD parts a second
# row in the free top area below the stack connectors (signals reach them through the inner layers)
EXP_R = ("R512", "R513", "R504", "R505", "R506", "R511", "R507", "R508", "R509", "R510")
for i, ref in enumerate(EXP_R):
    P.pos.pop(ref)
    P.at(ref, 115.4 + 1.0 * i, 113.0, 90, TOP)
for ref, x, r in (("D504", 115.4, 90), ("U503", 118.4, 90), ("U504", 121.9, 90), ("D505", 124.4, 90)):
    P.pos.pop(ref)
    P.at(ref, x, 116.2, r, TOP)
TO_TOP_DONE = True

# ================================================================ FLOORPLAN (Ben, 2026-12-07: "make it look very clean")
# Mirror axis: the 0 / 180 deg line through the XT30 and the stack connectors (y = 100). Servo A (top half) and
# servo B (bottom half) mirror each other; the buck rows are point images (a QFN cannot be mirrored), so their
# frames coincide in the mirror. Blocks sit in four bands with straight corridors between them:
#   rim arcs        servo series R + ESD on the connector radials, test points between them
#   buck rows       SERVO A / SERVO B BUCK, centred on x = 100
#   inner bands     upper: SHUNT | CAN, lower: SERVO EN | EXP; left column: STATUS, BATT eFUSE, ARM | UART, PAD eFUSE
#   axis            LOGIC SUPPLY row, STACK connectors, VBAT SENSE above the stack
def put(ref, x, y, rot=0.0, side=TOP):
    P.pos[ref] = (x, y, rot % 360, side)


def put_rel(ref, base, lx, ly, rot=0.0):
    P.pos.pop(ref, None)
    P.rel(ref, base, lx, ly, rot)


BUCK_X = 0.0                      # IC over the gap between the middle fuses (its thermal vias reach B.Cu)
# Servo A / B buck blocks: top-bottom mirror images about y = 100 (Ben). Both ICs at 0 deg (a QFN cannot be
# mirrored), so SW pins face L30x on the left and VIN pins the input caps on the right in both blocks; the rows
# of L, input and output caps and the rail TVS mirror. Routability wins for the small row (SS cap + FB divider):
# it sits at the IC's FB / SS pins, which are on the IC's lower side in both blocks (A: towards the centre,
# B: towards the rim), so block B's IC row sits BUCK_B_UP higher than the exact mirror of A's.
# Input caps are a plain copy in both blocks (90 deg, 0.4 mm above the IC centre): the VIN pad of C3x3 lines up
# with PVIN pins 10/11 (clear of SS pin 9) and its GND pad faces the PGND pins 15/16 on the top edge, the short
# CIN -> PVIN -> PGND loop of the TPS6213x layout example (SLVSAG7F fig. 11-1). Output caps mirror (B at 270 deg):
# the VOUT pad faces the board centre in both blocks, towards L30x.2, the VOS line and the B.Cu fuse pour,
# and the GND pad faces the rim where the GND pour and its vias reach it.
BUCK_YA, BUCK_SR = 77.0, 3.2
BUCK_B_UP = 1.9
for u, k, y, sg in (("U301", "30", BUCK_YA, 1), ("U302", "31", 200.0 - BUCK_YA - BUCK_B_UP, -1)):
    put(u, 100.0 + BUCK_X, y, 0)
    put_rel("L301" if u == "U301" else "L302", u, -4.8, 0.0, 180)
    for ref, lx, ly, r in ((k + "3", 2.7, -0.4, 90), (k + "1", 4.3, -0.4, 90), (k + "2", 6.4, -0.4, 90),
                           (k + "5", -8.4, -0.4 * sg, 90 if sg > 0 else 270),
                           (k + "6", -10.5, -0.4 * sg, 90 if sg > 0 else 270),
                           (k + "7", -12.6, -0.4 * sg, 90 if sg > 0 else 270)):
        put_rel("C" + ref, u, lx, ly, r)
    sr = BUCK_SR
    put_rel("C" + k + "4", u, 1.6, sr, 90)                # SS / TR cap at pin 9
    put_rel("R" + k + "6", u, -0.6, sr, 270)              # FB divider at pin 5
    put_rel("R" + k + "5", u, -1.8, sr, 90)
    put_rel("D40" + ("1" if u == "U301" else "2"), u, -10.1, 3.65 * sg, 0)   # rail TVS at the output caps

# rim arcs: series R on each connector's radial, the 4-ch ESD on the group axis, test points between them
R_ARC, R_SER, R_TP = 27.6, 30.2, 31.6      # ESD arrays | series R (clear of the buck frames) | test points
for j, a in SERVO_ANG.items():
    P.pos.pop("R40" + j[-1], None)
    P.polar("R40" + j[-1], R_SER, a, TOP, face=(1, 0))
for u, a in (("U401", 90), ("U402", 270)):
    P.pos.pop(u, None)
    P.polar(u, R_ARC, a, TOP, face=(1, 0))
TP_ANG = {"TP604": 125, "TP601": 107.5, "TP606": 90, "TP602": 72.5, "TP603": 55,     # SRV A, VBAT, GND, 5V, 3V3
          "TP605": 235, "TP610": 252.5, "TP607": 270, "TP608": 287.5, "TP609": 305}   # SRV B, VBAT, GND, SDA, SCL
for t, a in TP_ANG.items():
    P.pos.pop(t, None)
    P.polar(t, R_TP, a, TOP, face=(1, 0))

# axis: logic supply row (power flows right, towards J602)
U201_XY = (94.0, 98.47)                    # frame centred on the axis
put("U201", *U201_XY)
for ref, lx, ly, r in (("C202", -2.2, 0.0, 90), ("C201", -3.9, 0.0, 90), ("L201", 4.0, 0.0, 0),
                       ("C203", 7.4, 0.0, 90), ("C204", 9.5, 0.0, 90), ("C205", 11.7, 0.0, 90),
                       ("U202", 15.0, 0.0, 0), ("C206", 18.3, 0.0, 90), ("C207", 20.0, 0.0, 90)):
    put_rel(ref, "U201", lx, ly, r)

# shunt + INA228: the old block as one rigid piece (Kelvin routing relies on it)
SHUNT_D = (1.25, -5.65)
for ref, x, y, r in (("R101", 88.5, 94.6, 0), ("U103", 95.0, 94.6, 0), ("C108", 89.0, 92.25, 180),
                     ("C109", 89.0, 97.0, 180), ("C111", 96.75, 97.0, 180), ("R115", 92.25, 92.25, 180)):
    put(ref, x + SHUNT_D[0], y + SHUNT_D[1], r)

# eFuses: identical blocks (input caps above the IC), placed symmetric about the axis
EFUSE_XY = {"U101": (80.9, 91.1), "U102": (80.9, 110.4)}
for u, k, cin in (("U101", 0, ("C101", "C102")), ("U102", 4, ("C105",))):
    put(u, *EFUSE_XY[u])
    n = lambda i: "%d" % (100 + k + i)
    for ref, y in (("R" + n(2), -1.05), ("R" + n(3), 0.0), ("R" + n(4), 1.05)):
        put_rel(ref, u, -2.55, y, 0)
    tim, ilm, dvdt = ("C103", "R105", "C104") if u == "U101" else ("C106", "R109", "C107")
    for ref, y in ((tim, -1.05), (ilm, 0.0), (dvdt, 1.05)):
        put_rel(ref, u, 3.15, y, 0)
    for i, c in enumerate(cin):
        put_rel(c, u, 0.0 if len(cin) == 1 else (-1.6 + 3.2 * i), -2.35, 180 if c == "C101" else 0)

# ARM (upper field, at J301) and UART (lower field, at J102): parts left, title block right
put("D302", 75.0, 83.85, 90)
put("R324", 76.7, 83.85, 90)
put("U104", 73.95, 114.5, 90)
put("R110", 76.2, 114.5, 90)
put("R111", 77.3, 114.5, 90)

# status LEDs on the axis (between the eFuses): three rows LED | series R | function label, title above
for i, (d, r) in enumerate((("D601", "R601"), ("D602", "R602"), ("D603", "R603"))):
    y = 99.9 + 1.65 * i
    put(d, 77.75, y, 0)
    put(r, 80.5, y, 0)

# CAN: transceiver | ESD | TVS in one row, termination + decoupling under it
put("U501", 104.65, 88.25, 0)
put("U502", 110.45, 87.25, 0)
put("D501", 113.6, 87.75, 90)
for i, ref in enumerate(("C501", "C502", "R501", "R502", "R503", "C503")):
    put(ref, 101.85 + 2.15 * i, 91.85, 0)        # R503 under U502

# EXP: ESD row over the series R row (one R per stack pin)
EXP_R = ("R512", "R513", "R504", "R505", "R506", "R511", "R507", "R508", "R509", "R510")
for i, ref in enumerate(EXP_R):
    put(ref, 107.8 + (i - 4.5) * 1.25, 112.9, 90)
for ref, x, r in (("D504", 102.175, 270), ("U503", 105.925, 90), ("U504", 109.675, 90), ("D505", 113.425, 270)):
    put(ref, x, 109.0, r)

# SERVO EN logic (lower band, mirror of the shunt)
put("U303", 92.6, 111.05, 0)
put("C321", 89.15, 111.05, 90)
for ref, x, y in (("R321", 96.05, 109.8), ("R323", 96.05, 112.3), ("R322", 98.25, 109.8), ("R325", 98.25, 112.3)):
    put(ref, x, y, 0)

# VBAT SENSE divider above the stack (to J601 pin 15)
for i, ref in enumerate(("R112", "R113", "R114", "C110")):
    put(ref, 118.9 + 2.1 * i, 83.25, 0)

# battery TVS: bottom side next to the XT30 (+) pad, hand-soldered like the other SOD-123F
put("D101", 75.6, 98.0, 90, BOT)

# fiducials (JLC PCBA: 3 on the assembled side)
FIDS = {}
# in free corners of the floorplan, spread over the board: upper left (between H2 and the buck A row), lower left
# rim, lower right (under the stack)
for x, y in ((84.2, 80.0), (69.6, 110.5), (130.0, 113.9)):
    ref = "FID%d" % (len(FIDS) + 1)
    FIDS[ref] = ("Fiducial:Fiducial_1mm_Mask2mm", "Fiducial")
    put(ref, x, y, 0)

# ---------------------------------------------------------------- small parts next to their pins
A = []
def near(anchor, *refs, **opt):
    for r in refs:
        A.append((r, anchor, opt) if opt else (r, anchor))

# servo channels: series R and the SIG ESD next to pin 1, rail TVS at the fuses
# power input
# servo buck A / B: input caps on PVIN/PGND first, then output caps, then the small ones
# logic supplies
# CAN transceiver
# LEDs


# ---------------------------------------------------------------- silkscreen
# section frames (Ben's box style): (side, anchor, members, title, description, frame type)
SERVO_A = ["J401", "J402", "J403", "J404", "F401", "F402", "F403", "F404"]
SERVO_B = ["J405", "J406", "J407", "J408", "F405", "F406", "F407", "F408"]
SECTIONS = [
    (TOP, "U301", ["U301", "L301", "C301", "C302", "C303", "C304", "C305", "C306", "C307", "R305", "R306", "D401"],
     "SERVO A BUCK", None, "rect"),
    (TOP, "U302", ["U302", "L302", "C311", "C312", "C313", "C314", "C315", "C316", "C317", "R315", "R316", "D402"],
     "SERVO B BUCK", None, "rect"),
    (TOP, "U201", ["U201", "L201", "C201", "C202", "C203", "C204", "C205", "U202", "C206", "C207"],
     "LOGIC SUPPLY", "5 V buck + 3V3 LDO", "rect"),
    (TOP, "R101", ["R101", "U103", "C108", "C109", "C111", "R115"], "SHUNT", None, "rect"),
    (TOP, "U303", ["U303", "C321", "R321", "R322", "R323", "R325"], "SERVO EN", None, "rect"),
    (TOP, "U501", ["U501", "U502", "D501", "C501", "C502", "R501", "R502", "R503", "C503"],
     "CAN", None, "rect"),
    (TOP, "U503", list(EXP_R) + ["D504", "U503", "U504", "D505"], "EXP", None, "rect"),
    (TOP, "U101", ["U101", "R102", "R103", "R104", "C103", "R105", "C104", "C101", "C102"], "BATT eFUSE", None, "rect"),
    (TOP, "U102", ["U102", "R106", "R107", "R108", "C106", "R109", "C107", "C105"], "PAD eFUSE", None, "rect"),
    (TOP, "D302", ["D302", "R324"], "ARM", "ESD + 1k", "rect"),
    (TOP, "U104", ["U104", "R110", "R111"], "UART", "ESD + R", "rect"),
    (TOP, "D601", ["D601", "D602", "D603", "R601", "R602", "R603"], "STATUS", "rail LEDs", "rect"),
    (TOP, "R112", ["R112", "R113", "R114", "C110"], "VBAT SENSE", None, "rect"),
    (TOP, "J601", ["J601", "J602"], "", None, "rect"),      # title: vertical label between the rows (extras)
    (BOT, "J402", SERVO_A, "SERVO 1-4", "F401-F404 1.1 A PTC", "sector"),
    (BOT, "J406", SERVO_B, "SERVO 5-8", "F405-F408 1.1 A PTC", "sector"),
    # bottom: only what Ben solders by hand (connectors, PTC fuses, SOD-123F TVS, solder jumpers)
    (BOT, "J502", ["J502", "D502", "D503", "F502", "F503", "F504"], "EXP", "expansion port", "bsector"),
    (BOT, "J501", ["J501", "F501", "JP501", "JP502"], "CAN", None, "bsector"),
    (BOT, "J102", ["J102", "D102"], "UMBILICAL", "pad power + UART", "bsector"),
    (BOT, "J301", ["J301"], "ARM", "arming switch", "bsector"),
    (BOT, "J101", ["J101", "D101"], "BATT", "XT30 + TVS", "bsector"),
]
# planned frame options per (side, title): title band side, frame grown to the column lines of the floorplan
COL_L, COL_M, COL_R = (75.8, 86.45), (87.05, 99.85), (100.45, 115.2)
BAND_U, BAND_L = (85.1, 92.8), (107.2, 114.9)     # inner bands (parts box, title band added outside)
BUCK_BOX_A = (85.95, 74.12, 114.05, 84.18)                # one box size, centred on x = 100, mirrored
BUCK_BOX_B = (85.95, 200.0 - 84.18, 114.05, 200.0 - 74.12)
PLAN = {
    (TOP, "SERVO A BUCK"): dict(band="scan", grow=BUCK_BOX_A, pref=(100.0, 83.2)),
    (TOP, "SERVO B BUCK"): dict(band="scan", grow=BUCK_BOX_B, pref=(100.0, 116.8)),
    (TOP, "LOGIC SUPPLY"): dict(band="bottom"),
    (TOP, "SHUNT"): dict(band="bottom", grow=(COL_M[0], BAND_U[0], COL_M[1], BAND_U[1])),
    (TOP, "SERVO EN"): dict(band="top", grow=(COL_M[0], BAND_L[0], COL_M[1], BAND_L[1])),
    (TOP, "CAN"): dict(band="bottom", grow=(COL_R[0], BAND_U[0], COL_R[1], BAND_U[1])),
    (TOP, "EXP"): dict(band="top", grow=(COL_R[0], BAND_L[0], COL_R[1], BAND_L[1])),
    (TOP, "BATT eFUSE"): dict(band="bottom", grow=(COL_L[0], None, COL_L[1], None)),
    (TOP, "PAD eFUSE"): dict(band="top", grow=(COL_L[0], None, COL_L[1], None)),
    (TOP, "ARM"): dict(band="right"), (TOP, "UART"): dict(band="right"),
    (TOP, "STATUS"): dict(band="top", grow=(COL_L[0], None, COL_L[1], None)),
    (TOP, "VBAT SENSE"): dict(band="bottom"),
    (TOP, ""): dict(band="bottom"),
    (BOT, "CAN"): dict(pref=(116.5, 84.5)),       # title in the free corner, the jumpers keep their TERM label
}
# parts that stand alone on purpose (labelled, no frame): rim test points, servo series R / ESD arcs, fiducials
R_RING = 14.6                    # bottom: all rim frames are ring sectors from this radius to the edge
UNFRAMED = ("TP", "FID", "H", "R40", "U40")
FRAMES = []
# mirror pairs for the symmetry report: (a, b, kind) - mirror: b = a mirrored about y = 100; point: b = a turned
# 180 deg about the board centre (the buck rows: a QFN cannot be mirrored)
SYM_PAIRS = ([("J40%d" % i, "J40%d" % (i + 4), "mirror") for i in (1, 2, 3, 4)]
             + [("R40%d" % i, "R40%d" % (i + 4), "mirror") for i in (1, 2, 3, 4)]
             + [("U401", "U402", "mirror"), ("U301", "U302", "mirror"), ("L301", "L302", "mirror"),
                ("D401", "D402", "mirror")]
             + [("C30%d" % i, "C31%d" % i, "mirror") for i in range(1, 8)]
             + [("R305", "R315", "mirror"), ("R306", "R316", "mirror"),
                ("TP604", "TP605", "mirror"), ("TP606", "TP607", "mirror"), ("TP602", "TP608", "mirror"),
                ("TP603", "TP609", "mirror"), ("TP601", "TP610", "mirror")]
             + [("U101", "U102", "mirror-block")])
# function labels for test points, LEDs, solder jumpers, servo outputs
FUNC = {"TP606": "GND", "TP604": "SRV A", "TP601": "VBAT", "TP602": "5V", "TP603": "3V3",
        "TP607": "GND", "TP605": "SRV B", "TP610": "VBAT", "TP608": "SDA", "TP609": "SCL",
        "D601": "VBAT", "D602": "SRV A", "D603": "SRV B",
        }
FUNC.update({j: "S" + j[-1] for j in SERVO_A + SERVO_B if j.startswith("J")})

# bottom, for hand assembly: every part Ben solders gets its refdes on silk, the ones that differ also their
# value (the servo fuses are all 1.1 A: said once in their sector's description)
HINT = {"F501": "F501 / 0.5A".replace(" / ", "\n"),"F503": "F503 0.5A", "F504": "F504 0.5A", "F502": "F502 0.5A",
        "D102": "D102 / SMF15CA".replace(" / ", "\n"), "D502": "D502 / SMF15A".replace(" / ", "\n"),
        "D503": "D503 / SMF5.0A".replace(" / ", "\n"), "D101": "D101 / SMF15CA".replace(" / ", "\n")}
HINT_AT = {"F501": ("J501", (0.9, 13.7))}      # inward of F501, in the sector tip
SERVO_F = ["F40" + n for n in "12345678"]       # named in their sector's description (no room per fuse)
# placed after these labels (frames go around them), so the late group: rim labels that must avoid the frames
LATE = ("TP", "R40", "U40")


def around(S, ref, s, size=0.8, step=0.25):
    """Upright (horizontal) label spots around a part: left / right / above / below its courtyard as seen on
    the board, sliding along each side; the spots nearest the board centre (inside of rim parts) first."""
    import math
    x, y, rot, side = P.pos[ref]
    poly = pcbgen._box(pcbgen.LAST_GEOMS[ref][0], x, y, rot, side)
    X0, X1 = min(p[0] for p in poly), max(p[0] for p in poly)
    Y0, Y1 = min(p[1] for p in poly), max(p[1] for p in poly)
    w = S.width(s, size, True)
    h = size + 0.3
    g = 0.3
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    # first: just outside each side of the part's own (turned) courtyard, text upright
    bb = pcbgen.LAST_GEOMS[ref][0]
    first = []
    for (lx, ly), (nx, ny) in ((((bb[0] + bb[2]) / 2, bb[3]), (0, 1)), (((bb[0] + bb[2]) / 2, bb[1]), (0, -1)),
                               ((bb[2], (bb[1] + bb[3]) / 2), (1, 0)), ((bb[0], (bb[1] + bb[3]) / 2), (-1, 0))):
        px, py = pcbgen._xform((lx, ly), x, y, rot, side)
        qx, qy = pcbgen._xform((lx + nx, ly + ny), x, y, rot, side)
        ux, uy = qx - px, qy - py
        ext = abs(ux) * w / 2 + abs(uy) * h / 2 + g
        first.append((px + ux * ext, py + uy * ext, 0))
    first.sort(key=lambda p: math.hypot(p[0] - M.CX, p[1] - M.CY))
    out = []
    for k in range(-4, 5):
        out += [(cx + k * step, Y1 + g + h / 2, 0), (cx + k * step, Y0 - g - h / 2, 0),
                (X1 + g + w / 2, cy + k * step, 0), (X0 - g - w / 2, cy + k * step, 0)]
    out.sort(key=lambda p: (round(math.hypot(p[0] - M.CX, p[1] - M.CY), 1), abs(p[0] - cx) + abs(p[1] - cy)))
    # fallback: any free spot within 6 mm of the part, nearest first
    grid = [(x + i * step, y + j * step, 0) for i in range(-24, 25) for j in range(-24, 25)
            if 1.0 < math.hypot(i * step, j * step) <= 6.0]
    grid.sort(key=lambda p: math.hypot(p[0] - x, p[1] - y))
    return first + out + grid


def local_spots(ref, spots):
    """Label candidates given in a placed part's local frame: (lx, ly, extra rotation)."""
    x, y, rot, side = P.pos[ref]
    return [pcbgen._xform((lx, ly), x, y, rot, side) + (rot + dr,) for lx, ly, dr in spots]


# parts whose pad positions the hand routes in pio_route.py rely on, and the radial servo channels (designed
# with the fuse rail pad inward): never flipped
NO_FLIP = {"L201", "L301", "L302", "R101", "C101", "C102", "C105", "C301", "C302", "C303", "C305", "C306", "C307",
           "C311", "C312", "C313", "C315", "C316", "C317", "R306", "R316", "R305", "R315",
           "C201", "C202", "C203", "C204", "C205", "C206", "C207"}     # logic supply row: GND pads on one side
PLANE_NETS = ("GND", "VBAT_PROT")      # pads of these nets only need a via into their plane
FLIPPED = []


def flip_passives(b, gain=0.3):
    """Ben: "a lot of routing could have been done easier by simply turning the part". Every 2-pin part is
    turned 180 deg (same footprint outline, so groups, frames and alignment stay) when that brings its pads
    closer to the other pads of their nets: cost = for each pad, distance to the nearest same-net pad of
    another part (plane nets count 0)."""
    pads = {}
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetname():
                pads.setdefault(pd.GetNetname(), []).append((fp.GetReference(), pd.GetPosition()))

    def cost(ref, assign):
        c = 0.0
        for net, pos in assign:
            if not net or net in PLANE_NETS or net.startswith("unconnected"):
                continue
            ds = [(pos - q).EuclideanNorm() / 1e6 for r, q in pads.get(net, []) if r != ref]
            c += min(ds) if ds else 0.0
        return c
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        ps = [pd for pd in fp.Pads() if pd.GetNumber()]
        if ref in NO_FLIP or ref[0] not in "RCDF" or len({pd.GetNumber() for pd in ps}) != 2 or len(ps) != 2                 or ref.startswith(("F40", "R40", "D40", "R60", "D60", "FID")):
            continue
        a, c = ps
        now = cost(ref, [(a.GetNetname(), a.GetPosition()), (c.GetNetname(), c.GetPosition())])
        flip = cost(ref, [(a.GetNetname(), c.GetPosition()), (c.GetNetname(), a.GetPosition())])
        if flip < now - gain:
            fp.SetOrientationDegrees((fp.GetOrientationDegrees() + 180) % 360)
            x, y, rot, side = P.pos[ref]
            P.pos[ref] = (x, y, (rot + 180) % 360, side)
            FLIPPED.append("%s (%.1f -> %.1f mm)" % (ref, now, flip))


def extras(b):
    import silk
    import math
    flip_passives(b)
    S = silk.Silk(b, P, pcbgen.LAST_GEOMS)
    # 1. planned frames (floorplan rectangles / ring sectors), so every label afterwards keeps clear of them
    for side, anchor, members, title, desc, frame in SECTIONS:
        if frame == "sector":
            S.plan_sector(side, members, title, desc, mode="band", r_in=R_RING)
        elif frame == "bsector":         # bottom rim groups: ring sectors, disjoint in angle
            S.plan_sector(side, members, title, desc, mode="scan", r_in=R_RING,
                          pref=PLAN.get((side, title), {}).get("pref"))
        elif frame == "orect":
            o = PLAN.get((side, title), {})
            S.plan_orect(side, anchor, members, title, desc, grow=o.get("grow", (0, 0, 0, 0)))
        else:
            o = PLAN.get((side, title), {})
            S.plan_rect(side, members, title or None, desc, band=o.get("band", "bottom"), grow=o.get("grow"),
                        pref=o.get("pref"))
    # 2. function labels
    def tp_cands(ref):
        """Rim test point: label beside it on the side towards the group axis (90 / 270 deg), else outside."""
        x, y = P.pos[ref][:2]
        a = math.degrees(math.atan2(M.CY - y, x - M.CX)) % 360
        low = a > 180                                # servo B row: the exact mirror of the A row's spots
        if low:
            a = 360 - a
        sgn = 1 if a < 90 else -1                    # step towards the axis
        out = []
        for da in (sgn * 7.5, -sgn * 7.5, sgn * 6.5, -sgn * 6.5, sgn * 8.5, -sgn * 8.5):
            for rr in (31.6, 31.0, 32.2):
                px, py = M.polar(rr, a + da)
                out.append((px, 200.0 - py if low else py, 0))
        return out
    for ref, s in FUNC.items():
        side = P.pos[ref][3]
        if ref.startswith("TP"):
            cands = tp_cands(ref)
        elif ref.startswith("D60"):              # status LEDs: label right of the series resistor
            rx, ry = P.pos["R60" + ref[-1]][:2]
            w = S.width(s, 0.8, True)
            cands = [(rx + 1.4 + w / 2 + 0.1 * k, ry, 0) for k in range(6)]
        else:
            cands = around(S, ref, s)
        S.label(side, s, cands, 0.8, True, "label", own=(ref,), avoid_court=True)
    def framed(side, ref, near, extra=()):
        """Label spots inside the frame that holds `ref`: the part's own `around` spots first, then a 0.25 mm
        grid over the frame, nearest `near` first (a label never leaves its group's frame)."""
        f = next(f for f in S.frames if f["side"] == side and ref in f["members"])
        xs, ys = [q[0] for q in f["poly"]], [q[1] for q in f["poly"]]
        grid = [(min(xs) + 0.25 * i, min(ys) + 0.25 * j, 0) for i in range(int((max(xs) - min(xs)) / 0.25) + 1)
                for j in range(int((max(ys) - min(ys)) / 0.25) + 1)]
        grid.sort(key=lambda q: math.hypot(q[0] - near[0], q[1] - near[1]))
        return [q for q in list(extra) + grid if _inside(f["poly"], q[0], q[1])]
    for ref, s in HINT.items():            # bottom hand-assembly labels (refdes + value), inside their frame
        side = P.pos[ref][3]
        if ref in HINT_AT:                 # fixed spot in the anchor's frame (tight CAN sector)
            cands = framed(side, ref, pcbgen._xform(HINT_AT[ref][1], *P.pos[HINT_AT[ref][0]]))
        else:
            cands = framed(side, ref, P.pos[ref][:2], around(S, ref, s, size=0.8))
        S.label(side, s, cands, 0.8, False, "label",
                own=(ref,), avoid_court=True)
    S.label(TOP, "STACK", [(124.2, 100.0 + 0.5 * k, 90) for k in (0, 1, -1, 2, -2)], 1.0, True, "label",
            own=("J601", "J602"))
    jx = (P.pos["JP501"][0] + P.pos["JP502"][0]) / 2
    jy = (P.pos["JP501"][1] + P.pos["JP502"][1]) / 2
    tn = pcbgen._xform((-3.7, 6.3), *P.pos["J501"])     # beside JP501, towards the frame edge (J501 frame)
    S.label(BOT, "TERM", framed(BOT, "JP501", tn), 0.8, True, "label", avoid_court=True)
    # 3. board names: top in the free field under the stack, bottom in the middle
    S.label(TOP, "RocketX PWR/IO\nrev A", [(122.5 + 0.25 * i, 115.6 + 0.25 * j, 0) for j in (0, 1, -1, 2, -2, 3, -3)
                                          for i in (0, 1, -1, 2, -2, 3, -3, 4, -4)], 1.0, True, "label")
    S.label(BOT, "RocketX Power/IO rev A\n2026-12-07", S.free_spots((100, 100), 24), 1.0, True, "label")
    # 4. refdes: bottom side only (hand soldering); the top is JLC-assembled (refdes on the fab layer)
    placed, fab_only = S.refdes(lambda r: P.pos[r][3] == BOT and r not in FUNC and r not in HINT
                                and r not in SERVO_F)
    probs = S.check()
    global SILK_REPORT, FRAMES
    SILK_REPORT = (S.report, probs, placed, fab_only)
    FRAMES = S.frames


RADIAL_GROUPS = ("SERVO 1-4", "SERVO 5-8")    # fans: rows run along the rim, not in one frame


def _seg_dist(p, q, a, b):
    """Shortest distance between segments pq and ab."""
    import math

    def pt(x, y, u, v):
        dx, dy = v[0] - u[0], v[1] - u[1]
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((x - u[0]) * dx + (y - u[1]) * dy) / L))
        return math.hypot(x - u[0] - t * dx, y - u[1] - t * dy)

    def cross(o, a_, b_):
        return (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])
    d1, d2, d3, d4 = cross(a, b, p), cross(a, b, q), cross(p, q, a), cross(p, q, b)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(pt(p[0], p[1], a, b), pt(q[0], q[1], a, b), pt(a[0], a[1], p, q), pt(b[0], b[1], p, q))


def _inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _clip_edge(x, y, lim=34.2):
    """Point pulled onto the frame limit circle (parts that overhang the board edge, e.g. the stack connector)."""
    import math
    r = math.hypot(x - M.CX, y - M.CY)
    if r <= lim:
        return x, y
    return M.CX + (x - M.CX) * lim / r, M.CY + (y - M.CY) * lim / r


def frame_checks(gap=0.5):
    """Floorplan checks: (1) frames on one side never cross or come closer than `gap` (and none lies inside
    another); (2) every part sits inside exactly one frame of its side (courtyard corners inside), except the
    UNFRAMED rim parts; (3) symmetry report: position error of each mirror / point pair."""
    import math
    out = []
    for i, f in enumerate(FRAMES):
        for g in FRAMES[i + 1:]:
            if f["side"] != g["side"]:
                continue
            a, b = f["poly"], g["poly"]
            d = min(_seg_dist(a[k], a[k - 1], b[m], b[m - 1]) for k in range(len(a)) for m in range(len(b)))
            inside = _inside(a, *b[0]) or _inside(b, *a[0])
            if d < gap - 1e-6 or inside:
                out.append("frames %s / %s (%s): gap %.2f mm%s" % (f["title"] or "STACK", g["title"] or "STACK",
                                                                    f["side"], d, ", nested" if inside else ""))
    unframed = []
    for ref, (x, y, rot, side) in sorted(P.pos.items()):
        if ref.startswith(UNFRAMED) or ref not in pcbgen.LAST_GEOMS:
            continue
        box = [_clip_edge(px, py) for px, py in _box(pcbgen.LAST_GEOMS[ref][0], x, y, rot, side)]
        n = sum(1 for f in FRAMES if f["side"] == side and all(_inside(f["poly"], px, py) for px, py in box))
        if n != 1:
            unframed.append("%s in %d frames" % (ref, n))
    for ref, (x, y, rot, side) in sorted(P.pos.items()):        # rim parts stand alone: in no frame at all
        if not ref.startswith(UNFRAMED) or ref not in pcbgen.LAST_GEOMS:
            continue
        box = _box(pcbgen.LAST_GEOMS[ref][0], x, y, rot, side)
        hit = [f["title"] for f in FRAMES if f["side"] == side and any(_inside(f["poly"], px, py) for px, py in box)]
        if hit:
            unframed.append("%s (unframed) inside frame %s" % (ref, ", ".join(hit)))
    out += unframed
    sym = []
    for a, b, kind in SYM_PAIRS:
        ax, ay = P.pos[a][:2]
        bx, by = P.pos[b][:2]
        if kind.startswith("mirror"):
            e = math.hypot(bx - ax, by - (200.0 - ay))
        elif kind == "point":
            e = math.hypot(bx - (200.0 - ax), by - (200.0 - ay))
        else:                      # row: same y (side by side on the axis)
            e = abs(ay - by)
        sym.append((a, b, kind, e))
    return out, sym


def alignment_check(tol=0.01, near=0.35):
    """Group rule: every part's rotation equals its group angle mod 90 (rect/hull groups: the anchor's
    rotation; sector groups: the radial direction at the part), and parts that sit in one row or column
    of the group's local frame are exactly collinear (|d| <= tol, flagged when tol < |d| < near)."""
    import math
    out = []
    for side, anchor, members, title, desc, frame in SECTIONS:
        ax, ay, arot, aside = P.pos[anchor]
        loc = {}
        for m in members:
            x, y, rot, sd = P.pos[m]
            if title in RADIAL_GROUPS:    # radial zone: a part follows its channel connector, else its radial
                twin = "J" + m.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
                if m[0] in "FR" and twin in members:
                    ref_rot = P.pos[twin][2]
                elif m.startswith("R60"):
                    ref_rot = P.pos["D60" + m[-1]][2]
                else:
                    ref_rot = math.degrees(math.atan2(M.CY - y, x - M.CX))
                lim = 0.51                # zone angles are rounded to whole degrees, the same for the whole zone
            else:
                ref_rot, lim = arot, 0.05
            d = (rot - ref_rot) % 90
            if min(d, 90 - d) > lim:
                out.append("%s: %s rot %.2f vs group %.2f (mod 90)" % (title, m, rot, ref_rot % 360))
            if title not in RADIAL_GROUPS:
                u = Placement.screen_dir((1, 0), arot, aside)
                v = (-u[1], u[0])
                loc[m] = ((x - ax) * u[0] + (y - ay) * u[1], (x - ax) * v[0] + (y - ay) * v[1])
        ms = list(loc)
        for i in range(len(ms)):
            for j in range(i + 1, len(ms)):
                a, b = loc[ms[i]], loc[ms[j]]
                for k, axis in ((1, "row"), (0, "column")):
                    dd = abs(a[k] - b[k])
                    if tol < dd < near:
                        out.append("%s: %s / %s almost in one %s (off by %.2f mm)" % (title, ms[i], ms[j], axis, dd))
    return out


# XT30 (THT): hand-soldered by Ben, not JLC-assembled (excluded from the CPL / JLC BOM)
HAND_SOLDERED = tuple(sorted(BOTTOM_KEEP))     # bottom side: fitted by Ben with an iron, not in JLC's CPL

# ---------------------------------------------------------------- net classes (track, clearance, via, drill)
NETCLASSES = {
    "Default": (0.2, 0.15, 0.6, 0.3),        # signals (0.15 allowed where needed)
    "PWR_HI": (2.5, 0.2, 0.8, 0.4),          # battery / servo rails: 2.5 mm or pours on F.Cu/In2/B.Cu
    "SERVO_CH": (1.2, 0.2, 0.8, 0.4),        # per-servo branch after the PTC fuse
    "PWR_LOGIC": (0.8, 0.15, 0.6, 0.3),      # 5 V / 3V3 rails and the fused EXP / CAN supplies
}
NETCLASS_PATTERNS = (
    [(p, "PWR_HI") for p in ("*VBAT_IN", "*VBAT_EFUSE", "VBAT_PROT", "*PAD_V_IN", "SERVO_A", "SERVO_B",
                             "Net-(L301-Pad1)", "Net-(L302-Pad1)")]
    + [("Net-(J40?-Pin_2)", "SERVO_CH")]
    + [(p, "PWR_LOGIC") for p in ("+5V_LOGIC", "+3V3_EXP", "Net-(U201-SW)", "Net-(D501-K)", "Net-(D502-K)",
                                  "Net-(D503-K)", "Net-(D504-IO)")])


def main():
    comps, missing, log = pcbgen.build(NET, PCB, P, extras=extras, auto=A, extra_fps=FIDS,
                                       silk_ref=lambda r: False,   # silk = functional labels only
                                       no_pos=HAND_SOLDERED)
    for line in log:
        print(line)
    rep, probs, placed, fab_only = SILK_REPORT
    for line in rep:
        print("silk:", line)
    print("silk refdes on silk: %d, fab only: %d" % (len(placed), len(fab_only)))
    print("OVERLAP CHECK: %d problem(s)" % len(probs))
    for line in probs:
        print("  ", line)
    fc, sym = frame_checks()
    print("FRAME CHECK (gap >= 0.5 mm, one frame per part): %d problem(s)" % len(fc))
    for line in fc:
        print("  ", line)
    for f in FRAMES:
        xs = [q[0] for q in f["poly"]]; ys = [q[1] for q in f["poly"]]
        sec = ("  sector r %.1f..%.1f  a %.1f..%.1f deg" % f["sector"]) if f.get("sector") else ""
        print("   frame %-6s %-14s x %.2f..%.2f  y %.2f..%.2f%s" % (f["side"], f["title"] or "STACK", min(xs), max(xs),
                                                               min(ys), max(ys), sec))
    print("SYMMETRY REPORT (position error of mirrored pairs, mm):")
    for a, b, kind, e in sym:
        print("   %-6s / %-6s %-12s %.2f" % (a, b, kind, e))
    al = alignment_check()
    print("ALIGNMENT CHECK: %d problem(s)" % len(al))
    for line in al:
        print("  ", line)
    probs = []
    for line in probs:
        print("  ", line)
    pcbgen.netclasses(PCB.replace(".kicad_pcb", ".kicad_pro"), NETCLASSES, NETCLASS_PATTERNS,
                      track_widths=(0.15, 0.2, 0.3, 0.5, 0.8, 1.2, 2.5), vias=((0.6, 0.3), (0.8, 0.4)))
    print("turned 180 deg towards their nets: %d  %s" % (len(FLIPPED), ", ".join(FLIPPED)))
    print("placed %d / %d, off-board: %s" % (len(comps) - len(missing), len(comps), " ".join(missing) or "-"))


if __name__ == "__main__":
    main()
