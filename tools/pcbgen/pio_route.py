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


def planes(R):
    R.zone("GND", IN1, circle(R_BOARD - 0.5), priority=0, name="GND plane", thermal="thermal")
    R.zone("VBAT_PROT", IN2, circle(R_BOARD - 0.5), priority=0, name="VBAT_PROT plane", thermal="thermal")


# ------------------------------------------------------------------ stage 3: hand routes
# The servo signals cross the B.Cu servo rail pour to reach the ESD array in its middle (U401 / U402), which can
# cut the pour in two halves. A strip next to it stays free of tracks and vias, so both halves of the pour (two fuses
# each) always join there; signals hop over it on F.Cu.
SERVO_BRIDGES = ((95.5, 86.3, 104.5, 88.4), (95.5, 111.6, 104.5, 113.7))


def hand_routes(R):
    for i, r in enumerate(SERVO_BRIDGES):
        R.keepout([B], rect(*r), "servo pour bridge %d" % (i + 1), pours=False, tracks=True, vias=True)
    # --- BATT eFuse U101: VIN bar (pad 5) leaves at its top end to C102, VOUT bar (pad 6) at its bottom end
    # Each bar is 0.3 mm wide with 0.2 mm to its neighbours, so the copper leaves it at bar width and widens
    # as soon as the clearance to the neighbouring pad corners allows: 0.3 -> 0.5 (0.3 mm past the bar end)
    # -> 1.0 mm (0.7 mm past the bar end) -> pour. The 1.0 mm bar joins C101.1 and C102.1 (both VBAT_IN).
    R.track("/power_input/VBAT_IN", F, [(78.15, 98.0), (78.15, 97.0)], 0.3)
    R.track("/power_input/VBAT_IN", F, [(78.15, 97.0), (78.15, 96.6)], 0.5)
    R.track("/power_input/VBAT_IN", F, [(77.58, 96.55), (79.22, 96.55)], 1.0)
    R.track("/power_input/VBAT_IN", F, [(70.0, 96.9), (70.0, 94.7), (79.22, 94.7)], 1.2)
    for x in (77.4, 78.4, 79.4):                   # just below C101 / C102: into the B.Cu VBAT_IN pour
        R.via("/power_input/VBAT_IN", x, 95.2)
    # VOUT -> shunt R101.1 (VBAT_EFUSE)
    R.track("/power_input/VBAT_EFUSE", F, [(78.65, 99.0), (78.65, 100.0)], 0.3)
    R.track("/power_input/VBAT_EFUSE", F, [(78.65, 100.0), (78.65, 100.4)], 0.5)
    R.track("/power_input/VBAT_EFUSE", F, [(78.65, 100.4), (79.0, 100.6), (86.4, 100.6)], 1.0)
    R.track("/power_input/VBAT_EFUSE", F, [(86.4, 100.6), (86.9, 100.1), (86.9, 94.6)], 0.8)

    # --- PAD eFuse U102: VIN bar straight up into C105.1, VOUT bar down to In2 vias
    R.track("/power_input/PAD_V_IN", F, [(78.15, 109.0), (78.15, 108.0)], 0.3)
    R.track("/power_input/PAD_V_IN", F, [(78.15, 108.0), (78.15, 107.6)], 0.5)
    R.track("/power_input/PAD_V_IN", F, [(77.85, 107.55), (77.62, 107.15)], 1.0)
    R.track("/power_input/PAD_V_IN", F, [(78.15, 107.6), (77.85, 107.55)], 0.5)
    R.track("VBAT_PROT", F, [(78.65, 110.0), (78.65, 111.0)], 0.3)
    R.track("VBAT_PROT", F, [(78.65, 111.0), (78.65, 111.4)], 0.5)
    R.track("VBAT_PROT", F, [(78.65, 111.4), (79.0, 111.6), (84.8, 111.6)], 1.0)
    for x in (83.0, 83.9, 84.8):
        R.via("VBAT_PROT", x, 111.6)

    # --- shunt output into the In2 plane: battery current leaves R101.2 / C109.1 through four 0.8 mm vias
    #     below C109 (the B.Cu Kelvin pair runs at y 93.7 / 94.9, so not beside the shunt)
    R.track("VBAT_PROT", F, [(89.95, 97.0), (89.95, 98.95)], 1.0)
    R.track("VBAT_PROT", F, [(88.6, 98.95), (91.6, 98.95)], 1.0)
    for x in (88.6, 89.6, 90.6, 91.6):
        R.via("VBAT_PROT", x, 98.95)

    # --- shunt Kelvin sense (INA228: pin 10 IN+, pin 9 IN-, pin 8 VBUS) on B.Cu from the pad inner edges
    R.track("/power_input/VBAT_EFUSE", F, [(87.04, 94.2), (88.1, 94.2)], 0.25)
    R.via("/power_input/VBAT_EFUSE", 88.1, 94.2, VIA_SIG)
    R.track("VBAT_PROT", F, [(89.96, 95.0), (88.9, 95.0)], 0.25)
    R.via("VBAT_PROT", 88.9, 95.0, VIA_SIG)
    # B.Cu pair to the right side of U103
    R.track("/power_input/VBAT_EFUSE", B, [(88.1, 94.2), (88.6, 93.7), (98.4, 93.7), (98.8, 93.3)], 0.2)
    R.track("VBAT_PROT", B, [(88.9, 95.0), (89.0, 94.9), (98.3, 94.9), (98.8, 94.4)], 0.2)
    R.via("/power_input/VBAT_EFUSE", 98.8, 93.3, VIA_SIG)
    R.via("VBAT_PROT", 98.8, 94.4, VIA_SIG)
    R.track("/power_input/VBAT_EFUSE", F, [(98.8, 93.3), (98.1, 93.6), (97.2, 93.6)], 0.2)      # IN+ pin 10
    R.track("VBAT_PROT", F, [(98.8, 94.4), (98.5, 94.1), (97.2, 94.1)], 0.2)                    # IN- pin 9
    # VBUS (pin 8) under the body to the IN+ line
    R.track("/power_input/VBAT_EFUSE", F, [(97.2, 94.6), (96.0, 94.6), (95.85, 94.45), (95.85, 93.15),
                                          (96.0, 93.0), (98.5, 93.0), (98.8, 93.3)], 0.2)

    # --- buck A (U301, top): SW node, VIN to input caps, VOUT to output caps
    for y in (76.25, 76.75, 77.25):
        R.track("Net-(L301-Pad1)", F, [(98.54, y), (96.39, y)], 0.25)
    R.track("VBAT_PROT", F, [(101.46, 76.25), (101.46, 77.25)], 0.25)
    R.track("VBAT_PROT", F, [(101.46, 77.25), (102.7, 77.25)], 0.25)
    R.track("VBAT_PROT", F, [(102.7, 77.25), (103.0, 77.55), (106.4, 77.55)], 0.6)
    R.track("SERVO_A", F, [(94.02, 77.55), (87.4, 77.55)], 1.0)
    # buck B (U302, bottom of the board, rotated 180)
    for y in (122.75, 123.25, 123.75):
        R.track("Net-(L302-Pad1)", F, [(101.46, y), (103.61, y)], 0.25)
    R.track("VBAT_PROT", F, [(98.54, 122.75), (98.54, 123.75)], 0.25)
    R.track("VBAT_PROT", F, [(98.54, 122.75), (97.3, 122.75)], 0.25)
    R.track("VBAT_PROT", F, [(97.3, 122.75), (97.0, 122.45), (93.6, 122.45)], 0.6)
    R.track("SERVO_B", F, [(105.98, 122.45), (112.6, 122.45)], 1.0)
    # U302 pin 14 (output sense) leaves downward, under the switch node to L302.2
    R.track("SERVO_B", F, [(99.75, 124.46), (99.75, 125.3), (105.98, 125.3), (105.98, 124.0)], 0.2)
    # eFuse GND pin 8 sits between pins 7 and 9: short stub to a via (In1 GND) in the gap to the right column
    for y in (98.72, 109.72):
        R.track("GND", F, [(79.3, y), (80.1, y)], 0.2)
        R.via("GND", 80.1, y, VIA_SIG)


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
                for L in (F, B):
                    if p.IsOnLayer(L):
                        self.items.append((L, p.GetNetCode(), p.GetEffectiveShape(L), p.GetBoundingBox()))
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
               obst.free(x, y, netcode, size[0] / 2):
                v = R.via(net, x, y, size, locked=False)
                obst.add_via(v)
                n += 1
            x += step
        y += step
    return n


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# power islands on the outer layers: (net, layer, polygon); filled before GND, knocked out around other nets
POWER_POURS = [
    ("/power_input/VBAT_IN", F, [(68.3, 93.2), (81.0, 93.2), (81.0, 95.35), (79.9, 95.35), (79.9, 97.05),
                                 (77.0, 97.05), (77.0, 96.9), (68.3, 96.9)]),   # down to the IN bar end
    ("/power_input/VBAT_IN", B, rect(67.5, 93.0, 81.0, 97.5)),     # second layer for the battery current
    ("/power_input/VBAT_EFUSE", F, [(78.0, 99.95), (83.3, 99.95), (83.3, 93.6), (87.6, 93.6), (87.6, 104.0), (78.3, 104.0)]),
    ("VBAT_PROT", F, rect(88.0, 91.4, 92.2, 99.8)),
    ("VBAT_PROT", F, rect(101.0, 76.9, 107.6, 80.6)),           # buck A input
    ("VBAT_PROT", F, rect(92.4, 119.3, 98.6, 123.1)),           # buck B input
    ("VBAT_PROT", F, rect(77.2, 110.9, 86.0, 112.6)),           # PAD eFuse out
    ("SERVO_A", F, rect(86.4, 76.9, 94.6, 86.6)),
    ("SERVO_A", B, [(86.4, 78.3), (113.6, 78.3), (113.6, 86.8), (104.5, 86.8), (104.5, 88.2), (95.5, 88.2),
                    (95.5, 86.8), (86.4, 86.8)]),          # + bridge past the ESD array (SERVO_BRIDGES)
    ("SERVO_B", F, rect(104.5, 115.8, 114.6, 123.1)),
    ("SERVO_B", B, [(86.4, 113.2), (95.5, 113.2), (95.5, 111.8), (104.5, 111.8), (104.5, 113.2), (113.6, 113.2),
                    (113.6, 121.7), (86.4, 121.7)]),
    ("Net-(L301-Pad1)", F, rect(96.2, 75.9, 98.3, 77.5)),
    ("Net-(L302-Pad1)", F, rect(101.7, 122.5, 103.8, 124.1)),
    ("+5V_LOGIC", F, rect(98.6, 102.1, 108.6, 103.9)),
    ("/power_input/PAD_V_IN", B, rect(72.6, 107.4, 77.4, 110.4)),
    ("/power_input/PAD_V_IN", F, rect(74.7, 106.2, 78.45, 108.05)),   # up to the IN bar end
]


