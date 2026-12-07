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
P.at("J101", x, y + 2.5, 90, BOT)                          # XT30: pad 1 (-) at y+2.5, pad 2 (+) at y-2.5
P.polar("J102", 30.0, 205, BOT, face=(0, 1))
P.rel("D102", "J102", -2.5, 5.0, 0)                        # TVS on PAD_V_IN (pins 1/2)
P.rel("U104", "J102", 2.5, 5.0, 90)                        # UART ESD (pins 5/6)
P.rel("R110", "J102", 1.9, 7.6, 90)
P.rel("R111", "J102", 3.1, 7.6, 90)
P.polar("J301", 30.5, 159, BOT, face=(0, 1))
P.rel("D302", "J301", 0.6, 4.6, 0)
P.rel("R324", "J301", 0.6, 6.6, 90)

# ---------------------------------------------------------------- bottom: expansion (J502, -13 deg)
# local frame of J502: x along the pin row (pin n at -8.125 + 1.25 (n-1)), +y towards the centre.
# row y=5: TVS/ESD per pin group, row y=7.8: series R / I2C pull-ups under their pins, y=12: rail PTC fuses
P.polar("J502", 29.3, -13, BOT, face=(0, 1))
J5 = lambda n: -8.125 + 1.25 * (n - 1)
for ref, lx, ly, r in (("D502", -9.4, 6.0, 90), ("D503", -6.9, 6.0, 90), ("D504", -4.7, 5.0, 0),
                       ("U503", -1.25, 5.0, 90), ("U504", 4.4, 5.0, 90), ("D505", 7.9, 5.0, 0),
                       ("F502", -10.2, 12.0, 90), ("F503", -6.0, 12.0, 90), ("F504", -1.8, 12.0, 90),
                       ("R511", J5(9), 10.0, 90)):
    P.rel(ref, "J502", lx, ly, r)
for ref, pin in (("R512", 5), ("R513", 6), ("R504", 7), ("R505", 8), ("R506", 9),
                 ("R507", 11), ("R508", 12), ("R509", 13), ("R510", 14)):
    P.rel(ref, "J502", J5(pin), 7.8, 90)

# ---------------------------------------------------------------- bottom: CAN (J501, 23 deg)
P.polar("J501", 30.5, 23, BOT, face=(0, 1))
for ref, lx, ly, r in (("U502", -1.25, 5.3, 90), ("D501", 4.5, 4.6, 0), ("F501", 4.5, 9.0, 90),
                       ("JP501", -3.5, 9.0, 90), ("JP502", -0.6, 9.0, 90),
                       ("R502", -3.5, 12.0, 90), ("R503", -0.6, 12.0, 90), ("C503", -2.05, 13.8, 0),
                       ("U501", -2.0, 18.5, 270)):
    P.rel(ref, "J501", lx, ly, r)

# ---------------------------------------------------------------- top: stack connectors
for j, (r, a) in M.STACK_CONN.items():
    P.polar(j, r, a, TOP, face=(0, 1))

# ---------------------------------------------------------------- top: power input (180 deg)
P.at("U101", 79.5, 95.0, 0, TOP)                           # IN left (pin 5), OUT right (pin 6)
P.at("R101", 86.5, 95.0, 0, TOP)                           # shunt VBAT_EFUSE -> VBAT_PROT
P.at("U103", 86.5, 90.0, 270, TOP)                         # INA228 right above the shunt (Kelvin)
P.at("U102", 79.5, 106.0, 0, TOP)

# ---------------------------------------------------------------- top: servo bucks
# one row per buck (U301 local frame, U302 = the same turned 180 deg): output caps | L | IC | input caps,
# every cap upright with its GND pad on the PGND side (local -y) so one short top-layer PGND strip closes both
# the input loop (PVIN 10-12 / PGND 15-16) and the output loop; SS / FB parts below the IC (quiet side).
P.at("U301", 100.0, 77.0, 0, TOP)                          # SW pins 1-3 left, PVIN 10-12 right
P.at("U302", 100.0, 123.0, 180, TOP)
for u, k in (("U301", "30"), ("U302", "31")):
    L = "L301" if u == "U301" else "L302"
    P.rel(L, u, -4.8, 0.0, 180)
    for ref, lx, ly, r in ((k + "3", 2.7, -0.5, 90), (k + "1", 4.3, -0.4, 90), (k + "2", 6.4, -0.4, 90),
                           (k + "5", -8.4, -0.4, 90), (k + "6", -10.5, -0.4, 90), (k + "7", -12.6, -0.4, 90),
                           (k + "4", 1.6, 3.2, 90)):
        P.rel("C" + ref, u, lx, ly, r)
    P.rel("R" + k + "6", u, -0.6, 3.2, 90)
    P.rel("R" + k + "5", u, -1.8, 3.2, 90)

