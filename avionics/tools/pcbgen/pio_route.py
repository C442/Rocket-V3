"""Routing for the Power/IO board (run with KiCad 9 python after pio_place.py).

Stages (all in one run, the board is re-created from the placed state every time):
  1. clear old copper (tracks, vias, zones)
  2. inner planes: In1.Cu solid GND, In2.Cu solid VBAT_PROT
  3. hand routes: eFuse necks, VBAT_IN / VBAT_EFUSE path, shunt Kelvin sense, buck switch nodes and
     input / output rails, high-current vias  (fixed, Freerouting routes around them)
  4. Freerouting 2.6.0 for everything else (signals only on F.Cu / B.Cu; the inner planes are power layers)
  5. copper pours on F.Cu / B.Cu: power islands first (priority), GND everywhere else; via stitching
  6. fill zones, save
Usage: python pio_route.py [--no-autoroute]
"""
import math
import os
import re
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
AV = os.path.normpath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(AV, "power_io", "power_io.kicad_pcb")
OUT = os.path.join(AV, "power_io", "output", "routing")
TOOLS = os.path.normpath(os.path.join(AV, "..", "tools"))
JAVA = os.path.join(TOOLS, "jre", "j25", "jdk-25.0.5.1+2-jre", "bin", "java.exe")
FREEROUTING = os.path.join(TOOLS, "freerouting", "freerouting-2.6.0.jar")

MM = pcbnew.FromMM
F, B, IN1, IN2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
CX, CY, R_BOARD = 100.0, 100.0, 35.0

VIA_SIG = (0.6, 0.3)
VIA_PWR = (0.8, 0.4)
FID_KEEPOUT = 1.3        # fiducial: 1 mm pad, 0.6 mm local clearance, + margin


def V(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


class Router:
    def __init__(self, board):
        self.b = board
        self.nets = {n.GetNetname(): n for n in board.GetNetsByName().values()}

    def net(self, name):
        n = self.b.FindNet(name)
        assert n is not None, "no net " + name
        return n

    def pad(self, ref):
        r, num = ref.split(".")
        fp = self.b.FindFootprintByReference(r)
        best = None
        for p in fp.Pads():
            if p.GetNumber() == num:
                if best is None or p.GetSize().x * p.GetSize().y > best.GetSize().x * best.GetSize().y:
                    best = p
        assert best is not None, ref
        return best

    def xy(self, ref):
        p = self.pad(ref).GetPosition()
        return p.x / 1e6, p.y / 1e6

    def track(self, net, layer, pts, w, locked=True):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(V(x0, y0))
            t.SetEnd(V(x1, y1))
            t.SetWidth(MM(w))
            t.SetLayer(layer)
            t.SetNet(self.net(net))
            t.SetLocked(locked)
            self.b.Add(t)

    def via(self, net, x, y, size=VIA_PWR, locked=True):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(V(x, y))
        v.SetWidth(MM(size[0]))
        v.SetDrill(MM(size[1]))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(F, B)
        v.SetNet(self.net(net))
        v.SetLocked(locked)
        self.b.Add(v)
        return v

    def via_ok(self, net, x, y, r=0.3):
        """A hand via spot clear of other copper on F.Cu / B.Cu, holes and the B.Cu bridge keep-outs."""
        if not hasattr(self, "obst"):
            self.obst = Obstacles(self.b)
        if in_bridge(x, y, r) or in_field(x, y, r + 0.1, net):
            return False
        return self.obst.free(x, y, self.net(net).GetNetCode(), r)

    def zone(self, net, layer, poly, priority=0, clearance=0.2, min_w=0.2, thermal="smd_solid",
             name=None, remove_islands=True):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        if net:
            z.SetNet(self.net(net))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(MM(x), MM(y))
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(MM(clearance))
        z.SetMinThickness(MM(min_w))
        z.SetThermalReliefGap(MM(0.3))
        z.SetThermalReliefSpokeWidth(MM(1.0))    # XT30 (only THT pad in a pour): 4 x 1 mm spokes
        z.SetPadConnection({"smd_solid": pcbnew.ZONE_CONNECTION_THT_THERMAL,
                            "thermal": pcbnew.ZONE_CONNECTION_THERMAL,
                            "solid": pcbnew.ZONE_CONNECTION_FULL}[thermal])
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS if remove_islands
                               else pcbnew.ISLAND_REMOVAL_MODE_NEVER)
        if name:
            z.SetZoneName(name)
        self.b.Add(z)
        return z

    def keepout(self, layers, poly, name, pours=True, tracks=False, vias=False):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        z.SetDoNotAllowCopperPour(pours)
        z.SetDoNotAllowTracks(tracks)
        z.SetDoNotAllowVias(vias)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(MM(x), MM(y))
        z.SetZoneName(name)
        self.b.Add(z)


def circle(r, n=96, cx=CX, cy=CY):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def clear(b):
    for t in list(b.GetTracks()):
        b.Delete(t)
    for z in [b.GetArea(i) for i in range(b.GetAreaCount())]:
        b.Delete(z)


# ------------------------------------------------------------------ stage 2: inner planes
def fiducial_keepouts(R):
    for fp in R.b.GetFootprints():
        if fp.GetReference().startswith("FID"):
            p = fp.GetPosition()
            L = B if fp.IsFlipped() else F
            R.keepout([L], circle(FID_KEEPOUT, 24, p.x / 1e6, p.y / 1e6), "fiducial " + fp.GetReference(),
                      pours=False, tracks=True, vias=True)


def ep_solid(R):
    """Thermal-via pads inside exposed pads connect solid to the GND pours (no thermal spokes)."""
    for ref in ("U201", "U301", "U302"):
        for p in R.b.FindFootprintByReference(ref).Pads():
            if p.GetNetname() == "GND":
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def bottom_thermal(R):
    """Bottom side = hand-soldered parts (connectors, PTCs, TVS, jumpers): every pad joins a pour through
    thermal spokes, so a soldering iron can bring the pad up to temperature."""
    for fp in R.b.GetFootprints():
        if fp.IsFlipped():
            for p in fp.Pads():
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    # J501.3 (CAN GND): its neighbours and a track leave room for one spoke only -> solid (small GH pad, fine
    # for an iron)
    R.pad("J501.3").SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def planes(R):
    R.zone("GND", IN1, circle(R_BOARD - 0.5), priority=0, name="GND plane", thermal="thermal")
    R.zone("VBAT_PROT", IN2, circle(R_BOARD - 0.5), priority=0, name="VBAT_PROT plane", thermal="thermal")


