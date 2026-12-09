"""Routing for the RF board (run with KiCad 9 python after rf_place.py).

Stages (the board is re-created from the placed state every run):
  1. clear old copper; net classes into rf.kicad_pro
  2. In1.Cu solid GND plane (patch ground + RF reference); hand-routed 50 Ohm GNSS feed (patch pin -> B.Cu GCPW
     over an In2 GND strip -> via -> R102 -> RF_IN on F.Cu over In1) with GND via fences; keep-outs: no tracks
     on F.Cu under the patch and the MAX-M10S (u-blox UBX-20053088 3.3), nothing under the magnetometer,
     no copper on B.Cu under the E28 antenna half; bottom parts get thermal spokes (iron)
  3. Freerouting 2.6.0 for every signal and power net on F.Cu / In2.Cu / B.Cu (In1 is a power plane)
  4. GND pours on F.Cu / In2.Cu / B.Cu, stitching to In1 (~4 mm grid + edge ring), island vias,
     tracks covered by a same-net pour removed (Ben: no tracks on top of pours)
Usage: python rf_route.py [--no-autoroute] [--passes N]
Cloud: FR_EXTERNAL=1 stops after the DSN export with "NEED_FREEROUTE <dsn>"; run Freerouting outside the
KiCad chroot, then run this script again (it reuses the .ses while the DSN is unchanged).

The generic helpers (Obstacles, stitching, pour pruning, Freerouting call) come from pio_route.py; its
Power/IO-specific keep-outs (servo bridges, current-via fields) are switched off here.
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbgen            # noqa: E402
import pio_route as pr   # noqa: E402

pr.SERVO_BRIDGES = ()    # no Power/IO keep-outs on this board
pr.POWER_VIAS = []

AV = os.path.normpath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(AV, "rf", "rf.kicad_pcb")
OUT = os.path.join(AV, "rf", "output", "routing")
pr.OUT = OUT
if os.environ.get("JAVA"):
    pr.JAVA = os.environ["JAVA"]
if os.environ.get("FREEROUTING"):
    pr.FREEROUTING = os.environ["FREEROUTING"]

MM = pcbnew.FromMM
F, B, IN1, IN2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
CX, CY, R_BOARD = pr.CX, pr.CY, pr.R_BOARD
VIA_SIG = pr.VIA_SIG

# net classes: (track, clearance, via d, via drill). +3V3_RF carries the E28 TX bursts (~140 mA), +3V3_SENS the
# GNSS + magnetometer (~30 mA). RF: 50 Ohm GCPW on the 0.21 mm 7628 prepreg (0.38 mm track, 0.25 mm gap to the
# pour, estimate; confirm with JLC's impedance calculator) - those nets are hand-routed and locked.
NETCLASSES = {
    "Default": (0.2, 0.15, 0.6, 0.3),
    "PWR_3V3": (0.4, 0.2, 0.6, 0.3),
    "RF_50": (0.38, 0.25, 0.6, 0.3),
}
NETCLASS_PATTERNS = [
    ("+3V3_RF", "PWR_3V3"), ("+3V3_SENS", "PWR_3V3"), ("Net-(U101-VCC)", "PWR_3V3"),
    ("Net-(AE101-FEED)", "RF_50"), ("Net-(D101-IO)", "RF_50"),
]
SENSORS = ("U301",)
RF_W = 0.38
SUPPLY_X, SUPPLY_W = 104.2, 0.5      # +3V3_RF column beside the E28, track width
FEED_X = 100.0


class RFObstacles(pr.Obstacles):
    """pio_route.Obstacles plus the In2.Cu copper (In2 carries signals on this board)."""
    def __init__(self, b):
        super().__init__(b)
        for t in b.GetTracks():
            if t.IsOnLayer(IN2):
                self.items.append((IN2, t.GetNetCode(), t.GetEffectiveShape(IN2), t.GetBoundingBox()))
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.IsOnLayer(IN2) and p.GetDrillSize().x == 0:
                    self.items.append((IN2, p.GetNetCode(), p.GetEffectiveShape(IN2), p.GetBoundingBox()))


pr.Obstacles = RFObstacles


def body_rect(fp, grow=0.3):
    """Courtyard-free body outline of a footprint (pads' bounding box + grow), as a polygon."""
    xs, ys = [], []
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        xs += [bb.GetLeft() / 1e6, bb.GetRight() / 1e6]
        ys += [bb.GetTop() / 1e6, bb.GetBottom() / 1e6]
    x0, y0, x1, y1 = min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow
    return pr.rect(x0, y0, x1, y1)


def inner_rect(fp, margin=0.12):
    """The floor between the pad rows: a rectangle around the package centre whose edges touch the inner ends
    of the pads (pads grown by `margin`). No track fits between a pad and the floor, and no pad lies inside
    (Freerouting drops keep-outs that enclose an SMD pad centre and gets stuck on keep-outs that overlap
    pads)."""
    pads = []
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        pads.append((bb.GetLeft() / 1e6 - margin, bb.GetTop() / 1e6 - margin,
                     bb.GetRight() / 1e6 + margin, bb.GetBottom() / 1e6 + margin))
    x0 = min(q[0] for q in pads) + margin
    y0 = min(q[1] for q in pads) + margin
    x1 = max(q[2] for q in pads) - margin
    y1 = max(q[3] for q in pads) - margin
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for _ in range(4):
        for a0, b0, a1, b1 in pads:
            if a0 >= x1 or a1 <= x0 or b0 >= y1 or b1 <= y0:
                continue
            pcx, pcy = (a0 + a1) / 2, (b0 + b1) / 2
            hx, hy = max(1e-6, (x1 - x0) / 2), max(1e-6, (y1 - y0) / 2)
            if abs(pcx - cx) / hx >= abs(pcy - cy) / hy:     # pad on the left / right side
                if pcx < cx:
                    x0 = max(x0, a1)
                else:
                    x1 = min(x1, a0)
            else:
                if pcy < cy:
                    y0 = max(y0, b1)
                else:
                    y1 = min(y1, b0)
    return pr.rect(x0, y0, x1, y1) if x1 - x0 > 0.2 and y1 - y0 > 0.2 else None


def sensor_keepouts(R):
    """Nothing under the MEMS sensors (TDK AN-000393, Bosch handling guides; Ben's review 2026-12-08):
    - F.Cu: no tracks on the floor between the pad rows (inner_rect);
    - In2.Cu: no tracks, no vias under the whole package (+0.3 mm);
    - B.Cu: no tracks under the whole package where no bottom pad sits there (bottom pads would make
      Freerouting drop the keep-out); In1 right below the sensors is solid GND in any case."""
    bot_pads = [p.GetPosition() for f in R.b.GetFootprints() if f.IsFlipped() for p in f.Pads()]
    for ref in SENSORS:
        fp = R.b.FindFootprintByReference(ref)
        poly = body_rect(fp, 0.3)
        x0, y0, x1, y1 = poly[0][0], poly[0][1], poly[2][0], poly[2][1]
        R.keepout([IN2], poly, "under " + ref, pours=False, tracks=True, vias=True)
        SENSOR_BOXES.append((x0, y0, x1, y1))
        inner = inner_rect(fp)
        if inner:
            R.keepout([F], inner, "floor of " + ref, pours=False, tracks=True, vias=True)
        if not any(x0 <= q.x / 1e6 <= x1 and y0 <= q.y / 1e6 <= y1 for q in bot_pads):
            R.keepout([B], poly, "below " + ref, pours=False, tracks=True, vias=True)
        else:
            print("note: bottom pads under %s, no B.Cu keep-out there" % ref)


def bottom_thermal(R):
    for fp in R.b.GetFootprints():
        if fp.IsFlipped():
            for p in fp.Pads():
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    # J602.11 (GND) sits between signal pads and their tracks: room for one spoke only -> solid (GH pad, fine
    # for an iron)
    # GND pads of the stack connectors sit between signal pads and their tracks: often room for one spoke
    # only -> solid (GH pads, fine for an iron)
    for ref in ("J401", "J402"):
        for p in R.b.FindFootprintByReference(ref).Pads():
            if p.GetNetname() == "GND":
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    # E28 pin 2 (GND) sits between the hand-routed +3V3_RF at pin 1 and the SPI pins: one spoke only -> solid
    for p in R.b.FindFootprintByReference("U201").Pads():
        if p.GetNumber() == "2":
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def rf_feed(R):  # noqa: C901
    """GNSS feed: AE101 pin -> B.Cu down to a via above R102 -> R102 -> RF node (D101 / C104 stubs) -> U101 RF_IN.
    Locked tracks, GND via fences on both sides (1.1 mm from the centre line, ~1.4 mm pitch)."""
    ax, ay = R.xy("AE101.1")
    r1x, r1y = R.xy("R102.1")
    r2x, r2y = R.xy("R102.2")
    ix, iy = R.xy("U101.11")
    assert abs(ax - FEED_X) < 0.01 and abs(r1x - FEED_X) < 0.01 and abs(ix - FEED_X) < 0.01, "feed not straight"
    vy = r1y - 1.15
    R.track("Net-(AE101-FEED)", B, [(ax, ay), (ax, vy)], RF_W)
    R.via("Net-(AE101-FEED)", ax, vy, VIA_SIG)
    R.track("Net-(AE101-FEED)", F, [(ax, vy), (r1x, r1y)], RF_W)
    R.track("Net-(D101-IO)", F, [(r2x, r2y), (ix, iy)], RF_W)
    dx, dy = R.xy("D101.1")
    cx_, cy_ = R.xy("C104.2")
    R.track("Net-(D101-IO)", F, [(FEED_X, dy), (dx, dy)], 0.25)
    R.track("Net-(D101-IO)", F, [(FEED_X, cy_), (cx_, cy_)], 0.25)
    fence = []
    y = ay + 2.1
    while y <= vy - 0.6:
        fence.append(y)
        y += 1.4
    fence += [r1y, dy + 1.1, iy - 2.7, iy - 1.5]   # dy + 1.1: pair below the RF node stubs (review 2026-12-09)
    n = 0
    for y in fence:
        for x in (FEED_X - 1.1, FEED_X + 1.1):
            R.via("GND", x, y, VIA_SIG)
            n += 1
    # In2 under the B.Cu feed: GND only (no tracks); vias of other nets kept out of the strip by the patch rule
    R.keepout([IN2], pr.rect(FEED_X - 2.2, ay - 2.4, FEED_X + 2.2, vy + 0.8), "In2 GND under the feed",
              pours=False, tracks=True)
    # B.Cu beside the feed (GCPW side grounds) and around the patch pin: no other tracks
    for x0, x1 in ((FEED_X - 2.2, FEED_X - 0.6), (FEED_X + 0.6, FEED_X + 2.2)):
        R.keepout([B], pr.rect(x0, ay - 2.4, x1, vy + 0.8), "B.Cu GCPW side", pours=False, tracks=True)
    R.keepout([B], pr.rect(FEED_X - 0.6, ay - 2.4, FEED_X + 0.6, ay - 1.4), "B.Cu above the patch pin",
              pours=False, tracks=True)
    # F.Cu around the feed via (between the patch and R102): no other tracks, so the top GND pour stays whole
    # around the layer change (Ben's review 2026-12-09: IRQ / RST ran past the via)
    R.keepout([F], pr.rect(FEED_X - 2.4, ay + 5.0, FEED_X + 2.4, vy - 0.55), "F.Cu clear above the feed via",
              pours=False, tracks=True)
    for x0, x1 in ((FEED_X - 2.4, FEED_X - 0.45), (FEED_X + 0.45, FEED_X + 2.4)):
        R.keepout([F], pr.rect(x0, vy - 0.55, x1, r1y + 0.9), "F.Cu clear beside the feed via", pours=False,
                  tracks=True)
    # D101 (0201): 0.18 mm pad gap, below the RF_50 class clearance
    for p in R.b.FindFootprintByReference("D101").Pads():
        p.SetLocalClearance(MM(0.15))
    return n


def rf_supply(R):
    """+3V3_RF (E28 TX bursts, ~130 mA): hand-routed and locked on the y > 100 side, away from the magnetometer
    (datasheet review 2026-12-09: the autorouter had run it along y 90.6, 13.6 mm from U301). J401.1/.2 -> down
    the harness column -> along y = sy (just below the fence vias beside R102) -> up x =
    SUPPLY_X beside the E28 -> E28 pin 1 from below. The small taps (U202, C203, C204, TP401) are left to the
    autorouter; the E28 decoupling caps sit at pin 1."""
    j1x, j1y = R.xy("J401.1")
    j2x, j2y = R.xy("J401.2")
    ex, ey = R.xy("U201.1")
    r1y = R.xy("R102.1")[1]
    sy = round(r1y + 0.3 + 0.2 + SUPPLY_W / 2 + 0.2, 2)        # 0.4 mm below the fence vias beside R102, clear of
                                                              # the J101 (U.FL) keep-out further down
    sx = SUPPLY_X
    R.track("+3V3_RF", B, [(j2x, j2y), (j1x, j1y), (j1x, sy), (sx, sy), (sx, ey + 2.2), (ex, ey + 2.2), (ex, ey)],
            SUPPLY_W)
    return sy


def rf_keepouts(R):
    # F.Cu under the patch: no tracks; no vias except in the feed strip (fence)
    fp = R.b.FindFootprintByReference("AE101")
    px, py = fp.GetPosition().x / 1e6, fp.GetPosition().y / 1e6
    x0, y0, x1, y1 = px - 9.0, py - 9.0, px + 9.0, py + 9.0
    R.keepout([F], pr.rect(x0, y0, x1, y1), "no tracks under the patch", pours=False, tracks=True)
    for poly, nm in ((pr.rect(x0, y0, FEED_X - 1.6, y1), "left"), (pr.rect(FEED_X + 1.6, y0, x1, y1), "right"),
                     (pr.rect(FEED_X - 1.6, y0, FEED_X + 1.6, py - 0.5), "top")):
        R.keepout([F, IN2, B], poly, "no vias under the patch " + nm, pours=False, vias=True)
    # MAX-M10S: F.Cu floor (between the pad rows) GND only
    inner = inner_rect(R.b.FindFootprintByReference("U101"), 0.3)
    R.keepout([F], inner, "floor of U101", pours=False, tracks=True)
    # E28 antenna half (module local y > 1 -> screen x > EX + 1): no copper on B.Cu
    e = R.b.FindFootprintByReference("U201")
    ex, ey = e.GetPosition().x / 1e6, e.GetPosition().y / 1e6
    R.keepout([B], pr.rect(ex + 1.0, ey - 7.5, ex + 13.25, ey + 7.5), "E28 antenna end", pours=True, tracks=True,
              vias=True)


def export_dsn(b, path):
    raw = path.replace(".dsn", "_kicad.dsn")
    assert pcbnew.ExportSpecctraDSN(b, raw), "DSN export failed"
    s = open(raw).read()
    s = s.replace("(layer In1.Cu\n      (type signal)", "(layer In1.Cu\n      (type power)")
    i = s.index("(boundary")
    depth, j = 0, i
    while True:
        depth += {"(": 1, ")": -1}.get(s[j], 0)
        j += 1
        if depth == 0:
            break
    pts = " ".join("%d %d" % (round(1000 * (CX + 34.75 * math.cos(2 * math.pi * k / 180))),
                              round(-1000 * (CY + 34.75 * math.sin(2 * math.pi * k / 180)))) for k in range(181))
    s = s[:i] + "(boundary\n      (path pcb 0 " + pts + "))" + s[j:]
    s = s.replace("(clearance 37.5 (type smd_smd))",
                  "(clearance 37.5 (type smd_smd))\n      (clearance 250 (type via_via))", 1)
    open(path, "w").write(s)


def pours(R):
    zs = {}
    for L in (F, IN2, B):
        zs[("GND", L)] = [R.zone("GND", L, pr.circle(R_BOARD - 0.5), priority=0, clearance=0.25, min_w=0.25,
                                 name="GND pour", remove_islands=False)]   # islands get a via first
    return zs


def stitching(R, zs):
    obst = pr.Obstacles(R.b)
    gnd = [(zs[("GND", F)][0], F), (zs[("GND", B)][0], B)]
    n = {"GND grid": pr.stitch(R, obst, "GND", gnd, (66, 66, 134, 134), 3.0, VIA_SIG)}
    ring = 0
    netcode = R.net("GND").GetNetCode()
    for i in range(72):
        a = 2 * math.pi * i / 72
        for rr in (33.6, 33.2):
            x, y = CX + rr * math.cos(a), CY + rr * math.sin(a)
            if all(pr.fill_contains(z, L, x, y, 0.35) for z, L in gnd) and obst.free(x, y, netcode, 0.3):
                obst.add_via(R.via("GND", x, y, VIA_SIG, locked=False))
                ring += 1
                break
    n["GND edge ring"] = ring
    return n


def island_vias(R, zs):
    """pio_route.island_vias for F.Cu, In2.Cu and B.Cu (every GND pour piece reaches the In1 plane)."""
    saved = {}
    for L in (IN2,):
        saved[L] = zs[("GND", L)]
    n = pr.island_vias(R, zs)                   # F.Cu + B.Cu
    zz = {("GND", F): zs[("GND", IN2)], ("GND", B): zs[("GND", IN2)]}
    # In2 pieces: reuse the same search with the In2 fill (a via joins In2 to In1 as well)
    b = R.b
    obst = pr.Obstacles(b)
    netcode = R.net("GND").GetNetCode()
    vias = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetCode() == netcode]
    polys = zz[("GND", F)][0].GetFilledPolysList(IN2)
    for i in range(polys.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(polys.Outline(i))
        for h in range(polys.HoleCount(i)):
            one.AddHole(polys.Hole(i, h))
        if any(one.Contains(v) for v in vias):
            continue
        bb = one.BBox()
        done = False
        y = bb.GetTop() / 1e6
        while y <= bb.GetBottom() / 1e6 and not done:
            x = bb.GetLeft() / 1e6
            while x <= bb.GetRight() / 1e6 and not done:
                ok = all(one.Contains(pr.V(x + 0.36 * math.cos(a * math.pi / 4), y + 0.36 * math.sin(a * math.pi / 4)))
                         for a in range(8)) and one.Contains(pr.V(x, y))
                if ok and math.hypot(x - CX, y - CY) < R_BOARD - 0.9 and obst.free(x, y, netcode, 0.3) and \
                        not in_sensor_keepout(R, x, y, 0.3):
                    v = R.via("GND", x, y, VIA_SIG, locked=False)
                    obst.add_via(v)
                    vias.append(v.GetPosition())
                    n += 1
                    done = True
                x += 0.2
            y += 0.2
    return n


SENSOR_BOXES = []        # (x0, y0, x1, y1) of the sensor keep-outs, filled by sensor_keepouts()


def in_sensor_box(x, y, r):
    return any(x0 - r <= x <= x1 + r and y0 - r <= y <= y1 + r for x0, y0, x1, y1 in SENSOR_BOXES)


def in_sensor_keepout(R, x, y, r):
    return in_sensor_box(x, y, r)


pr.in_bridge = in_sensor_box  # pio_route's via spot checks (stitch, island_vias) skip the sensor keep-outs


def dead_slivers(R, zs):
    n = pr.dead_slivers(R, zs)
    zz = {("GND", F): zs[("GND", IN2)], ("GND", B): zs[("GND", IN2)]}
    # In2: same test on its own layer
    b = R.b
    gnd = R.net("GND").GetNetCode()
    vias = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetCode() == gnd]
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == gnd and p.IsOnLayer(IN2)]
    polys = zz[("GND", F)][0].GetFilledPolysList(IN2)
    for i in range(polys.OutlineCount()):
        o = polys.Outline(i)
        if any(o.PointInside(v) for v in vias) or any(o.PointInside(p.GetPosition()) for p in pads):
            continue
        bb = o.BBox()
        R.keepout([IN2], pr.rect(bb.GetLeft() / 1e6 - 0.05, bb.GetTop() / 1e6 - 0.05, bb.GetRight() / 1e6 + 0.05,
                                 bb.GetBottom() / 1e6 + 0.05), "dead GND sliver In2 %d" % (n + 1), pours=True)
        n += 1
    return n


