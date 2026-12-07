"""Power/IO board placement (KiCad 9 python):  python pio_place.py

Zones follow the schematic blocks. Angles: CCW seen from the top, 0 deg = +X = harness side (stack_mech.py).

BOTTOM (aft, faces the mission board; every external cable leaves here, axially):
    90 deg   SERVO1-4 (J401-J404) on the rim, PTC fuses + series R + ESD radially inward
    270 deg  SERVO5-8 (J405-J408), same pattern
    180 deg  XT30 battery (J101), PAD umbilical (J102, 205 deg), ARM switch (J301, 159 deg)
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
from pcbgen import M, Placement, text  # noqa: E402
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
P.at("J101", x, y + 1.9, 90, BOT)                          # XT30 body centre 1.9 below the 180 deg axis (clears J102)
P.polar("J102", 30.0, 205, BOT, face=(0, 1))
P.rel("D102", "J102", -0.9, 5.0, 0)                        # TVS on PAD_V_IN (pins 1/2)
P.rel("U104", "J102", 3.2, 5.0, 90)                        # UART ESD (pins 5/6)
P.rel("R110", "J102", 2.6, 7.6, 90)
P.rel("R111", "J102", 3.8, 7.6, 90)
P.polar("J301", 30.5, 154, BOT, face=(0, 1))
P.rel("D302", "J301", 0.6, 4.6, 0)
P.rel("R324", "J301", 0.6, 6.6, 90)

# ---------------------------------------------------------------- bottom: expansion (J502, -13 deg)
# local frame of J502: x along the pin row (pin n at -8.125 + 1.25 (n-1)), +y towards the centre.
# row y=5: TVS/ESD per pin group, row y=7.8: series R / I2C pull-ups under their pins, y=12: rail PTC fuses
P.polar("J502", 29.3, -13, BOT, face=(0, 1))
J5 = lambda n: -8.125 + 1.25 * (n - 1)
for ref, lx, ly, r in (("D502", -9.4, 6.0, 90), ("D503", -6.9, 6.0, 90), ("D504", -4.7, 5.0, 0),
                       ("U503", -1.25, 5.0, 90), ("U504", J5(11), 5.0, 90), ("D505", J5(14), 5.0, 0),
                       ("F502", -10.2, 12.0, 90), ("F503", -6.0, 12.0, 90), ("F504", J5(6), 12.0, 90),
                       ("R511", J5(9), 10.0, 90)):
    P.rel(ref, "J502", lx, ly, r)
for ref, pin in (("R512", 5), ("R513", 6), ("R504", 7), ("R505", 8), ("R506", 9),
                 ("R507", 11), ("R508", 12), ("R509", 13), ("R510", 14)):
    P.rel(ref, "J502", J5(pin), 7.8, 90)

# ---------------------------------------------------------------- bottom: CAN (J501, 23 deg)
P.polar("J501", 30.5, 25, BOT, face=(0, 1))
for ref, lx, ly, r in (("U502", -1.45, 5.3, 90), ("D501", 4.5, 4.6, 0), ("F501", 4.5, 9.0, 90),
                       ("JP501", -2.9, 9.0, 90), ("JP502", 0.0, 9.0, 90),
                       ("R502", -2.9, 12.0, 90), ("R503", 0.0, 12.0, 90), ("C503", -1.45, 13.8, 0),
                       ("U501", -2.8, 26.8, 270)):
    P.rel(ref, "J501", lx, ly, r)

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
BOTTOM_KEEP |= {"D102", "D502", "D503"}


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

# fiducials (JLC PCBA: 3 on the assembled side)
FIDS = {}
for side, angs in ((TOP, (60, 200, 300)),):
    for a in angs:
        ref = "FID%d" % (len(FIDS) + 1)
        FIDS[ref] = ("Fiducial:Fiducial_1mm_Mask2mm", "Fiducial")
        P.polar(ref, 33.2, a, side, face=(0, 1))

# ---------------------------------------------------------------- small parts next to their pins
A = []
def near(anchor, *refs, **opt):
    for r in refs:
        A.append((r, anchor, opt) if opt else (r, anchor))

# servo channels: series R and the SIG ESD next to pin 1, rail TVS at the fuses
# power input
near("J101", "D101", side=TOP, at=(70.0, 109.2))         # battery TVS under the (-) pad, clear of the LEDs
near("J101", "C101", "C102", side=TOP)
near("U103", "C111", "R115", rots=(0, 180))
near("R101", "C108", "C109", rots=(0, 180))
# servo buck A / B: input caps on PVIN/PGND first, then output caps, then the small ones
# logic supplies
near("U303", "C321", "R321", "R322", "R323", "R325", rots=(90, 270))
# CAN transceiver
# LEDs


# ---------------------------------------------------------------- silkscreen
# section frames (Ben's box style): (side, anchor, members, title, description, frame type)
SERVO_A = ["J401", "J402", "J403", "J404", "F401", "F402", "F403", "F404"]
SERVO_B = ["J405", "J406", "J407", "J408", "F405", "F406", "F407", "F408"]
SECTIONS = [
    (TOP, "U201", ["U201", "L201", "C201", "C202", "C203", "C204", "C205", "U202", "C206", "C207"],
     "LOGIC SUPPLY", "5 V buck + 3V3 LDO", "rect"),
    (TOP, "D601", ["D601", "D602", "D603", "R601", "R602", "R603"], "STATUS", "rail LEDs", "hull"),
    (TOP, "U101", ["U101", "R102", "R103", "R104", "C103", "R105", "C104", "C101", "C102"],
     "BATT eFUSE", "OV / UV / OC", "rect"),
    (TOP, "U102", ["U102", "R106", "R107", "R108", "C106", "R109", "C107", "C105"],
     "PAD eFUSE", "umbilical in", "rect"),
    (TOP, "R101", ["R101", "U103", "C111", "R115", "C108", "C109"], "SHUNT", "INA228 I / V monitor", "rect"),
    (TOP, "U301", ["U301", "L301", "C301", "C302", "C303", "C304", "C305", "C306", "C307", "R305", "R306", "D401"],
     "SERVO A BUCK", "VBAT -> servo rail A", "rect"),
    (TOP, "U303", ["U303", "C321", "R321", "R322", "R323", "R325"], "SERVO EN", "ARM AND EN", "rect"),
    (TOP, "U302", ["U302", "L302", "C311", "C312", "C313", "C314", "C315", "C316", "C317", "R315", "R316", "D402"],
     "SERVO B BUCK", "VBAT -> servo rail B", "rect"),
    (TOP, "J601", ["J601", "J602"], "", None, "rect"),      # title: vertical label between the rows (extras)
    (TOP, "R112", ["R112", "R113", "R114", "C110"], "VBAT SENSE", "divider -> core ADC", "rect"),
    (BOT, "J402", SERVO_A, "SERVO 1-4", "F401-F404 1.1 A PTC", "sector"),
    (BOT, "J406", SERVO_B, "SERVO 5-8", "F405-F408 1.1 A PTC", "sector"),
    # bottom: only what Ben solders by hand (connectors, PTC fuses, big TVS, solder jumpers)
    (BOT, "J502", ["J502", "D502", "D503", "F502", "F503", "F504"], "EXP", "expansion port", "hull"),
    (BOT, "J501", ["J501", "F501", "JP501", "JP502"], "CAN", "fused 5 V", "rect"),
    (BOT, "J102", ["J102", "D102"], "UMBILICAL", "pad power + UART", "hull"),
    (BOT, "J301", ["J301"], "ARM", "arming switch", "rect"),
    # top: the protection / interface parts of the bottom connectors (JLC-assembled)
    (TOP, "U501", ["U501", "C501", "C502", "R501", "U502", "R502", "R503", "C503", "D501"],
     "CAN", "XCVR + ESD + term", "rect"),
    (TOP, "U503", list(EXP_R) + ["D504", "U503", "U504", "D505"], "EXP", "series R + ESD", "rect"),
    (TOP, "U104", ["U104", "R110", "R111"], "UART", "ESD + series R", "rect"),
    (TOP, "D302", ["D302", "R324"], "ARM", "ESD + 1k", "rect"),
]
# function labels for test points, LEDs, solder jumpers, servo outputs
FUNC = {"TP606": "GND", "TP604": "SRV A", "TP601": "VBAT", "TP602": "5V", "TP603": "3V3",
        "TP607": "GND", "TP605": "SRV B", "TP608": "SDA", "TP609": "SCL",
        "D601": "VBAT", "D602": "SRV A", "D603": "SRV B",
        "J101": "BATT XT30"}                     # single connector: a label instead of a frame
FUNC.update({j: "S" + j[-1] for j in SERVO_A + SERVO_B if j.startswith("J")})
# top: each servo series R carries its channel, the SIG ESD arrays their group (no room for frames at the rim)
FUNC.update({"R40" + n: "S" + n for n in "12345678"})
FUNC.update({"U401": "ESD 1-4", "U402": "ESD 5-8"})
# bottom, for hand assembly: every part Ben solders gets its refdes on silk, the ones that differ also their
# value (the servo fuses are all 1.1 A: said once in their sector's description)
HINT = {"F501": "F501 0.5A", "F503": "F503 0.5A", "F504": "F504 0.5A", "F502": "F502 1.1A",
        "D102": "D102 / SMF15CA".replace(" / ", "\n"), "D502": "D502 / SMF15A".replace(" / ", "\n"),
        "D503": "D503 / SMF5.0A".replace(" / ", "\n")}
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
    flip_passives(b)
    S = silk.Silk(b, P, pcbgen.LAST_GEOMS)
    # the radial servo sectors first (fixed by the fans), then the function labels (they belong to one part),
    # then the other section frames, then the board names
    import math
    for side, anchor, members, title, desc, frame in SECTIONS:
        if frame == "sector":
            S.box(side, anchor, members, title, desc, frame=frame)
    def func_label(ref, s):
        side = P.pos[ref][3]
        cands = around(S, ref, s)
        if ref.startswith("D60"):            # status LEDs: label inward of the series resistor
            cands = around(S, "R60" + ref[-1], s) + cands
        if ref.startswith("TP"):             # rim test points: label outward, at the board edge (the band
            import math                      # inside the ring holds the servo series R / ESD)
            x, y = P.pos[ref][:2]
            a = math.atan2(y - M.CY, x - M.CX)
            t = (-math.sin(a), math.cos(a))
            out = []
            for rr in (33.7, 33.9, 33.5):
                for k in (0, 1, -1, 2, -2, 3, -3):
                    out.append((M.CX + rr * math.cos(a) + t[0] * 0.4 * k, M.CY + rr * math.sin(a) + t[1] * 0.4 * k, 0))
            cands = out + cands
        S.label(side, s, cands, 0.8, True, "label", own=(ref,), avoid_court=True)
    for ref, s in FUNC.items():
        if not ref.startswith(LATE):
            func_label(ref, s)
    for ref, s in HINT.items():            # bottom hand-assembly labels (refdes + value)
        S.label(P.pos[ref][3], s, around(S, ref, s, size=0.7), 0.7, False, "label", own=(ref,), avoid_court=True)
    # STACK: the CAN block sits above the connectors and EXP below them, so the title runs up the gap between
    # J602 and J601 (the same direction as their pin rows and refdes)
    S.label(TOP, "STACK", [(124.2, 100.0 + 0.5 * k, 90) for k in (0, 1, -1, 2, -2)], 1.0, True, "label",
            own=("J601", "J602"))
    S.label(BOT, "CAN TERM", around(S, "JP502", "CAN TERM") + around(S, "JP501", "CAN TERM"), 0.8, True, "label",
            own=("JP501", "JP502"))
    for side, anchor, members, title, desc, frame in SECTIONS:
        if frame != "sector":
            S.box(side, anchor, members, title, desc, frame=frame)
    for ref, s in FUNC.items():
        if ref.startswith(LATE):
            func_label(ref, s)
    S.label(BOT, "RocketX Power/IO rev A\n2026-12-07", S.free_spots((107, 100), 24), 1.0, True, "label")
    S.label(TOP, "RocketX PWR/IO rev A", S.free_spots((95, 112), 22), 1.0, True, "label")
    placed, fab_only = S.refdes(lambda r: r not in FUNC and r not in HINT and r not in SERVO_F
                                and (r[0] in "UJLF" or r[0] == "D"))
    probs = S.check()
    global SILK_REPORT
    SILK_REPORT = (S.report, probs, placed, fab_only)


RADIAL_GROUPS = ("SERVO 1-4", "SERVO 5-8", "STATUS")    # fans: rows run along the rim, not in one frame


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