# ------------------------------------------------------------------ stage 3: hand routes
# Signal tracks that cross the B.Cu servo rail pour (servo PWM to the rim ESD arrays, EN / PG to the bucks) can cut
# it in pieces and leave a fuse on a thin track. A strip through the four fuse inputs stays free of B.Cu tracks and
# vias, so the pour always joins all four fuses there; signals hop over it on F.Cu.
def _bridge(y0, y1, notch_y, xs=(90.94, 109.06), w=0.3):
    """Band y0..y1 (x 89..111) with a slot from the y0 edge to each fuse pin centre: Freerouting drops any
    keep-out that encloses an SMD pin centre, so the centres must lie outside the polygon."""
    pts = [(89.0, y0)]
    for x in xs:
        pts += [(x - w, y0), (x - w, notch_y), (x + w, notch_y), (x + w, y0)]
    return pts + [(111.0, y0), (111.0, y1), (89.0, y1)]


SERVO_BRIDGES = (_bridge(80.3, 83.0, 81.95), _bridge(119.7, 117.0, 118.05))


def in_bridge(x, y, r):
    """(x, y) with radius r touches a B.Cu bridge keep-out (bounding boxes, 0.1 mm margin)."""
    for band in SERVO_BRIDGES:
        xs, ys = [p[0] for p in band], [p[1] for p in band]
        if min(xs) - r - 0.1 <= x <= max(xs) + r + 0.1 and min(ys) - r - 0.1 <= y <= max(ys) + r + 0.1:
            return True
    return False


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# Current vias between a pour and the plane / the other outer layer: (net, keep-out layers, keep-out polygon, vias)
POWER_VIAS = [
    # servo outputs: F.Cu pour (output caps, L.2, rail TVS) -> B.Cu fuse pour, 10 x 0.8 mm each
    ("SERVO_A", [F], [(86.4, 78.35), (92.6, 78.35), (92.6, 79.75), (87.65, 79.75), (87.65, 81.55), (92.6, 81.55),
                      (92.6, 85.3), (86.4, 85.3)],
     [(x, y) for y in (83.7, 84.8) for x in (87.2, 88.3, 89.4, 90.5, 91.6)]),
    ("SERVO_B", [F], [(86.4, 113.95), (92.6, 113.95), (92.6, 116.6), (87.65, 116.6), (87.65, 118.25),
                      (92.6, 118.25), (92.6, 119.8), (86.4, 119.8)],
     [(x, y) for y in (114.4, 115.4) for x in (87.2, 88.3, 89.4, 90.5, 91.6)]),
    # shunt -> In2 VBAT_PROT plane: the whole battery current, 9 x 0.8 mm
    ("VBAT_PROT", [F], rect(89.2, 93.0, 92.3, 96.0), [(x, y) for y in (93.5, 94.5, 95.5) for x in (89.7, 90.7, 91.7)]),
    # buck inputs and logic buck input <- In2 plane
    ("VBAT_PROT", [F], rect(105.0, 78.45, 108.1, 79.55), [(105.5, 79.0), (106.5, 79.0), (107.5, 79.0)]),
    ("VBAT_PROT", [F], rect(105.4, 122.45, 108.4, 123.55), [(105.9, 123.0), (106.9, 123.0), (107.9, 123.0)]),
    ("VBAT_PROT", [F], rect(89.5, 100.25, 91.8, 101.25), [(90.1, 100.75), (91.2, 100.75)]),
    # launch pad supply: B.Cu pour at J102 / D102 -> F.Cu pour at C105
    ("/power_input/PAD_V_IN", [F, B], rect(76.7, 106.8, 78.6, 108.7),
     [(77.2, 107.3), (78.1, 107.3), (77.2, 108.2), (78.1, 108.2)]),
]


def _in_poly(poly, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def in_field(x, y, r, net=None):
    """(x, y) with radius r touches a current-via field keep-out of another net (tracks are not allowed there)."""
    for fnet, _, poly, _ in POWER_VIAS:
        if fnet == net:
            continue
        for a in range(8):
            if _in_poly(poly, x + r * math.cos(a * math.pi / 4), y + r * math.sin(a * math.pi / 4)):
                return True
        if _in_poly(poly, x, y):
            return True
    return False


def seg_in_field(p0, p1, half_w, net=None):
    n = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 0.1))
    return any(in_field(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n, half_w, net)
               for i in range(n + 1))