# ---------------------------------------------------------------- top: logic supplies, enable logic
# one row in the centre, power flowing towards J602: Cin | U201 | L201 | Cout (+5V) | U202 LDO | Cout (+3V3)
P.at("U201", 94.0, 101.0, 0, TOP)                          # VIN pins 2/3 left, SW/VOS right
for ref, lx, ly, r in (("C202", -2.2, 0.0, 90), ("C201", -3.9, 0.0, 90), ("L201", 4.0, 0.0, 0),
                       ("C203", 7.4, 0.0, 90), ("C204", 9.5, 0.0, 90), ("C205", 11.7, 0.0, 90),
                       ("U202", 15.0, 0.0, 0), ("C206", 18.3, 0.0, 90), ("C207", 20.0, 0.0, 90)):
    P.rel(ref, "U201", lx, ly, r)
P.at("U303", 110.0, 109.0, 0, TOP)

# ---------------------------------------------------------------- top: test points, LEDs (rim)
TP_TOP = ["TP606", "TP604", "TP601", "TP602", "TP603"]        # GND, SERVO_A, VBAT_PROT, +5V, +3V3
TP_BOT = ["TP607", "TP605", "TP608", "TP609"]                 # GND, SERVO_B, SDA, SCL
for i, t in enumerate(TP_TOP):
    P.polar(t, 31.3, 109.0 - i * 9.5, TOP, face=(0, 1))
for i, t in enumerate(TP_BOT):
    P.polar(t, 31.3, 251.0 + i * 9.5, TOP, face=(0, 1))
for i, d in enumerate(("D601", "D602", "D603")):
    P.polar(d, 32.2, 147 + 6 * i, TOP, face=(0, 1))
    P.polar("R60%d" % (i + 1), 29.7, 147 + 6 * i, TOP, face=(0, 1))

# fiducials (JLC PCBA: 3 per assembled side)
FIDS = {}
for side, angs in ((TOP, (60, 200, 330)), (BOT, (52, 142, 232))):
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
near("J101", "D101", "C101", "C102", side=TOP)
near("U101", "R102", "R103", "R104", "R105", "C103", "C104")
near("U103", "C111", "R115", "R112")
near("R112", "R113", "R114")
near("R114", "C110")
near("R101", "C108", "C109")
near("U102", "C105", "R106", "R107", "R108", "R109", "C106", "C107")
# servo buck A / B: input caps on PVIN/PGND first, then output caps, then the small ones
# logic supplies
near("U303", "C321", "R321", "R322", "R323", "R325")
# CAN transceiver
near("U501", "C501", "C502", "R501")
# LEDs


# ---------------------------------------------------------------- silkscreen
TP_LBL = {"TP606": "GND", "TP604": "SA", "TP601": "VB", "TP602": "5V", "TP603": "3V3",
          "TP607": "GND", "TP605": "SB", "TP608": "SDA", "TP609": "SCL"}
LED_LBL = {"D601": "VB", "D602": "SA", "D603": "SB"}


def rel_xy(base, lx, ly):
    bx, by, brot, side = P.pos[base]
    d = Placement.screen_dir((lx, ly), brot, side)
    return bx + d[0], by + d[1]


def tangent(a):
    """Text angle along the rim at polar angle a, kept readable (upright-ish)."""
    t = (a - 90) % 360
    return t - 180 if 90 < t <= 270 else t


def extras(b):
    F, B = pcbnew.F_SilkS, pcbnew.B_SilkS
    import math
    def ang_of(x, y):
        return math.degrees(math.atan2(M.CY - y, x - M.CX))
    for t, s in TP_LBL.items():
        a = ang_of(*P.pos[t][:2])
        x, y = M.polar(33.8, a)
        text(b, s, x, y, F, 0.8, True, angle=tangent(a))
    for d, s in LED_LBL.items():
        a = ang_of(*P.pos[d][:2])
        x, y = M.polar(27.6, a)
        text(b, s, x, y, F, 0.8, True, angle=tangent(a))
    for j, a in SERVO_ANG.items():
        x, y = rel_xy(j, 0.6, 4.15)
        text(b, "S" + j[-1], x, y, B, 0.8, True, angle=-tangent(a))
    for j, s, lx, ly in (("J102", "PAD", 0.0, 9.6), ("J301", "ARM", 0.0, 8.8),
                         ("J502", "EXP", 5.5, 10.5), ("J501", "CAN", 4.5, 13.6)):
        x, y = rel_xy(j, lx, ly)
        a = ang_of(*P.pos[j][:2])
        text(b, s, x, y, B, 1.0, True, angle=-tangent(a))
    x, y = M.polar(23.6, 180)
    text(b, "BATT", x, y, B, 1.0, True, angle=-90)
    text(b, "RocketX Power/IO", 100, 106.5, B, 1.2, True)
    text(b, "rev A  2026-12-07", 100, 108.5, B, 0.9)
    text(b, "RocketX PWR/IO rev A", 100, 113.5, F, 0.9, True)


# XT30 (THT): hand-soldered by Ben, not JLC-assembled (excluded from the CPL / JLC BOM)
HAND_SOLDERED = ("J101",)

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
    pcbgen.netclasses(PCB.replace(".kicad_pcb", ".kicad_pro"), NETCLASSES, NETCLASS_PATTERNS,
                      track_widths=(0.15, 0.2, 0.3, 0.5, 0.8, 1.2, 2.5), vias=((0.6, 0.3), (0.8, 0.4)))
    print("placed %d / %d, off-board: %s" % (len(comps) - len(missing), len(comps), " ".join(missing) or "-"))


if __name__ == "__main__":
    main()