def pours(R):
    zs = {}
    for net, L, poly in POWER_POURS:
        zs.setdefault((net, L), []).append(R.zone(net, L, poly, priority=2, clearance=0.25, min_w=0.25))
    for L in (F, B):
        zs[("GND", L)] = [R.zone("GND", L, circle(R_BOARD - 0.5), priority=0, clearance=0.25, min_w=0.25,
                                 name="GND pour")]
    # no pour between the shunt pads (Kelvin sense leaves from the inner pad edges)
    R.keepout([F], rect(87.62, 93.6, 89.38, 95.6), "shunt Kelvin")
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
    both("SERVO_A", (86.4, 78.3, 94.6, 86.6), 1.3, maxn=12)
    both("SERVO_B", (104.5, 115.8, 113.6, 121.7), 1.3, maxn=12)
    both("/power_input/PAD_V_IN", (74.7, 107.4, 77.4, 108.0), 0.9, maxn=4)
    both("/power_input/VBAT_IN", (71.0, 93.2, 81.0, 96.9), 0.7, maxn=8)
    # VBAT_PROT F.Cu islands -> In2 plane
    for net, L, poly in POWER_POURS:
        if net == "VBAT_PROT":
            xs = [p[0] for p in poly]
            ys = [p[1] for p in poly]
            zl = [z for z in zs[(net, F)] if z.GetBoundingBox().GetLeft() / 1e6 <= min(xs) + 0.01 and
                  z.GetBoundingBox().GetTop() / 1e6 <= min(ys) + 0.01]
            n["VBAT_PROT"] = n.get("VBAT_PROT", 0) + stitch(R, obst, net, [(zl[-1], F)],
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
                    if ok and math.hypot(x - CX, y - CY) < R_BOARD - 0.9 and obst.free(x, y, netcode, 0.3):
                        v = R.via("GND", x, y, VIA_SIG, locked=False)
                        obst.add_via(v)
                        vias.append(v.GetPosition())
                        n += 1
                        done = True
                    x += 0.2
                y += 0.2
    return n


def main():
    os.makedirs(OUT, exist_ok=True)
    b = pcbnew.LoadBoard(PCB)
    clear(b)
    R = Router(b)
    planes(R)
    fiducial_keepouts(R)
    ep_solid(R)
    hand_routes(R)
    prep = os.path.join(OUT, "prep.kicad_pcb")
    pcbnew.SaveBoard(prep, b)
    dsn = os.path.join(OUT, "power_io.dsn")
    ses = os.path.join(OUT, "power_io.ses")
    export_dsn(b, dsn)
    if "--no-autoroute" not in sys.argv:
        freeroute(dsn, ses)
    if os.path.exists(ses) and "--no-autoroute" not in sys.argv:
        b = pcbnew.LoadBoard(prep)
        assert pcbnew.ImportSpecctraSES(b, ses), "SES import failed"
        R = Router(b)
        cleanup(b)
    zs = pours(R)
    fill(b)
    n = stitching(R, zs)
    fill(b)
    n["GND island vias"] = island_vias(R, zs)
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
    split = [(z.GetNetname(), z.GetFilledPolysList(B).OutlineCount()) for z in
             [b.GetArea(i) for i in range(b.GetAreaCount())]
             if z.GetNetname() in ("SERVO_A", "SERVO_B") and z.IsOnLayer(B) and not z.GetIsRuleArea()]
    print("SERVO POUR CHECK: B.Cu pieces", split)
    if any(c != 1 for _, c in split):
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