def hole_spacing(b, min_gap=0.5):
    """Stitching / island vias (unlocked GND, added after the SES import) closer than the 0.5 mm hole-to-hole
    rule to any other via go; the other via joins the same pours."""
    gnd = b.FindNet("GND").GetNetCode()
    vias = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
    mine = [v for v in vias if v.GetNetCode() == gnd and not v.IsLocked()]
    dead = set()
    for v in mine:
        for w in vias:
            if w is v or id(w) in dead:
                continue
            d = (v.GetPosition() - w.GetPosition()).EuclideanNorm() / 1e6
            if d - v.GetDrillValue() / 2e6 - w.GetDrillValue() / 2e6 < min_gap:
                dead.add(id(v))
                break
    n = 0
    for v in mine:
        if id(v) in dead:
            b.Delete(v)
            n += 1
    return n


def main():
    os.makedirs(OUT, exist_ok=True)
    pcbgen.netclasses(PCB.replace(".kicad_pcb", ".kicad_pro"), NETCLASSES, NETCLASS_PATTERNS,
                      track_widths=(0.15, 0.2, 0.3, 0.4, 0.5), vias=((0.6, 0.3),))
    b = pcbnew.LoadBoard(PCB)
    pr.clear(b)
    R = pr.Router(b)
    R.zone("GND", IN1, pr.circle(R_BOARD - 0.5), priority=0, name="GND plane", thermal="thermal")
    print("feed fence vias:", rf_feed(R))
    print("+3V3_RF hand route at y", rf_supply(R))
    rf_keepouts(R)
    sensor_keepouts(R)
    bottom_thermal(R)
    prep = os.path.join(OUT, "prep.kicad_pcb")
    pcbnew.SaveBoard(prep, b)
    dsn = os.path.join(OUT, "rf.dsn")
    ses = os.path.join(OUT, "rf.ses")
    export_dsn(b, dsn)
    if "--no-autoroute" in sys.argv:
        pcbnew.SaveBoard(PCB, b)
        return
    passes = int(sys.argv[sys.argv.index("--passes") + 1]) if "--passes" in sys.argv else 40
    pr.freeroute(dsn, ses, passes)
    b = pcbnew.LoadBoard(prep)
    assert pcbnew.ImportSpecctraSES(b, ses), "SES import failed"
    R = pr.Router(b)
    for z in list(b.Zones()):            # via keep-outs under the patch were for Freerouting only: GND stitching
        if z.GetIsRuleArea() and z.GetZoneName().startswith("no vias under the patch"):   # may go there
            b.Remove(z)
    SENSOR_BOXES.clear()
    for ref in SENSORS:
        poly = body_rect(b.FindFootprintByReference(ref), 0.3)
        SENSOR_BOXES.append((poly[0][0], poly[0][1], poly[2][0], poly[2][1]))
    pr.cleanup(b)
    zs = pours(R)
    pr.fill(b)
    n = stitching(R, zs)
    pr.fill(b)
    n["GND island vias"] = island_vias(R, zs)
    n["stitching vias dropped (hole to hole)"] = hole_spacing(b)
    for (net, L), zl in zs.items():          # pieces that still have no via (too small for one) go away
        for z in zl:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    pr.fill(b)
    n["dead GND slivers blocked"] = dead_slivers(R, zs)
    if n["dead GND slivers blocked"]:
        pr.fill(b)
    total = 0
    for _ in range(3):
        k = pr.covered_tracks(b)
        total += k
        pr.fill(b)
        if not k:
            break
    r, k = pr.prune_tracks(b)
    r += pr.drop_dangling(b)
    k = hole_spacing(b)                     # once more on the final via set
    if k:
        n["stitching vias dropped (hole to hole)"] += k
        pr.fill(b)
        b.BuildConnectivity()
        assert b.GetConnectivity().GetUnconnectedCount(False) == 0, "via removal broke a connection"
    n["tracks covered by a pour, removed"] = total + r
    print("mostly-covered tracks: %d removed, %d kept (needed for the connection)" % (r, k))
    kept = []
    left = pr.covered_tracks(b, report=kept)
    print("COVERED-TRACK CHECK: %d track(s) fully inside a same-net pour" % left)
    if left:
        raise SystemExit("covered-track check failed")
    print("tracks kept that are partly (>= 50 %%) in a pour: %d" % len(kept))
    for line in kept:
        print("   ", line)
    print("stitching vias:", n)
    pcbnew.SaveBoard(PCB, b)
    b = pcbnew.LoadBoard(PCB)
    nfix = 0
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA" and t.GetDrill() >= MM(0.4) and t.GetWidth(F) < MM(0.8):
            t.SetDrill(MM(0.3))
            nfix += 1
    print("vias 0.6 / 0.4 -> 0.6 / 0.3:", nfix)
    pcbnew.SaveBoard(PCB, b)


if __name__ == "__main__":
    main()