def buck_routes(R, u, n):
    """TPS62130 servo buck (U301 / U302, both at 0 deg) after the layout example of SLVSAG7F fig. 11-1:
    SW pins 1-3 straight to L.1, PVIN pins 10-12 to the 100 nF input cap C3n3 (its GND pad faces the PGND pins
    15/16), VOS (pin 14) as a separate thin line over the top of the inductor to the first output cap,
    away from the switch node. Coordinates relative to the IC centre (block B is a translated copy)."""
    p = R.b.FindFootprintByReference(u).GetPosition()
    ux, uy = p.x / 1e6, p.y / 1e6
    sw, rail = "Net-(L30%d-Pad1)" % n, ("SERVO_A" if n == 1 else "SERVO_B")
    lx = R.xy("L30%d.1" % n)[0]
    for dy in (-0.75, -0.25, 0.25):                            # SW pins 1-3 -> L.1
        R.track(sw, F, [(ux - 1.46, uy + dy), (lx, uy + dy)], 0.25)
    R.track("VBAT_PROT", F, [(ux + 1.46, uy - 0.75), (ux + 1.46, uy + 0.25)], 0.25)   # PVIN pins 10-12
    cx, cy = R.xy("C3%d3.1" % (n - 1 if n == 1 else 1))
    R.track("VBAT_PROT", F, [(ux + 1.46, uy + 0.08), (cx, uy + 0.08)], 0.3)          # -> C3x3.1 (100 nF)
    # VOS: up 0.7 mm past the pin, left above L.1 / L.2, down in the gap between L.2 and the first output cap
    ox, oy = R.xy("C3%d5.1" % (0 if n == 1 else 1))
    gx = (R.pad("C3%d5.1" % (0 if n == 1 else 1)).GetBoundingBox().GetRight() / 1e6 +
          R.pad("L30%d.2" % n).GetBoundingBox().GetLeft() / 1e6) / 2
    top = uy - 2.6
    R.track(rail, F, [(ux + 0.25, uy - 1.6), (ux + 0.25, top), (gx, top), (gx, oy), (ox, oy)], 0.2)
    # GND pads of the input and output caps (and the rail TVS): up to two vias each into the In1 plane, on the
    # side away from the rail, at the first spot clear of the B.Cu parts underneath (fuses, connectors)
    R.obst = Obstacles(R.b)
    caps = ["C3%d%s" % (0 if n == 1 else 1, k) for k in ("1", "2", "3", "5", "6", "7")]
    for ref in caps + ["D40%d" % n]:
        g = R.pad(ref + ".2").GetBoundingBox()
        gx0, gx1 = g.GetLeft() / 1e6, g.GetRight() / 1e6
        gy0, gy1 = g.GetTop() / 1e6, g.GetBottom() / 1e6
        cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
        up = R.xy(ref + ".1")[1] > cy if ref.startswith("C") else n == 2
        cands = []
        for dd in (0.55, 0.75, 0.95, 1.2):
            vy = gy0 - dd if up else gy1 + dd
            cands += [(cx - 0.4, vy), (cx + 0.4, vy), (cx, vy), (cx - 0.8, vy), (cx + 0.8, vy)]
        cands += [(gx0 - 0.6, cy), (gx1 + 0.6, cy)]
        placed = 0
        for x, y in cands:
            if placed == (1 if gx1 - gx0 < 1.0 else 2):
                break
            ax = min(max(x, gx0 + 0.2), gx1 - 0.2)
            ay = min(max(y, gy0 + 0.2), gy1 - 0.2)
            if R.via_ok("GND", x, y) and not seg_in_field((ax, ay), (x, y), 0.25, "GND"):
                R.track("GND", F, [(ax, ay), (x, y)], 0.4)
                R.obst.add_via(R.via("GND", x, y, VIA_SIG))
                placed += 1


def efuse_routes(R, u, vin, vout, n_out_vias):
    """TPS259470 (SLVSFC9C sec. 8.4): IN bar (pad 5) leaves at its top end into the input-cap pour, OUT bar
    (pad 6) at its bottom end; each 0.3 mm bar keeps bar width while it passes the neighbouring pins."""
    x5, _ = R.xy(u + ".5")
    x6, _ = R.xy(u + ".6")
    bb = R.pad(u + ".5").GetBoundingBox()
    top, bot = bb.GetTop() / 1e6, bb.GetBottom() / 1e6
    R.track(vin, F, [(x5, top + 0.2), (x5, top - 0.55)], 0.3)
    R.track(vout, F, [(x6, bot - 0.2), (x6, bot + 0.55)], 0.3)
    R.track(vout, F, [(x6, bot + 0.45), (x6, bot + 0.9)], 0.5)
    # GND pin 8 between pins 7 and 9: short stub to a via (In1 GND) in the gap to the right column
    gx, gy = R.xy(u + ".8")
    R.track("GND", F, [(gx, gy), (gx + 0.75, gy)], 0.2)
    R.via("GND", gx + 0.75, gy, VIA_SIG)


