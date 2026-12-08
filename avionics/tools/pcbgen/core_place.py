"""Core board placement (KiCad 9 python):  python core_place.py

Floorplan, seen from the top (0 deg = +X, CCW; board centre (100, 100), y down). The Teensy 4.1 takes the
middle band; the two half-moons beside it mirror each other about the 90 / 270 deg axis, each split into an
upper L (column beside the Teensy + bar under the mounting hole), a middle block and a lower L:

             LEFT (180 deg)                         RIGHT (0 deg)
    upper    STATUS: LED drivers | LED bar          POWER: VIN mux (TPS2116) | +3V3_SENS LDO bar
    middle   RF harness J603 / J604 | SPI0 split    IMU row (ICM-45686, BMI088, ADXL375) / GPIO expander
    lower    +3V3_RF LDO bar | buzzer driver        baro bar (BMP581, MS5607) | debug UART ESD

BOTTOM (aft, faces the Power/IO board, everything iron-soldered or bare copper):
    0 deg    stack connectors J601 (outer) / J602 (inner), 4.7 mm further in than the Power/IO board's J601 / J602
             so the two mated plugs sit side by side in the 12 mm gap; pin rows face out, so pin n lies straight
             above pin n of the Power/IO connector (1:1 harness, straight wires, S-jog only).
    300 deg  debug UART J501 (GH-4 side entry, opening at the rim), under its ESD block
    180 deg  rail test points (Keystone 5019) in one column, buzzer BZ501 under its driver
    centre   bus test pads TP509-TP525 in one column between the Teensy socket rows
The Teensy USB end points to 90 deg, its microSD end to 270 deg; nothing but routing lies under the module.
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
BOARD = os.path.join(AV, "core")
NET = os.path.join(BOARD, "output", "pcb.net")
PCB = os.path.join(BOARD, "core.kicad_pcb")

P = Placement()
TOP, BOT = "top", "bottom"


def put(ref, x, y, rot=0.0, side=TOP):
    P.pos.pop(ref, None)
    P.at(ref, x, y, rot, side)


def rel(ref, base, lx, ly, rot=0.0):
    P.pos.pop(ref, None)
    P.rel(ref, base, lx, ly, rot)


# ================================================================ mechanics
for i, (x, y) in enumerate(M.holes(), 1):
    put("H%d" % i, x, y)
TX, TY = 100.0, 100.6           # Teensy: courtyard (USB overhang included) centred; pins at x = 92.38 / 107.62
put("U101", TX, TY, 0)

# ================================================================ bottom: stack connectors (0 deg)
for j, (r, a) in M.STACK_CONN.items():
    P.polar(j, r - 4.7, a, BOT, face=(0, -1))

# ================================================================ top, upper right: POWER
# column beside the Teensy VIN pin (pad 48, top right): VUSB wire pad, TPS2116 with its output caps towards
# the Teensy, inputs below, PR1 divider beside them; bar under H1: +3V3_SENS LDO with CIN | IC | COUT
put("PAD201", 111.2, 70.3)
put("U201", 113.9, 74.6, 0)          # VIN pins 2 / 7 on top, +5V_LOGIC 3 / 5, VUSB 6, PR1 4 below
put("C203", 111.2, 73.8, 90)
put("C204", 113.9, 72.1, 0)
put("R203", 116.7, 73.9, 90)         # ST pull-up at pin 8
put("C202", 113.1, 77.7, 90)         # +5V_LOGIC in
put("C201", 114.9, 77.7, 90)         # VUSB in
put("R201", 111.15, 77.2, 90)
put("R202", 111.15, 79.25, 90)
BAR_U = 85.0
put("C205", 111.7, BAR_U, 90)
put("U202", 115.4, BAR_U, 0)
put("C206", 119.0, BAR_U, 90)
put("C207", 120.8, BAR_U, 90)

# ================================================================ top, upper left: STATUS
# column: the two LED drivers (gate R + pull-down beside the gate); bar under H2: four LED | R pairs
put("Q501", 84.6, 72.6, 180)
put("R503", 88.7, 72.0, 0)
put("R504", 88.7, 73.3, 0)
put("Q502", 84.6, 77.2, 180)
put("R506", 88.7, 76.6, 0)
put("R507", 88.7, 77.9, 0)
LED_Y = 84.42
for k, (d, r) in enumerate((("D501", "R501"), ("D502", "R502"), ("D503", "R505"), ("D504", "R508"))):
    put(d, 73.0 + 4.6 * k, LED_Y, 90)
    put(r, 74.45 + 4.6 * k, LED_Y, 90)

# ================================================================ top, middle left: RF harness + SPI0 split
RF_Y = 100.3
put("J603", M.CX - 28.9, RF_Y, 90)    # pins face the centre, pin 1 (+3V3_RF) at the lower end
put("J604", M.CX - 20.0, RF_Y, 90)
SPI_ROWS = (96.79, 99.33, 101.87, 104.41)          # the Teensy pin pitch (pads 11-14 of the left row)
for ref, y in zip(("R601", "R604", "R602", "R603"), SPI_ROWS):   # radio branch: SCK, CS, MOSI, MISO
    put(ref, 86.0, y, 0)
for ref, y in zip(("R605", "R608", "R606", "R607"), SPI_ROWS):   # EXP branch + radio RST pull-up
    put(ref, 88.6, y, 0)

# ================================================================ top, middle right: IMU row, GPIO expander
IMU_Y = 97.1                          # all three IMUs at 0 deg: axes parallel to the board axes
put("U301", 112.9, IMU_Y, 0)          # ICM-45686, closest to the roll axis
put("R301", 115.2, IMU_Y - 3.3, 90)   # CS pull-up, beside the IMU1 label
put("C302", 112.3, IMU_Y + 2.8, 90)   # VDDIO pin 5
put("C301", 113.6, IMU_Y + 2.8, 90)   # VDD pin 8
put("C304", 115.6, IMU_Y + 0.5, 90)   # BMI088 VDDIO pin 11
put("U302", 118.4, IMU_Y, 0)          # BMI088
put("R302", 117.8, IMU_Y - 4.2, 90)
put("R303", 119.0, IMU_Y - 4.2, 90)
put("C303", 121.0, IMU_Y - 0.5, 90)   # VDD pin 3
put("U303", 124.6, IMU_Y, 0)          # ADXL375 (DNP footprint)
put("C305", 122.5, IMU_Y + 4.2, 0)    # 1u at VS pin 6 (ADXL375 DS: C_S at V_S)
put("C306", 123.6, IMU_Y - 4.2, 0)    # 100n at VDD I/O pin 1
put("R304", 125.0, IMU_Y + 4.2, 90)   # CS pull-up, pin 7
put("R305", 126.3, IMU_Y + 4.2, 90)   # INT1 pull-down, pin 8
GPIO_Y = 107.6
put("U103", 118.0, GPIO_Y, 90)        # pins 13-24 on top (I2C at the left end), 1-12 below
for ref, y in (("C101", -2.7), ("R102", -1.5), ("R103", -0.3), ("R101", 2.9)):
    put(ref, 111.6, GPIO_Y + y, 0)

# ================================================================ top, lower left: +3V3_RF LDO, buzzer driver
BAR_L = 115.3
put("C208", 73.6, BAR_L, 90)
put("U203", 76.9, BAR_L, 0)
put("C209", 80.2, BAR_L, 90)
put("C210", 82.2, BAR_L, 90)
put("Q503", 85.0, 120.5, 0)
put("R510", 88.8, 119.9, 0)
put("R511", 88.8, 121.2, 0)
put("D505", 86.4, 123.5, 0)
put("R509", 86.4, 126.1, 0)

# ================================================================ top, lower right: baros, debug ESD
BAR_R = 115.1
DX = 0.35
put("R402", 117.6 + DX, BAR_R, 90)    # MS5607 CS pull-up (column side)
put("U401", 119.8 + DX, BAR_R, 0)     # BMP581
put("C401", 122.2 + DX, BAR_R - 1.05, 90)
put("C402", 122.2 + DX, BAR_R + 1.05, 90)
put("R401", 123.3 + DX, BAR_R - 1.05, 90)
put("C403", 123.3 + DX, BAR_R + 1.05, 90)
put("U402", 126.9 + DX, BAR_R, 90)    # MS5607
put("U501", 112.0, 120.9, 0)
put("R512", 114.6, 120.25, 0)
put("R513", 114.6, 121.55, 0)
put("F501", 113.6, 124.6, 0)

# ================================================================ bottom: debug connector, buzzer, test points
# 299 deg / r 30.8: the courtyard keeps 3.5 mm from the H4 hole centre (standoff hex 5 mm AF: r 2.9) and 1.8 mm
# from the socket pins; the checker's square hole keep-out reports it, accepted (ALLOWED_OVERLAP)
J501_AT = (float(os.environ.get("J501_R", 30.8)), float(os.environ.get("J501_A", 299)))
P.polar("J501", J501_AT[0], J501_AT[1], BOT, face=(0, -1))      # opening at the rim
put("BZ501", 100.0, 124.4, float(os.environ.get("BZ_ROT", 90)), BOT)    # between the socket rows, microSD end
RAIL_TP = ["TP501", "TP502", "TP503", "TP504", "TP505", "TP508", "TP506", "TP507"]
for i, t in enumerate(RAIL_TP):
    put(t, 86.8, 84.4 + 3.25 * i, 0, BOT)
BUS_TP = ["TP509", "TP510", "TP511", "TP512", "TP513", "TP514", "TP515", "TP516", "TP517", "TP518", "TP519",
          "TP520", "TP521", "TP522", "TP523", "TP524", "TP525"]
for i, t in enumerate(BUS_TP):
    put(t, 95.6, 74.0 + 2.5 * i, 0, BOT)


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


SECTIONS = [  # (side, title, desc, members, outline, title spot)
    (TOP, "POWER", "VIN mux, LDO", ["PAD201", "U201", "C201", "C202", "C203", "C204", "R201", "R202", "R203",
                                    "C205", "U202", "C206", "C207"],
     ell((109.5, 68.3, 117.65, 82.55), (109.5, 82.55, 133.0, 87.45), "left"), (126.5, 84.6)),
    (TOP, "STATUS", None, ["Q501", "Q502", "R503", "R504", "R506", "R507", "D501", "D502", "D503", "D504",
                           "R501", "R502", "R505", "R508"],
     ell((82.35, 68.3, 90.5, 82.3), (67.0, 82.3, 90.5, 87.4), "right"), (86.4, 80.6)),
    (TOP, "RF", "radio", ["J603", "J604"], rect(66.0, 87.9, 83.85, 112.4), (79.8, 90.0)),
    (TOP, "SPI0", "22R", ["R601", "R602", "R603", "R604", "R605", "R606", "R607", "R608"],
     rect(84.55, 94.6, 90.5, 109.4), (87.3, 107.2)),
    (TOP, "IMU", None, ["U301", "C301", "C302", "R301", "U302", "C303", "C304", "R302", "R303", "U303", "C305",
                        "C306", "R304", "R305"], rect(109.5, 91.4, 134.5, 102.8), (131.0, 100.6)),
    (TOP, "GPIO", "TCA9535", ["U103", "C101", "R101", "R102", "R103"], rect(109.5, 103.35, 134.5, 112.0),
     (127.5, 107.6)),
    (TOP, "3V3 RF", "radio LDO", ["C208", "U203", "C209", "C210"],
     rect(67.0, 112.9, 90.5, 117.75), (86.4, 115.3)),
    (TOP, "BUZZER", None, ["Q503", "R510", "R511", "D505", "R509"], rect(82.35, 118.25, 90.5, 133.0), None),
    (TOP, "BARO", "foam cap", ["R402", "U401", "C401", "C402", "R401", "C403", "U402"],
     [(109.5, 112.55), (133.0, 112.55), (133.0, 119.2), (124.6, 119.2), (123.2, 117.75), (109.5, 117.75)],
     (113.6, 115.1)),                   # stepped down at the rim to hold the BARO2 name
    (TOP, "DEBUG", "UART3 ESD", ["U501", "R512", "R513", "F501"], rect(109.5, 118.25, 117.65, 133.0), None),
    (BOT, "STACK", "to Power/IO", ["J601", "J602"], rect(110.9, 86.5, 134.0, 113.5), None),
    (BOT, "DEBUG", "J501", ["J501"], None, None),
    (BOT, "BUZZER", "BZ501", ["BZ501"], rect(93.9, 118.6, 106.1, 133.0), (100.0, 131.0)),
    (BOT, "RAILS", None, RAIL_TP, rect(75.5, 82.4, 90.9, 111.6), (84.0, 110.0)),
    (BOT, "BUS", None, BUS_TP, rect(93.9, 72.5, 106.1, 118.1), (100.0, 116.6)),
]
SENSORS = ("U301", "U302", "U303", "U401", "U402")
FUNC = {"U301": "IMU1", "U302": "IMU2", "U303": "HIGH-G", "U401": "BARO1", "U402": "BARO2",
        "J601": "J601", "J602": "J602", "J604": "GNSS",
        "D501": "PWR", "D502": "ARM", "D503": "GNSS", "D504": "LOG", "PAD201": "VUSB",
        "TP501": "VIN", "TP502": "5V", "TP503": "3V3", "TP504": "SENS", "TP505": "RF", "TP506": "GND",
        "TP507": "GND", "TP508": "LOOP",
        "TP509": "SDA", "TP510": "SCL", "TP511": "SPI1 SCK", "TP512": "SPI1 MOSI", "TP513": "SPI1 MISO",
        "TP514": "SPI0 SCK", "TP515": "SPI0 MOSI", "TP516": "SPI0 MISO", "TP517": "CAN TX", "TP518": "CAN RX",
        "TP519": "UART TX", "TP520": "UART RX", "TP521": "GNSS TX", "TP522": "GNSS RX", "TP523": "PPS",
        "TP524": "DBG TX", "TP525": "DBG RX"}
FRAMES = []
LIM = M.R_BOARD - 0.6 - 0.15          # frame line limit (silk EDGE_CLR + stroke)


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


def extras(b):
    import silk
    S = silk.Silk(b, P, pcbgen.LAST_GEOMS)
    for side, title, desc, members, outline, spot in SECTIONS:
        if outline is None:             # J501: rectangle in its own (rim) frame, grown inwards for the title
            S.plan_orect(side, members[0], members, title, desc, grow=(6.0, 0.0, 0.0, 0.0),
                         pref=pcbgen._xform((-8.6, 0.0), *P.pos[members[0]]))
            continue
        poly = clip_round(outline)
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        tc, dc = S._scan_text(side, poly, title, desc, spot or ((min(xs) + max(xs)) / 2, max(ys) - 2.0), members)
        S._draw_planned(side, poly, title, desc, tc, dc, members)
    for ref, s in FUNC.items():
        side = P.pos[ref][3]
        x, y = P.pos[ref][:2]
        if ref.startswith("D50"):       # LED bar: label under the LED / R pair
            cands = [(x + 0.7 + 0.25 * k, y + 2.25 + 0.1 * j, 0) for j in range(4) for k in (0, -1, 1, -2, 2)]
        elif ref in BUS_TP:             # one column, label right of the pad
            w = S.width(s, 0.8, True)
            cands = [(x + 1.6 + w / 2 + 0.1 * k, y, 0) for k in range(6)]
        elif ref in RAIL_TP:            # label left of the test point (seen from below: mirrored text)
            w = S.width(s, 0.8, True)
            cands = [(x - 3.1 - w / 2 - 0.1 * k, y, 0) for k in range(10)]
        elif ref in ("J601", "J602"):  # above the connector's upper end
            cands = [(x + 0.1 * k, 87.3 - 0.1 * j, 0) for j in range(6) for k in (0, 1, -1, 2, -2)]
        elif ref == "U303":             # ADXL375 is 5 mm tall with parts above and below: name on its right
            w = S.width(s, 0.8, True)
            cands = [(x + 2.1 + w / 2 + 0.1 * k, y + 0.1 * j, 0) for k in range(8) for j in (0, -1, 1, -2, 2)]
        elif ref in ("U401", "U402"):  # baro names under the packages (BARO2 slides left, away from the rim)
            h0 = {"U401": 1.9, "U402": 2.5}[ref]
            cands = [(x - 0.25 * k, y + h0 + 0.1 * j, 0) for j in range(10) for k in range(12)]
        elif ref in SENSORS:            # sensor name centred straight above or below the package
            h0 = {"U301": 2.2, "U302": 3.1, "U401": 1.9, "U402": 2.5}[ref]   # half body + pads + gap
            cands = [(x + 0.25 * k, y + sgn * (h0 + 0.1 * j), 0) for j in range(30) for sgn in (-1, 1)
                     for k in (0, 1, -1, 2, -2)]
        elif ref == "J604":             # under the connector, in the RF frame
            cands = [(x + 0.1 * k, 109.6 + 0.1 * j, 0) for j in range(10) for k in (0, 1, -1, 2, -2)]
        else:
            cands = [(x + 0.25 * i, y + 0.25 * j, 0) for i in range(-16, 17) for j in range(-16, 17)
                     if math.hypot(i, j) > 6]
            cands.sort(key=lambda q: math.hypot(q[0] - x, q[1] - y))
        S.label(side, s, cands, 0.8, True, "label", own=(ref,), avoid_court=True)
    S.label(TOP, "RocketX CORE rev A", S.free_spots((122.0, 89.6), 33), 0.8, True, "label")
    S.label(BOT, "RocketX Core rev A\n2026-12-08", S.free_spots((120.5, 84.2), 33), 0.8, True, "label")
    placed, fab_only = S.refdes(lambda r: P.pos[r][3] == BOT and r not in FUNC)
    global SILK_REPORT, FRAMES
    SILK_REPORT = (S.report, S.check(), placed, fab_only)
    FRAMES = S.frames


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


UNFRAMED = ("H", "U101")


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


ALLOWED_OVERLAP = {"courtyard overlap H4 / J501"}


def main():
    comps, missing, log = pcbgen.build(NET, PCB, P, extras=extras, silk_ref=lambda r: False)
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
