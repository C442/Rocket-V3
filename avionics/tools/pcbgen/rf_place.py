"""RF board placement (KiCad 9 python):  python rf_place.py

Top board of the stack. Floorplan, seen from the TOP (nose side; 0 deg = +X, CCW; board centre (100, 100), y down):

                         90 deg   MAG: MMC5983MA + CAP / VDD / VDDIO caps (far from radio, harness and inductors)
    180 deg  TEST: rail test       centre   GNSS patch 18x18 (Taoglas CGGBP), pin feed     0 deg  RADIO CTRL: PA/LNA
             points + bus pads                                                                    NOR gate, E28 100n
                         270 deg  ANT (u.FL / ESD option) + GNSS: MAX-M10S, supply filter, test pads

BOTTOM (aft, faces the core board; only iron-friendly parts):
    180 deg  harness J401 (radio, GH-15) / J402 (GNSS + mag, GH-8): mates of core J603 / J604, 4.7 mm further in
             (like core J601 / J602 vs the Power/IO board), pin rows facing out, so pin n sits straight above pin n.
    0 deg    E28-2G4M20S radio module, radial: castellated pins towards the centre, antenna end (IPEX) at the rim,
             10u / 22u (0805) beside pin 1. Under the patch only the 50 Ohm feed line (B.Cu GCPW over In2 GND).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbgen  # noqa: E402
from pcbgen import M, Placement, _box  # noqa: E402
import pcbnew  # noqa: E402

AV = os.path.normpath(os.path.join(HERE, "..", ".."))
BOARD = os.path.join(AV, "rf")
NET = os.path.join(BOARD, "output", "pcb.net")
PCB = os.path.join(BOARD, "rf.kicad_pcb")

P = Placement()
TOP, BOT = "top", "bottom"


def put(ref, x, y, rot=0.0, side=TOP):
    P.pos.pop(ref, None)
    P.at(ref, x, y, rot, side)


# ================================================================ mechanics
for i, (x, y) in enumerate(M.holes(), 1):
    put("H%d" % i, x, y)

# ================================================================ bottom: harness (180 deg)
# core J603 / J604 (top side) sit at x = CX - 28.9 / CX - 20.0, y 100.3, rot 90, pin rows facing the centre;
# ours are 4.7 mm further in with the pin rows facing out (same scheme as core J601 / J602 over Power/IO)
RF_Y = 100.3
put("J401", M.CX - 28.9 + 4.7, RF_Y, 90, BOT)
put("J402", M.CX - 20.0 + 4.7, RF_Y, 90, BOT)

# ================================================================ bottom: radio module (0 deg)
EX, EY = 119.0, 100.0                 # E28: local +y (antenna end) -> +X; pins 1-8 at y 92.8, 16-9 at y 107.2
put("U201", EX, EY, 270, BOT)
put("C202", 109.0, 89.6, 0, BOT)      # 10u at pin 1 (+3V3_RF)
put("C201", 112.8, 89.6, 0, BOT)      # 22u

# ================================================================ top: GNSS patch (centre, a little up)
AX, AY = 100.0, 98.0                  # feed pin at (AX, AY + 1.8)
put("AE101", AX, AY, 0)

# ================================================================ top: ANT - feed via, R102, ESD / u.FL option
FEED_X = 100.0
put("R102", FEED_X, 112.0, 270)       # pin 1 (patch feed, via from B.Cu) up, pin 2 -> RF node
NODE_Y = 114.4
put("D101", FEED_X + 1.6, NODE_Y, 0)  # ESD shunt, pin 1 on the node
put("C104", FEED_X - 2.3, NODE_Y, 0)  # DC block to the u.FL (pin 2 on the node)
put("J101", FEED_X - 5.4, NODE_Y, 180)  # centre pin towards C104
put("L101", FEED_X - 4.35, 110.9, 270)  # bias-T: L101 above the u.FL centre pin
put("C105", FEED_X - 6.6, 109.9, 180)
put("R103", FEED_X - 9.2, 112.9, 90)

# ================================================================ top: GNSS receiver (270 deg)
MX, MY = FEED_X - 3.3, 124.3          # MAX-M10S rot 90: RF_IN (pin 11) at (FEED_X, MY - 4.75), straight below R102
put("U101", MX, MY, 90)
SUP_Y = 131.9                         # supply filter row under the VCC pins: C102 | C101 | FB101 | C106
put("C102", 98.0, SUP_Y, 0)           # 100n at VCC / VCC_IO (pins 7 / 8)
put("C101", 101.0, SUP_Y, 0)          # 10u
put("FB101", 104.4, SUP_Y, 180)       # ferrite, +3V3_SENS side on the right
put("C106", 107.7, SUP_Y, 0)          # 10u at the supply input (pin 1 = +3V3_SENS on the left)
put("C103", 88.6, 125.2, 0)           # V_BCKP option (DNP), left of the module under the title
put("R101", 88.6, 127.7, 0)
for i, t in enumerate(("TP101", "TP102", "TP103")):   # RESET_N, SAFEBOOT_N, EXTINT; labels to the right
    put(t, 105.6, 120.6 + 2.8 * i)

# ================================================================ top: MAG (90 deg)
GX, GY = 100.0, 77.0
put("U301", GX, GY, 0)
put("C302", GX - 0.25, GY + 3.0, 0)   # 10u CAP at pin 10
put("C301", GX - 0.2, GY - 2.9, 0)    # 1u VDD (pins 2 / 4)
put("C303", GX + 2.8, GY + 0.9, 90)   # 100n VDDIO pin 13
put("R301", GX + 2.8, GY - 2.2, 90)   # I2C pull-ups (DNP)
put("R302", GX + 4.0, GY - 2.2, 90)
put("TP301", GX - 3.6, GY)            # MAG_INT, label on its left

# ================================================================ top: RADIO CTRL (0 deg, above the E28 pins)
NX, NY = 117.6, 99.0                  # NOR gate between E28 RX_EN (pin 8, y 92.8) and TX_EN (pin 9, y 107.2)
put("U202", NX, NY, 0)                # pins 1-3 (TXEN, RFOFF, GND) left, 4 (RX_EN) / 5 (VCC) right
put("R201", NX - 3.25, NY - 0.95, 0)   # TXEN 100k pull-down at pin 1
put("R202", NX - 3.25, NY + 0.4, 0)    # RFOFF 10k pull-up at pin 2
put("C204", NX + 2.9, NY - 0.95, 90)  # 100n at VCC pin 5
put("C203", 112.4, 93.0, 0)           # 100n for E28 pin 1 (+3V3_RF, via to B.Cu)
put("TP201", NX + 3.0, NY + 3.4)      # RXEN, label to the right


# ================================================================ top: TEST (180 deg, above the harness)
RAIL_TP = ["TP401", "TP402", "TP403", "TP404"]      # +3V3_RF, +3V3_SENS, GND, GND; label under each
for i, t in enumerate(RAIL_TP):
    put(t, 71.0, 90.6 + 6.0 * i, 0)
# bus pads in the harness pin order (top to bottom): radio TXEN / BUSY / IRQ (J401), then SCL / SDA / PPS /
# GNSS RX / GNSS TX (J402); label right of each pad
BUS_TP = ["TP412", "TP411", "TP410", "TP409", "TP408", "TP407", "TP406", "TP405"]
for i, t in enumerate(BUS_TP):
    put(t, 77.6, 89.5 + 3.0 * i, 0)


# ================================================================ silkscreen
def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ell(col, bar, corner):
    """L-shaped outline from a column rectangle and a bar rectangle that share one side.
    corner: which bar end meets the column ("left" = column at the bar's left end)."""
    cx0, cy0, cx1, cy1 = col
    bx0, by0, bx1, by1 = bar
    if by0 >= cy1 - 1e-6:                 # bar below the column
        if corner == "left":
            return [(cx0, cy0), (cx1, cy0), (cx1, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
        return [(cx0, cy0), (cx1, cy0), (cx1, by1), (bx0, by1), (bx0, by0), (cx0, by0)]
    if corner == "left":                  # bar above the column
        return [(bx0, by0), (bx1, by0), (bx1, by1), (cx1, by1), (cx1, cy1), (cx0, cy1)]
    return [(bx0, by0), (bx1, by0), (bx1, cy1), (cx0, cy1), (cx0, by1), (bx0, by1)]


def clip_round(poly, step_deg=2.0):
    """Clip an outline (any simple polygon, screen points) to the frame limit circle: edge parts outside the
    circle are replaced by the arc between the exit and the re-entry point (exact intersections, so frames
    that meet at the rim keep their spacing)."""
    R = LIM
    out, on_circle = [], []

    def inside(p):
        return math.hypot(p[0] - M.CX, p[1] - M.CY) <= R + 1e-9

    def hits(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        fx, fy = a[0] - M.CX, a[1] - M.CY
        A, B, C = dx * dx + dy * dy, 2 * (fx * dx + fy * dy), fx * fx + fy * fy - R * R
        disc = B * B - 4 * A * C
        if A == 0 or disc < 0:
            return []
        sq = math.sqrt(disc)
        return sorted(t for t in ((-B - sq) / (2 * A), (-B + sq) / (2 * A)) if 0 < t < 1)

    n = len(poly)
    start = next(k for k in range(n) if inside(poly[k]))       # start at a vertex inside the circle
    pts = poly[start:] + poly[:start]
    exit_pt = None
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        if inside(a) and exit_pt is None:
            out.append(a)
        for t in hits(a, b):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if exit_pt is None:                 # leaving the circle
                out.append(q)
                exit_pt = q
            else:                               # coming back: arc from exit_pt to q, the short way
                a0 = math.atan2(exit_pt[1] - M.CY, exit_pt[0] - M.CX)
                a1 = math.atan2(q[1] - M.CY, q[0] - M.CX)
                d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
                m = max(1, int(abs(math.degrees(d)) / step_deg))
                for i in range(1, m):
                    ang = a0 + d * i / m
                    out.append((M.CX + R * math.cos(ang), M.CY + R * math.sin(ang)))
                out.append(q)
                exit_pt = None
    return out



LIM = M.R_BOARD - 0.6 - 0.15          # frame line limit (silk EDGE_CLR + stroke)


def _inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _seg_dist(p, q, a, b):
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


UNFRAMED = ("H",)


def frame_checks(gap=0.5):
    """Frames on one side never cross or come closer than `gap`; every part (except the Teensy and the holes)
    sits inside exactly one frame of its side."""
    out = []
    for i, f in enumerate(FRAMES):
        for g in FRAMES[i + 1:]:
            if f["side"] != g["side"]:
                continue
            a, b = f["poly"], g["poly"]
            d = min(_seg_dist(a[k], a[k - 1], b[m], b[m - 1]) for k in range(len(a)) for m in range(len(b)))
            if d < gap - 1e-6 or _inside(a, *b[0]) or _inside(b, *a[0]):
                out.append("frames %s / %s (%s): gap %.2f mm" % (f["title"], g["title"], f["side"], d))
    lim = M.R_BOARD - 0.8
    for ref, (x, y, rot, side) in sorted(P.pos.items()):
        if ref.startswith(UNFRAMED) or ref not in pcbgen.LAST_GEOMS:
            continue
        box = []
        for px, py in _box(pcbgen.LAST_GEOMS[ref][0], x, y, rot, side):
            r = math.hypot(px - M.CX, py - M.CY)
            box.append((px, py) if r <= lim else (M.CX + (px - M.CX) * lim / r, M.CY + (py - M.CY) * lim / r))
        n = sum(1 for f in FRAMES if f["side"] == side and all(_inside(f["poly"], px, py) for px, py in box))
        if n != 1:
            out.append("%s in %d frames" % (ref, n))
    return out


ALLOWED_OVERLAP = set()
SECTIONS = [  # (side, title, desc, members, outline, title spot)
    (TOP, "MAG", "MMC5983MA, no steel", ["U301", "C301", "C302", "C303", "R301", "R302", "TP301"],
     rect(91.6, 72.4, 108.4, 86.9), (100.0, 83.4)),
    (TOP, "GNSS ANT", "patch / u.FL option", ["AE101", "R102", "D101", "C104", "J101", "L101", "C105", "R103"],
     rect(89.0, 87.6, 110.4, 117.05), (105.6, 112.0)),
    (TOP, "GNSS", "MAX-M10S", ["U101", "C101", "C102", "C103", "C106", "FB101", "R101", "TP101", "TP102", "TP103"],
     rect(83.4, 117.6, 114.2, 140.0), (88.6, 120.6)),
    (TOP, "TEST", None, RAIL_TP + BUS_TP, rect(60.0, 87.0, 88.4, 113.2), (76.0, 111.8)),
    (TOP, "PA/LNA", "RX_EN = NOR", ["U202", "C204", "R201", "R202", "C203", "TP201"],
     rect(110.9, 91.6, 126.0, 106.0), (117.6, 104.2)),
    (BOT, "HARNESS", "to core J603 / J604", ["J401", "J402"], rect(60.0, 85.6, 89.3, 113.8), (80.5, 112.0)),
    (BOT, "RADIO", "E28-2G4M20S", ["U201", "C201", "C202"], rect(104.6, 84.8, 140.0, 109.3), (119.5, 88.0)),
]
FUNC = {"J401": "J401 RADIO", "J402": "J402 GNSS",
        "TP401": "3V3 RF", "TP402": "3V3 SENS", "TP403": "GND", "TP404": "GND",
        "TP405": "GNSS TX", "TP406": "GNSS RX", "TP407": "PPS", "TP408": "SDA", "TP409": "SCL",
        "TP410": "IRQ", "TP411": "BUSY", "TP412": "TXEN",
        "TP101": "RESET", "TP102": "SAFEBOOT", "TP103": "EXTINT", "TP201": "RXEN", "TP301": "INT"}
FRAMES = []
SILK_REPORT = ([], [], [], [])


def extras(b):
    import silk
    S = silk.Silk(b, P, pcbgen.LAST_GEOMS)
    for side, title, desc, members, outline, spot in SECTIONS:
        poly = clip_round(outline)
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        tc, dc = S._scan_text(side, poly, title, desc, spot or ((min(xs) + max(xs)) / 2, max(ys) - 2.0), members)
        S._draw_planned(side, poly, title, desc, tc, dc, members)
    for ref, s in FUNC.items():
        side = P.pos[ref][3]
        x, y = P.pos[ref][:2]
        w = S.width(s, 0.8, True)
        if ref in RAIL_TP:              # under the test point
            cands = [(x + 0.1 * k, y + 2.2 + 0.1 * j, 0) for j in range(8) for k in (0, 1, -1, 2, -2)]
        elif ref in BUS_TP:             # right of the pad
            cands = [(x + 1.5 + w / 2 + 0.1 * k, y, 0) for k in range(10)]
        elif ref == "TP301":            # left of the pad
            cands = [(x - 1.5 - w / 2 - 0.1 * k, y + 0.1 * j, 0) for k in range(10) for j in (0, 1, -1)]
        elif ref in ("J401", "J402"):   # above the connector
            cands = [(x + 0.1 * k, y - {"J401": 13.4, "J402": 8.9}[ref] - 0.1 * j, 0) for j in range(8)
                     for k in (0, 1, -1, 2, -2, 3, -3)]
        elif ref in ("TP101", "TP102", "TP103", "TP201"):  # right of the pad
            cands = [(x + 1.5 + w / 2 + 0.1 * k, y + 0.1 * j, 0) for k in range(10) for j in (0, 1, -1)]
        else:
            cands = [(x + 0.25 * i, y + 0.25 * j, 0) for i in range(-24, 25) for j in range(-24, 25)
                     if math.hypot(i, j) > 4]
            cands.sort(key=lambda q: math.hypot(q[0] - x, q[1] - y))
        S.label(side, s, cands, 0.8, True, "label", own=(ref,), avoid_court=True)
    S.label(TOP, "RocketX RF rev A", S.free_spots((118.0, 115.0), 33), 0.8, True, "label")
    S.label(BOT, "RocketX RF rev A\n2026-12-09", S.free_spots((100.0, 122.0), 33), 0.8, True, "label")
    placed, fab_only = S.refdes(lambda r: P.pos[r][3] == BOT and r not in FUNC)
    global SILK_REPORT, FRAMES
    SILK_REPORT = (S.report, S.check(), placed, fab_only)
    FRAMES = S.frames


def main():
    comps, missing, log = pcbgen.build(NET, PCB, P, extras=extras, silk_ref=lambda r: False)
    sys.path.insert(0, os.path.join(HERE, "..", "models3d"))
    import link_models                  # stock footprints without a KiCad model file -> RocketX STEP
    t = open(PCB, encoding="utf-8").read()
    t, k = link_models.repoint(t)
    open(PCB, "w", encoding="utf-8").write(t)
    print("3D: %d stock model references repointed to RocketX.3dshapes" % k)
    for line in log:
        if line not in ALLOWED_OVERLAP:
            print(line)
    rep, probs, placed, fab_only = SILK_REPORT
    for line in rep:
        print("silk:", line)
    print("silk refdes on silk: %d, fab only: %d" % (len(placed), len(fab_only)))
    print("OVERLAP CHECK: %d problem(s)" % len(probs))
    for line in probs:
        print("  ", line)
    fc = frame_checks()
    print("FRAME CHECK: %d problem(s)" % len(fc))
    for line in fc:
        print("  ", line)
    print("placed %d / %d, off-board: %s" % (len(comps) - len(missing), len(comps), " ".join(missing) or "-"))


if __name__ == "__main__":
    main()