def hand_routes(R):
    for i, r in enumerate(SERVO_BRIDGES):
        R.keepout([B], r, "servo pour bridge %d" % (i + 1), pours=False, tracks=True, vias=True)
    efuse_routes(R, "U101", "/power_input/VBAT_IN", "/power_input/VBAT_EFUSE", 0)
    efuse_routes(R, "U102", "/power_input/PAD_V_IN", "VBAT_PROT", 0)
    # BATT eFuse OUT -> shunt R101.1: 1.0 mm along under the right-hand R/C column, into the pour
    x6 = R.xy("U101.6")[0]
    y0 = R.pad("U101.6").GetBoundingBox().GetBottom() / 1e6 + 0.9
    rx = R.xy("R101.1")[0] - 0.4
    R.track("/power_input/VBAT_EFUSE", F, [(x6, y0), (x6 + 0.45, y0 + 0.45), (rx - 0.7, y0 + 0.45),
                                          (rx, y0 - 0.25), (rx, 89.5)], 1.0)
    # PAD eFuse OUT -> VBAT_PROT island below the eFuse (In2 vias in the pour)
    x6 = R.xy("U102.6")[0]
    y0 = R.pad("U102.6").GetBoundingBox().GetBottom() / 1e6 + 0.9
    R.track("VBAT_PROT", F, [(x6, y0), (x6, y0 + 0.6)], 0.8)

    # --- shunt Kelvin sense (INA228 SLYS021A sec. 10: 4-wire to the shunt). Both sense lines start at the
    #     inner edges of the shunt pads, drop through two vias in the gap under the shunt body and run as a
    #     pair on B.Cu (no current) to the IN+ / IN- pins on the far side of U103.
    e, p = "/power_input/VBAT_EFUSE", "VBAT_PROT"
    a = R.pad("R101.1").GetBoundingBox().GetRight() / 1e6      # 88.85
    c = R.pad("R101.2").GetBoundingBox().GetLeft() / 1e6       # 90.65
    ry = R.xy("R101.1")[1]
    ve = (a + 0.55, ry - 0.5)
    vp = (c - 0.55, ry + 0.5)
    R.track(e, F, [(a, ve[1]), ve], 0.25)
    R.track(p, F, [(c, vp[1]), vp], 0.25)
    R.via(e, *ve, VIA_SIG)
    R.via(p, *vp, VIA_SIG)
    ix, iy = R.xy("U103.10")                 # IN+
    nx, ny = R.xy("U103.9")                  # IN-
    pr = R.pad("U103.10").GetBoundingBox().GetRight() / 1e6
    v_in = (pr + 0.58, iy - 0.35)
    v_im = (pr + 0.68, ny + 0.15)
    R.track(e, B, [ve, (pr - 0.75, ve[1]), v_in], 0.2)
    R.track(p, B, [vp, (pr - 0.15, vp[1]), v_im], 0.2)
    R.via(e, *v_in, VIA_SIG)
    R.via(p, *v_im, VIA_SIG)
    R.track(e, F, [v_in, (pr + 0.13, iy), (pr - 0.3, iy)], 0.2)
    R.track(p, F, [v_im, (pr + 0.33, ny), (pr - 0.3, ny)], 0.2)
    # R106.1 (PAD_V_IN divider top) sits just below the PAD_V_IN via field: drop to the B.Cu PAD_V_IN pour
    rx, ry = R.xy("R106.1")
    R.track("/power_input/PAD_V_IN", F, [(rx, ry), (rx - 0.85, ry)], 0.3)
    R.via("/power_input/PAD_V_IN", rx - 0.85, ry, VIA_SIG)    # lands in D102.1 (same net) on B.Cu
    # VBUS (U103.8) senses the bus voltage on the IN+ side: short F.Cu loop around the IN- via to v_in
    bx, by = R.xy("U103.8")
    R.track(e, F, [(bx, by), (pr + 0.1, by), (pr + 0.4, by + 0.45), (pr + 1.4, by + 0.45),
                   (pr + 1.4, v_in[1]), v_in], 0.2)
    # C109.2 (GND) sits between the EFUSE and PROT pours: own via below it
    g = R.pad("C109.2").GetBoundingBox()
    gx, gy = (g.GetLeft() + g.GetRight()) / 2e6, g.GetBottom() / 1e6 + 0.55
    R.track("GND", F, [(gx, gy - 0.6), (gx, gy)], 0.4)
    R.via("GND", gx, gy, VIA_SIG)

    # --- current vias placed before Freerouting (it routes around them), each with a track keep-out so no
    #     signal can cut the pour between the pads and the vias
    for net, layers, keep, pts in POWER_VIAS:
        R.keepout(layers, keep, "%s via field" % net.split("/")[-1], pours=False, tracks=True, vias=False)
        for x, y in pts:
            R.via(net, x, y)

    # --- servo bucks
    buck_routes(R, "U301", 1)
    buck_routes(R, "U302", 2)
    # FB divider top (R3x5.1) to L.2 / the output caps, as its own thin line
    for r5, l2, sg in (("R305", "L301", 1), ("R315", "L302", -1)):
        x, y = R.xy(r5 + ".1")
        lx, ly = R.xy(l2 + ".2")
        ly_end = R.pad(l2 + ".2").GetBoundingBox().GetBottom() / 1e6 - 0.2
        R.track("SERVO_A" if sg > 0 else "SERVO_B", F, [(x, y), (lx + 1.0, y), (lx, y - 1.0), (lx, ly_end)], 0.25)


    # --- logic buck U201 (TPS62163, SLVSAM2E sec. 11): SW pin 7 -> L201.1, VIN pins 2/3 joined at the pad
    #     ends, VOS (pin 6) leaves down past GND pin 5 and runs under the output row to C203.1, not past SW
    sx, sy = R.xy("U201.7")
    R.track("Net-(U201-SW)", F, [(sx, sy), (R.xy("L201.1")[0], sy)], 0.3)
    v2, v3 = R.xy("U201.2"), R.xy("U201.3")
    R.track("VBAT_PROT", F, [(v2[0] - 0.15, v2[1]), (v3[0] - 0.15, v3[1])], 0.25)
    ox, oy = R.xy("U201.6")
    pr = R.pad("U201.6").GetBoundingBox().GetRight() / 1e6
    lx0 = R.pad("L201.1").GetBoundingBox().GetLeft() / 1e6
    cx, _ = R.xy("C203.1")
    cb = R.pad("C203.1").GetBoundingBox().GetBottom() / 1e6
    lb = R.pad("L201.1").GetBoundingBox().GetBottom() / 1e6
    gx = (pr + lx0) / 2 + 0.05
    R.track("+5V_LOGIC", F, [(ox, oy), (gx - 0.25, oy), (gx, oy + 0.25), (gx, lb + 0.75), (cx, lb + 0.75),
                             (cx, cb - 0.3)], 0.2)


# ------------------------------------------------------------------ stage 4: Freerouting round trip
def export_dsn(b, path):
    """Export, then mark the inner layers as power planes (no signal routing there) and set the widths
    Freerouting uses for the remaining power connections (the pours carry the current, see stage 5)."""
    raw = path.replace(".dsn", "_kicad.dsn")
    assert pcbnew.ExportSpecctraDSN(b, raw), "DSN export failed"
    s = open(raw).read()
    for L in ("In1.Cu", "In2.Cu"):
        s = s.replace("(layer %s\n      (type signal)" % L, "(layer %s\n      (type power)" % L)
    for cls, w in (("PWR_HI", 500), ("PWR_LOGIC", 400), ("SERVO_CH", 800)):
        i = s.index("(class " + cls + " ")
        j = s.index("(width", i)
        k = s.index(")", j)
        s = s[:j] + "(width %d" % w + s[k:]
    # SERVO_A / SERVO_B: the rail current runs in the pours and via fields; what Freerouting still has to
    # connect is the status LED feed and the test point, so give them their own class at 0.3 mm
    s = s.replace('"Net-(L302-Pad1)" SERVO_A SERVO_B VBAT_PROT', '"Net-(L302-Pad1)" VBAT_PROT', 1)
    k = s.index("    (class PWR_HI ")
    s = s[:k] + ("    (class SERVO_RAIL SERVO_A SERVO_B\n      (circuit\n        (use_via \"Via[0-3]_800:400_um\")\n"
                 "      )\n      (rule\n        (width 300)\n        (clearance 200)\n      )\n    )\n") + s[k:]
    i = s.index("(boundary")
    depth, j = 0, i
    while True:                                   # end of the balanced (boundary ...) expression
        depth += {"(": 1, ")": -1}.get(s[j], 0)
        j += 1
        if depth == 0:
            break
    pts = " ".join("%d %d" % (round(1000 * (CX + 34.75 * math.cos(2 * math.pi * k / 180))),
                              round(-1000 * (CY + 34.75 * math.sin(2 * math.pi * k / 180)))) for k in range(181))
    s = s[:i] + "(boundary\n      (path pcb 0 " + pts + "))" + s[j:]
    # via to via: 0.25 mm copper gap -> >= 0.5 mm hole to hole (board rule)
    s = s.replace("(clearance 37.5 (type smd_smd))",
                  "(clearance 37.5 (type smd_smd))\n      (clearance 250 (type via_via))", 1)
    open(path, "w").write(s)


def freeroute(dsn, ses, passes=40):
    import hashlib
    h = hashlib.sha256(open(dsn, "rb").read()).hexdigest()
    stamp = ses + ".src"
    if os.path.exists(ses) and os.path.exists(stamp) and open(stamp).read() == h:
        print("freerouting: DSN unchanged, reusing", os.path.basename(ses))
        return
    if os.environ.get("FR_EXTERNAL"):            # cloud: Freerouting runs outside the KiCad chroot
        raise SystemExit("NEED_FREEROUTE " + dsn)
    log = open(os.path.join(OUT, "freerouting.log"), "w")
    subprocess.run([JAVA, "-jar", FREEROUTING, "-de", dsn, "-do", ses, "-mp", str(passes), "-l", "en",
                    "--gui.enabled=false"], stdout=log, stderr=subprocess.STDOUT, check=True, timeout=3600)
    open(stamp, "w").write(h)


# ------------------------------------------------------------------ stage 5: pours and stitching
class Obstacles:
    """Copper of all nets on F.Cu / B.Cu plus holes, for via spot checks."""
    def __init__(self, b):
        self.items = []          # (layer, netcode, shape, bbox)
        self.circles = []        # (x, y, r, clearance or None = hole clearance): via holes, fiducial keep-outs
        for fp in b.GetFootprints():
            for p in fp.Pads():
                smd = p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
                for L in (F, B):
                    if p.IsOnLayer(L):          # no stitching via in an SMD pad of any net (solder wicking)
                        self.items.append((L, -2 if smd else p.GetNetCode(), p.GetEffectiveShape(L),
                                           p.GetBoundingBox()))
                if p.GetDrillSize().x > 0:
                    self.items.append((None, -1, p.GetEffectiveHoleShape(), p.GetBoundingBox()))
        for t in b.GetTracks():
            for L in (F, B):
                if t.IsOnLayer(L):
                    self.items.append((L, t.GetNetCode(), t.GetEffectiveShape(L), t.GetBoundingBox()))
            if t.GetClass() == "PCB_VIA":
                self._hole(t)
        for fp in b.GetFootprints():
            if fp.GetReference().startswith("FID"):
                p = fp.GetPosition()
                self.circles.append((p.x / 1e6, p.y / 1e6, FID_KEEPOUT, 0.0))

    def _hole(self, v):
        p = v.GetPosition()
        self.circles.append((p.x / 1e6, p.y / 1e6, v.GetDrill() / 2e6, None))

    def add_via(self, v):
        for L in (F, B):
            self.items.append((L, v.GetNetCode(), v.GetEffectiveShape(L), v.GetBoundingBox()))
        self._hole(v)

    def free(self, x, y, netcode, r, clr=0.25, hole_clr=0.45):
        for cx, cy, cr, cc in self.circles:
            if math.hypot(cx - x, cy - y) < cr + r + (hole_clr if cc is None else cc):
                return False
        c = pcbnew.SHAPE_CIRCLE(V(x, y), MM(r))
        box = pcbnew.BOX2I(V(x - r - 1, y - r - 1), pcbnew.VECTOR2I(MM(2 * r + 2), MM(2 * r + 2)))
        for L, nc, sh, bb in self.items:
            if not bb.Intersects(box):
                continue
            if L is None:
                if sh.Collide(c, MM(hole_clr)):
                    return False
            elif nc != netcode and sh.Collide(c, MM(clr)):
                return False
        return True


def fill_contains(z, layer, x, y, r):
    polys = z.GetFilledPolysList(layer)
    for a in range(8):
        px = x + r * math.cos(a * math.pi / 4)
        py = y + r * math.sin(a * math.pi / 4)
        if not polys.Contains(V(px, py)):
            return False
    return polys.Contains(V(x, y))


def stitch(R, obst, net, need, region, step, size=VIA_PWR, maxn=999, offset=(0.0, 0.0)):
    """Vias of `net` on a grid inside `region` (x0, y0, x1, y1) where every zone in `need` has fill
    around the via, and nothing of another net is near. Returns the number placed."""
    x0, y0, x1, y1 = region
    netcode = R.net(net).GetNetCode()
    n = 0
    y = y0 + offset[1]
    while y <= y1 and n < maxn:
        x = x0 + offset[0]
        while x <= x1 and n < maxn:
            if math.hypot(x - CX, y - CY) < R_BOARD - 0.9 and \
               all(fill_contains(z, L, x, y, size[0] / 2 + 0.05) for z, L in need) and \
               not in_bridge(x, y, size[0] / 2) and obst.free(x, y, netcode, size[0] / 2):
                v = R.via(net, x, y, size, locked=False)
                obst.add_via(v)
                n += 1
            x += step
        y += step
    return n


# power islands on the outer layers: (net, layer, polygon); filled before GND, knocked out around other nets
POWER_POURS = [
    # battery: XT30 (THT) -> C101 / C102 at the eFuse IN bar, on F.Cu and B.Cu (the battery current)
    ("/power_input/VBAT_IN", F, [(68.3, 98.3), (71.8, 98.3), (71.8, 94.9), (76.9, 89.5), (78.45, 89.5),
                                 (78.45, 90.5), (79.35, 90.5), (79.35, 89.5), (82.4, 89.5), (82.4, 87.2),
                                 (74.6, 87.2), (68.3, 93.5)]),
    ("/power_input/VBAT_IN", B, [(67.8, 98.3), (76.7, 98.3), (76.7, 90.5), (82.4, 90.5), (82.4, 87.2),
                                 (74.6, 87.2), (67.8, 94.0)]),
    # eFuse OUT -> shunt R101.1 (the Kelvin gap between the shunt pads stays free)
    ("/power_input/VBAT_EFUSE", F, [(80.6, 92.75), (85.0, 92.75), (85.0, 87.6), (88.85, 87.6), (88.85, 90.35),
                                    (88.3, 90.35), (88.3, 94.4), (80.6, 94.4)]),
    # shunt R101.2 + C108 / C109 -> In2 plane through the vias below C109
    ("VBAT_PROT", F, [(90.65, 85.5), (92.4, 85.5), (92.4, 96.2), (88.6, 96.2), (88.6, 94.9), (89.0, 94.9),
                      (89.0, 92.4), (90.65, 92.4)]),
    ("VBAT_PROT", F, rect(102.2, 76.6, 108.2, 79.6)),            # buck A input caps
    ("VBAT_PROT", F, rect(102.2, 120.7, 108.5, 123.6)),          # buck B input caps
    ("VBAT_PROT", F, rect(80.6, 112.3, 86.0, 114.0)),            # PAD eFuse out
    ("VBAT_PROT", F, rect(89.2, 98.45, 92.75, 101.35)),          # logic buck input caps
    # servo rails: L.2 + output caps + rail TVS on F.Cu, stitched to the B.Cu fuse pour
    ("SERVO_A", F, [(86.4, 76.9), (94.6, 76.9), (94.6, 78.2), (92.6, 78.2), (92.6, 85.5), (86.4, 85.5)]),
    ("SERVO_A", B, [(86.4, 78.3), (113.6, 78.3), (113.6, 86.8), (104.5, 86.8), (104.5, 88.2), (95.5, 88.2),
                    (95.5, 86.8), (86.4, 86.8)]),          # + bridge past the ESD array (SERVO_BRIDGES)
    ("SERVO_B", F, [(86.4, 113.9), (92.6, 113.9), (92.6, 119.9), (94.6, 119.9), (94.6, 121.3), (86.4, 121.3)]),
    ("SERVO_B", B, [(86.4, 113.2), (95.5, 113.2), (95.5, 111.8), (104.5, 111.8), (104.5, 113.2), (113.6, 113.2),
                    (113.6, 121.7), (86.4, 121.7)]),
    ("Net-(L301-Pad1)", F, rect(96.6, 76.0, 98.4, 77.5)),
    ("Net-(L302-Pad1)", F, rect(96.6, 120.1, 98.4, 121.6)),
    ("Net-(U201-SW)", F, rect(95.6, 97.0, 96.9, 98.45)),
    ("+5V_LOGIC", F, rect(98.5, 98.6, 108.0, 100.5)),
    # launch pad supply: J102 / D102 (B.Cu) -> C105 at the PAD eFuse IN bar
    ("/power_input/PAD_V_IN", B, rect(72.6, 106.9, 80.6, 111.3)),
    ("/power_input/PAD_V_IN", F, rect(76.8, 106.9, 80.6, 108.75)),
]

def pours(R):
    zs = {}
    R.pour_list = []
    for net, L, poly in POWER_POURS:
        z = R.zone(net, L, poly, priority=2, clearance=0.25, min_w=0.25)
        zs.setdefault((net, L), []).append(z)
        R.pour_list.append(z)
    for L in (F, B):
        zs[("GND", L)] = [R.zone("GND", L, circle(R_BOARD - 0.5), priority=0, clearance=0.25, min_w=0.25,
                                 name="GND pour")]
    # no pour between the shunt pads (Kelvin sense leaves from the inner pad edges)
    R.keepout([F], rect(88.85, 87.6, 90.65, 90.4), "shunt Kelvin")
    return zs


def fill(b):
    f = pcbnew.ZONE_FILLER(b)
    f.Fill(b.Zones())


def stitching(R, zs):
    b = R.b
    obst = Obstacles(b)
    n = {}
    def both(net, region, step, maxn=999):
        need = [(z, F) for z in zs[(net, F)]] + [(z, B) for z in zs[(net, B)]]
        for z, L in need:
            pass
        n[net] = n.get(net, 0) + stitch(R, obst, net, [(z, L) for z, L in need if z.GetBoundingBox().Intersects(
            pcbnew.BOX2I(V(region[0], region[1]), pcbnew.VECTOR2I(MM(region[2] - region[0]), MM(region[3] - region[1]))))],
            region, step, maxn=maxn)
    # servo rails: F.Cu output pour <-> B.Cu fuse pour
    both("SERVO_A", (86.4, 78.3, 92.6, 85.5), 1.0, maxn=12)
    both("SERVO_B", (86.4, 114.5, 92.6, 121.7), 1.0, maxn=12)
    both("/power_input/PAD_V_IN", (76.8, 106.9, 80.6, 108.75), 0.9, maxn=6)
    both("/power_input/VBAT_IN", (68.3, 87.2, 82.4, 98.3), 0.9, maxn=14)
    # VBAT_PROT F.Cu islands -> In2 plane
    for (net, L, poly), z in zip(POWER_POURS, R.pour_list):
        if net == "VBAT_PROT":
            xs = [p[0] for p in poly]
            ys = [p[1] for p in poly]
            n["VBAT_PROT"] = n.get("VBAT_PROT", 0) + stitch(R, obst, net, [(z, F)],
                                                             (min(xs), min(ys), max(xs), max(ys)), 1.0, maxn=8)
    # GND: F + B pours to the In1 plane, about every 4 mm, and a ring along the edge
    gnd = [(zs[("GND", F)][0], F), (zs[("GND", B)][0], B)]
    n["GND grid"] = stitch(R, obst, "GND", gnd, (66, 66, 134, 134), 4.0, VIA_SIG, offset=(0.0, 0.0))
    ring = 0
    netcode = R.net("GND").GetNetCode()
    for i in range(72):
        a = 2 * math.pi * i / 72
        for rr in (33.6, 33.2):
            x, y = CX + rr * math.cos(a), CY + rr * math.sin(a)
            if all(fill_contains(z, L, x, y, 0.35) for z, L in gnd) and obst.free(x, y, netcode, 0.3):
                obst.add_via(R.via("GND", x, y, VIA_SIG, locked=False))
                ring += 1
                break
    n["GND edge ring"] = ring
    return n


def cleanup(b, long_mm=2.0):
    """After the SES import: long GND tracks go (the pours, the In1 plane and the fanout vias carry GND; long
    thin GND tracks only cut the pours), short pad -> via stubs stay; dangling leftovers are removed.
    Neck-downs below the 0.15 mm board minimum are widened to 0.15 mm."""
    gnd = b.FindNet("GND").GetNetCode()
    segs = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetCode() == gnd and not t.IsLocked()]
    n = 0
    for t in segs:
        if t.GetLength() > MM(long_mm):
            b.Delete(t)
            n += 1
    pads = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetCode() == gnd]
    vias = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetCode() == gnd]
    while True:
        segs = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetCode() == gnd]
        ends = {}
        for t in segs:
            for p in (t.GetStart(), t.GetEnd()):
                ends[(p.x, p.y)] = ends.get((p.x, p.y), 0) + 1

        def anchored(p, t):
            if ends[(p.x, p.y)] > 1 or any((p - v).EuclideanNorm() < MM(0.05) for v in vias):
                return True
            return any(pd.IsOnLayer(t.GetLayer()) and pd.HitTest(p) for pd in pads)
        dead = [t for t in segs if not t.IsLocked() and not (anchored(t.GetStart(), t) and anchored(t.GetEnd(), t))]
        if not dead:
            break
        for t in dead:
            b.Delete(t)
            n += 1
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetWidth() < MM(0.15):
            t.SetWidth(MM(0.15))
    print("cleanup: removed %d GND track segments" % n)


def covered_tracks(b, step=0.1, report=None, mostly=None):
    """Ben (review of the routing): where a pour already covers a track, the track is redundant. Remove every
    track segment that lies completely inside the fill of a zone of its own net on its layer. Thin locked hand
    routes (Kelvin sense, eFuse necks, <= 0.25 mm) always stay."""
    fills = {}
    for i in range(b.GetAreaCount()):
        z = b.GetArea(i)
        if z.GetIsRuleArea() or not z.GetNetCode():
            continue
        for L in (F, B):
            if z.IsOnLayer(L):
                fills.setdefault((z.GetNetCode(), L), []).append(z.GetFilledPolysList(L))
    dead = []
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or (t.IsLocked() and t.GetWidth() <= MM(0.25)):
            continue
        polys = fills.get((t.GetNetCode(), t.GetLayer()))
        if not polys:
            continue
        x0, y0 = t.GetStart().x / 1e6, t.GetStart().y / 1e6
        x1, y1 = t.GetEnd().x / 1e6, t.GetEnd().y / 1e6
        h = t.GetWidth() / 2e6 + 0.02
        ln = math.hypot(x1 - x0, y1 - y0)
        ux, uy = ((x1 - x0) / ln, (y1 - y0) / ln) if ln > 1e-6 else (1.0, 0.0)
        nx, ny = -uy, ux
        pts = []
        k = max(1, int(ln / step))
        for i in range(k + 1):
            cx, cy = x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k
            for o in (-h, 0.0, h):
                pts.append((cx + nx * o, cy + ny * o))
        for cx, cy, sgn in ((x0, y0, -1), (x1, y1, 1)):            # round end caps
            pts.append((cx + sgn * ux * h, cy + sgn * uy * h))
        inside = sum(1 for px, py in pts if any(p.Contains(V(px, py)) for p in polys))
        if mostly is not None:
            if inside >= mostly * len(pts):
                dead.append((inside / len(pts), t))
            continue
        if inside == len(pts):
            dead.append(t)
        elif report is not None and inside >= 0.5 * len(pts):
            fp = [f.GetReference() for f in b.GetFootprints() for pd in f.Pads()
                  if pd.GetNetCode() == t.GetNetCode() and pd.IsOnLayer(t.GetLayer()) and
                  (pd.HitTest(t.GetStart()) or pd.HitTest(t.GetEnd()))]
            report.append("%s %s %.2f mm wide, %.1f mm long, %d %% in the pour%s" % (
                t.GetNetname(), t.GetLayerName(), t.GetWidth() / 1e6, ln, 100 * inside // len(pts),
                (" (at " + ", ".join(sorted(set(fp))) + ")") if fp else ""))
    if mostly is not None:
        return [t for _, t in sorted(dead, key=lambda d: -d[0])]
    for t in dead:
        b.Delete(t)
    return len(dead)


def via_layers(b, v):
    """Copper layers on which a via touches something of its own net (track, filled zone or pad)."""
    pos, net, got = v.GetPosition(), v.GetNetCode(), set()
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetCode() == net and t.HitTest(pos, 0):
            got.add(t.GetLayer())
    for z in [b.GetArea(i) for i in range(b.GetAreaCount())]:
        if z.GetNetCode() == net and not z.GetIsRuleArea():
            for L in z.GetLayerSet().Seq():
                if z.HitTestFilledArea(L, pos, 0):
                    got.add(L)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode() == net and p.HitTest(pos):
                got.update(p.GetLayerSet().CuStack())
    return got


def drop_dangling(b):
    """Remove track pieces left with an open end after pruning (they carry nothing)."""
    n = 0
    while True:
        b.BuildConnectivity()
        c = b.GetConnectivity()
        dead = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and not t.IsLocked() and
                c.TestTrackEndpointDangling(t, False)]
        dead += [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and not v.IsLocked() and
                 len(via_layers(b, v)) < 2]
        if not dead:
            break
        for t in dead:
            b.Delete(t)
            n += 1
        fill(b)
    return n


def prune_tracks(b, mostly=0.5):
    """Tracks mostly inside a same-net pour: remove one at a time, refill, and keep the removal only if every
    connection still exists (the pour takes over). Returns (removed, kept-for-connectivity)."""
    def unconnected():
        b.BuildConnectivity()
        return b.GetConnectivity().GetUnconnectedCount(False)
    base = unconnected()
    removed = kept = 0
    for t in covered_tracks(b, mostly=mostly):
        a, e = t.GetStart(), t.GetEnd()
        d = (pcbnew.VECTOR2I(a.x, a.y), pcbnew.VECTOR2I(e.x, e.y), t.GetWidth(), t.GetLayer(), t.GetNetCode(),
             t.IsLocked())
        b.Delete(t)
        fill(b)
        if unconnected() > base:
            n = pcbnew.PCB_TRACK(b)
            n.SetStart(d[0]); n.SetEnd(d[1]); n.SetWidth(d[2]); n.SetLayer(d[3]); n.SetNetCode(d[4])
            n.SetLocked(d[5])
            b.Add(n)
            fill(b)
            kept += 1
        else:
            removed += 1
    return removed, kept


def island_vias(R, zs):
    """Every separate piece of the F.Cu / B.Cu GND pour gets at least one via to the In1 plane."""
    b = R.b
    obst = Obstacles(b)
    netcode = R.net("GND").GetNetCode()
    vias = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetCode() == netcode]
    n = 0
    for L in (F, B):
        polys = zs[("GND", L)][0].GetFilledPolysList(L)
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
                    ok = all(one.Contains(V(x + 0.36 * math.cos(a * math.pi / 4), y + 0.36 * math.sin(a * math.pi / 4)))
                             for a in range(8)) and one.Contains(V(x, y))
                    if ok and math.hypot(x - CX, y - CY) < R_BOARD - 0.9 and not in_bridge(x, y, 0.3) and obst.free(x, y, netcode, 0.3):
                        v = R.via("GND", x, y, VIA_SIG, locked=False)
                        obst.add_via(v)
                        vias.append(v.GetPosition())
                        n += 1
                        done = True
                    x += 0.2
                y += 0.2
    return n


def dead_slivers(R, zs):
    """GND pour pieces too small for a via that touch no via, pad or track: block them with a pour keep-out."""
    b = R.b
    gnd = R.net("GND").GetNetCode()
    vias = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetCode() == gnd]
    n = 0
    for L in (F, B):
        polys = zs[("GND", L)][0].GetFilledPolysList(L)
        pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == gnd and p.IsOnLayer(L)]
        trks = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetNetCode() == gnd and t.GetLayer() == L]
        for i in range(polys.OutlineCount()):
            o = polys.Outline(i)
            if any(o.PointInside(v) for v in vias) or any(o.PointInside(p.GetPosition()) for p in pads) or \
               any(o.PointInside(t.GetStart()) or o.PointInside(t.GetEnd()) for t in trks):
                continue
            bb = o.BBox()
            R.keepout([L], rect(bb.GetLeft() / 1e6 - 0.05, bb.GetTop() / 1e6 - 0.05, bb.GetRight() / 1e6 + 0.05,
                                bb.GetBottom() / 1e6 + 0.05), "dead GND sliver %d" % (n + 1), pours=True)
            n += 1
    return n


def main():
    os.makedirs(OUT, exist_ok=True)
    b = pcbnew.LoadBoard(PCB)
    clear(b)
    R = Router(b)
    planes(R)
    fiducial_keepouts(R)
    ep_solid(R)
    bottom_thermal(R)
    hand_routes(R)
    prep = os.path.join(OUT, "prep.kicad_pcb")
    pcbnew.SaveBoard(prep, b)
    dsn = os.path.join(OUT, "power_io.dsn")
    ses = os.path.join(OUT, "power_io.ses")
    export_dsn(b, dsn)
    if "--no-autoroute" not in sys.argv:
        passes = int(sys.argv[sys.argv.index("--passes") + 1]) if "--passes" in sys.argv else 40
        freeroute(dsn, ses, passes)
    if os.path.exists(ses) and "--no-autoroute" not in sys.argv:
        b = pcbnew.LoadBoard(prep)
        assert pcbnew.ImportSpecctraSES(b, ses), "SES import failed"
        R = Router(b)
        cleanup(b)
        # D402 (servo B rail TVS) GND pad sits in the via-field notch: own GND via just outside it
        gx, gy = R.xy("D402.2")
        R.track("GND", F, [(gx, gy), (gx + 1.6, gy), (gx + 2.15, gy - 0.8)], 0.4)
        R.via("GND", gx + 2.15, gy - 0.8, VIA_SIG)          # above the B.Cu servo bridge band (y >= 117)
    zs = pours(R)
    fill(b)
    n = stitching(R, zs)
    fill(b)
    n["GND island vias"] = island_vias(R, zs)
    fill(b)
    n["dead GND slivers blocked"] = dead_slivers(R, zs)
    if n["dead GND slivers blocked"]:
        fill(b)
    for _ in range(3):                       # a removed track can let the pour cover the next one
        k = covered_tracks(b)
        n["tracks covered by a pour, removed"] = n.get("tracks covered by a pour, removed", 0) + k
        fill(b)
        if not k:
            break
    r, k = prune_tracks(b)
    r += drop_dangling(b)
    n["tracks covered by a pour, removed"] += r
    print("mostly-covered tracks: %d removed, %d kept (needed for the connection)" % (r, k))
    kept = []
    left = covered_tracks(b, report=kept)
    print("COVERED-TRACK CHECK: %d track(s) fully inside a same-net pour" % left)
    if left:
        raise SystemExit("covered-track check failed: %d track(s) fully inside a same-net pour" % left)
    print("tracks kept that are partly (>= 50 %%) in a pour: %d" % len(kept))
    for line in kept:
        print("   ", line)
    print("stitching vias:", n)
    # every servo rail fuse pour on B.Cu must be one piece, otherwise a fuse hangs on a thin track
    # pieces under 2 mm^2 are via / pad slivers (joined through the via), not a split of the rail pour
    split = [(z.GetNetname(), sum(1 for i in range(z.GetFilledPolysList(B).OutlineCount())
                                   if z.GetFilledPolysList(B).Outline(i).Area() > MM(1) * MM(1) * 2)) for z in
             [b.GetArea(i) for i in range(b.GetAreaCount())]
             if z.GetNetname() in ("SERVO_A", "SERVO_B") and z.IsOnLayer(B) and not z.GetIsRuleArea()]
    print("SERVO POUR CHECK: B.Cu pieces", split)
    if any(c != 1 for _, c in split):
        pcbnew.SaveBoard(os.path.join(OUT, "failed.kicad_pcb"), b)     # for a look at the split
        raise SystemExit("servo pour check failed: %s" % split)
    pcbnew.SaveBoard(PCB, b)
    # Freerouting's 0.8 / 0.4 vias placed in a pad come back as 0.6 / 0.4 after saving (0.1 mm ring):
    # reload and give them the 0.3 mm drill of the 0.6 mm via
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
