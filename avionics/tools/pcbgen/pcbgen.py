"""Board builder for the avionics stack (run with KiCad 9 python).

Creates <board>.kicad_pcb from the schematic netlist: 4-layer JLCPCB stack-up, design rules, net classes,
round outline from tools/schgen/stack_mech.py, every footprint with its fields and pad nets, placed by a
per-board placement module (pio_place.py, ...). Placement helpers:

    P.at(ref, x, y, rot, side)           absolute, rot in KiCad degrees, side "top" / "bottom"
    P.polar(ref, r, ang, side, face)     centre on radius r at angle ang; `face` = local vector of the footprint
                                         (e.g. (0, 1) = its +y side) that should point to the board centre
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "schgen"))
import netlist  # noqa: E402
import stack_mech as M  # noqa: E402
from fpsize import load_fp  # noqa: E402

MM = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


# ------------------------------------------------------------------ placement API
class Placement:
    def __init__(self):
        self.pos = {}     # ref -> (x, y, rot, side)

    def at(self, ref, x, y, rot=0.0, side="top"):
        assert ref not in self.pos, "placed twice: " + ref
        self.pos[ref] = (x, y, rot % 360, side)

    @staticmethod
    def screen_dir(local, rot, side):
        """Screen direction (dx, dy; y down) of a footprint-local vector after rotation/side."""
        x, y = local
        if side == "bottom":
            y = -y
        a = math.radians(rot)
        return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))

    def rot_for(self, local, want, side):
        """Rotation (deg) that turns footprint-local vector `local` into screen direction `want`."""
        best, err = 0, 9
        wl = math.hypot(*want)
        for r in range(0, 360, 1):
            d = self.screen_dir(local, r, side)
            dl = math.hypot(*d)
            e = math.hypot(d[0] / dl - want[0] / wl, d[1] / dl - want[1] / wl)
            if e < err:
                best, err = r, e
        return best

    def polar(self, ref, r, ang, side="top", face=(0, 1), extra=0.0):
        x, y = M.polar(r, ang)
        want = (M.CX - x, M.CY - y)     # towards the centre (screen coordinates)
        self.at(ref, x, y, self.rot_for(face, want, side) + extra, side)

    def rel(self, ref, base, lx, ly, rot=0.0):
        """Place in the local frame of an already placed part (same side): (lx, ly) in base-local mm,
        rot relative to the base orientation."""
        bx, by, brot, side = self.pos[base]
        d = self.screen_dir((lx, ly), brot, side)
        self.at(ref, bx + d[0], by + d[1], brot + rot, side)

    def facing(self, ref, x, y, ang, side="top", face=(0, 1)):
        """Place at (x, y) with local `face` pointing to screen angle ang (deg, CCW, 0 = +X)."""
        a = math.radians(ang)
        self.at(ref, x, y, self.rot_for(face, (math.cos(a), -math.sin(a)), side), side)


# ------------------------------------------------------------------ board set-up
STACKUP = """    (stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
      (layer "In1.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
"""


def setup_board(b):
    b.SetCopperLayerCount(4)
    b.SetLayerName(pcbnew.F_Cu, "F.Cu")
    b.SetLayerName(pcbnew.In1_Cu, "In1.Cu")
    b.SetLayerName(pcbnew.In2_Cu, "In2.Cu")
    b.SetLayerName(pcbnew.B_Cu, "B.Cu")
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(MM(M.THICKNESS))
    # JLCPCB standard 4-layer process (no extra cost): 0.1/0.1 possible, we keep 0.15/0.15
    ds.m_MinClearance = MM(0.15)
    ds.m_TrackMinWidth = MM(0.15)
    ds.m_ViasMinSize = MM(0.45)
    ds.m_ViasMinAnnularWidth = MM(0.125)
    ds.m_MinThroughDrill = MM(0.2)
    ds.m_HoleClearance = MM(0.25)
    ds.m_HoleToHoleMin = MM(0.5)
    ds.m_CopperEdgeClearance = MM(M.EDGE_CLEAR)
    ds.m_SilkClearance = MM(0.0)
    ds.m_SolderMaskExpansion = MM(0.0)          # JLC applies its own mask expansion
    ds.m_SolderMaskMinWidth = MM(0.0)


def outline(b):
    """Round outline (Ø2R) as one circle, or arcs + notch lines when stack_mech.NOTCHES is set."""
    def add(shape):
        shape.SetLayer(pcbnew.Edge_Cuts)
        shape.SetWidth(MM(0.1))
        b.Add(shape)
    if not M.NOTCHES:
        c = pcbnew.PCB_SHAPE(b)
        c.SetShape(pcbnew.SHAPE_T_CIRCLE)
        c.SetCenter(V(M.CX, M.CY))
        c.SetEnd(V(M.CX + M.R_BOARD, M.CY))
        add(c)
        return
    cuts = []
    for ang, w, d in sorted(M.NOTCHES):
        half = math.degrees(math.asin(w / 2 / M.R_BOARD))
        cuts.append((ang - half, ang + half, ang, w, d))
    for i, (a0, a1, ang, w, d) in enumerate(cuts):
        nxt = cuts[(i + 1) % len(cuts)][0] + (360 if i == len(cuts) - 1 else 0)
        arc = pcbnew.PCB_SHAPE(b)
        arc.SetShape(pcbnew.SHAPE_T_ARC)
        mid = (a1 + nxt) / 2
        arc.SetArcGeometry(V(*M.polar(M.R_BOARD, a1)), V(*M.polar(M.R_BOARD, mid)), V(*M.polar(M.R_BOARD, nxt)))
        add(arc)
        # notch: two radial-ish lines + bottom line (parallel to the tangent)
        t = math.radians(ang)
        ux, uy = math.cos(t), -math.sin(t)      # outward (screen)
        tx, ty = -uy, ux                        # tangential
        p0 = M.polar(M.R_BOARD, a0)
        p1 = M.polar(M.R_BOARD, a1)
        cx, cy = M.polar(M.R_BOARD * math.cos(math.asin(w / 2 / M.R_BOARD)) - d, ang)
        q0 = (cx - tx * w / 2, cy - ty * w / 2)
        q1 = (cx + tx * w / 2, cy + ty * w / 2)
        if math.hypot(q0[0] - p0[0], q0[1] - p0[1]) > math.hypot(q1[0] - p0[0], q1[1] - p0[1]):
            q0, q1 = q1, q0
        for s, e in ((p0, q0), (q0, q1), (q1, p1)):
            ln = pcbnew.PCB_SHAPE(b)
            ln.SetShape(pcbnew.SHAPE_T_SEGMENT)
            ln.SetStart(V(*s))
            ln.SetEnd(V(*e))
            add(ln)


def text(b, s, x, y, layer, size=1.0, bold=False, angle=0.0, mirror=None):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(V(size, size))
    t.SetTextThickness(MM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(angle)
    if mirror is None:
        mirror = layer in (pcbnew.B_SilkS, pcbnew.B_Fab, pcbnew.B_Cu)
    t.SetMirrored(mirror)
    b.Add(t)
    return t


# ------------------------------------------------------------------ auto placement of small parts
def _mm(v):
    return pcbnew.ToMM(v)


def local_geom(fp):
    """Courtyard bbox (x0, y0, x1, y1) and pad positions {num: [(x, y)]} of an unplaced footprint (local mm)."""
    xs, ys = [], []
    for it in fp.GraphicalItems():
        if it.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            bb = it.GetBoundingBox()
            xs += [_mm(bb.GetLeft()), _mm(bb.GetRight())]
            ys += [_mm(bb.GetTop()), _mm(bb.GetBottom())]
    if not xs:
        bb = fp.GetBoundingBox(False)
        xs, ys = [_mm(bb.GetLeft()), _mm(bb.GetRight())], [_mm(bb.GetTop()), _mm(bb.GetBottom())]
    pads, tht = {}, []
    for p in fp.Pads():
        q = p.GetPosition()
        pads.setdefault(p.GetNumber(), []).append((_mm(q.x), _mm(q.y)))
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            s = p.GetSize()
            tht.append((_mm(q.x), _mm(q.y), max(_mm(s.x), _mm(s.y), _mm(p.GetDrillSize().x)) / 2))
        elif p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:      # mounting hole: standoff keep-out on both sides
            tht.append((_mm(q.x), _mm(q.y), M.HOLE_KEEPOUT / 2 - 0.4))
    return (min(xs), min(ys), max(xs), max(ys)), pads, tht


def _xform(pt, x, y, rot, side):
    d = Placement.screen_dir(pt, rot, side)
    return x + d[0], y + d[1]


def _box(bb, x, y, rot, side):
    """Oriented courtyard rectangle as 4 screen points."""
    return [_xform(p, x, y, rot, side) for p in ((bb[0], bb[1]), (bb[2], bb[1]), (bb[2], bb[3]), (bb[0], bb[3]))]


def _aabb(poly):
    return (min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly))


def _sep(p1, p2, gap):
    """True if the convex polygons are separated by more than gap (separating axis test)."""
    for poly in (p1, p2):
        n = len(poly)
        for i in range(n):
            ex, ey = poly[(i + 1) % n][0] - poly[i][0], poly[(i + 1) % n][1] - poly[i][1]
            ln = math.hypot(ex, ey)
            if ln == 0:
                continue
            ax, ay = -ey / ln, ex / ln
            a = [ax * q[0] + ay * q[1] for q in p1]
            b = [ax * q[0] + ay * q[1] for q in p2]
            if max(a) + gap <= min(b) or max(b) + gap <= min(a):
                return True
    return False


class Obstacles:
    def __init__(self):
        self.items = []          # (side, poly, aabb, ref)

    def add(self, side, poly, ref):
        self.items.append((side, poly, _aabb(poly), ref))

    def hit(self, side, poly, gap=0.05):
        a = _aabb(poly)
        for s, q, b, _ in self.items:
            if s != side and s != "both":
                continue
            if a[0] < b[2] + gap and a[2] > b[0] - gap and a[1] < b[3] + gap and a[3] > b[1] - gap:
                if not _sep(poly, q, gap):
                    return True
        return False

    def overlaps(self):
        out = []
        for i, (s1, p1, b1, r1) in enumerate(self.items):
            for s2, p2, b2, r2 in self.items[i + 1:]:
                if r1 == r2 or (s1 != s2 and "both" not in (s1, s2)):
                    continue
                if b1[0] < b2[2] and b1[2] > b2[0] and b1[1] < b2[3] and b1[3] > b2[1] and not _sep(p1, p2, 0.0):
                    out.append((r1, r2))
        return sorted(set(out))


def inside(poly, margin=0.35):
    lim = M.R_BOARD - margin
    return all(math.hypot(x - M.CX, y - M.CY) <= lim for x, y in poly)


_OFFS = None


def _offsets(step=0.25, rmax=16.0):
    global _OFFS
    if _OFFS is None:
        n = int(rmax / step)
        o = [(i * step, j * step) for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i, j) * step <= rmax]
        o.sort(key=lambda p: (round(math.hypot(*p), 3), p))
        _OFFS = o
    return _OFFS


def obstacles_of(geom, pos):
    """Obstacles of a placed footprint: courtyard on its side; THT pads (+0.4) on the other side."""
    bb, pads, tht = geom
    x, y, rot, side = pos
    obs = [(side, _box(bb, x, y, rot, side))]
    other = "bottom" if side == "top" else "top"
    for px, py, rr in tht:
        cx, cy = _xform((px, py), x, y, rot, side)
        r = rr + 0.4
        obs.append((other, [(cx - r, cy - r), (cx + r, cy - r), (cx + r, cy + r), (cx - r, cy + r)]))
    return obs


def autoplace(place, geoms, padnet, order, obst, log):
    """Place each (ref, anchor[, net]) so its pad on the shared net sits as close as possible to the anchor's pad.

    The part goes on the anchor's side, rotations 0/90/180/270, centre snapped to a 0.25 mm grid, no courtyard
    overlap, inside the board. `padnet` maps (ref, pad) -> net."""
    def pads_on(ref, net):
        return [p for (r, num), n in padnet.items() if r == ref and n == net for p in geoms[ref][1].get(num, [])]

    for item in order:
        ref, anchor = item[0], item[1]
        opt = item[2] if len(item) > 2 else {}
        if ref in place.pos:
            continue
        ax, ay, arot, aside = place.pos[anchor]
        side = opt.get("side", aside)
        nets_r = {n for (r, _), n in padnet.items() if r == ref}
        nets_a = {n for (r, _), n in padnet.items() if r == anchor}
        common = [n for n in nets_r & nets_a if n != "GND"] or list(nets_r & nets_a)
        if opt.get("net"):
            common = [opt["net"]]
        if "at" in opt:
            tx, ty = opt["at"]
            net = None
        else:
            if not common:
                log.append("autoplace: no common net %s-%s" % (ref, anchor))
                continue
            net = min(common, key=lambda n: sum(1 for k in padnet.values() if k == n))
            apads = pads_on(anchor, net)
            pts = [_xform(p, ax, ay, arot, aside) for p in apads]
            tx, ty = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        bb = geoms[ref][0]
        mine = pads_on(ref, net) if net else []
        mine = mine[0] if mine else ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
        best = None
        # rotations and search grid follow the anchor's frame, so small parts end up parallel to a turned IC
        rots = [(arot + k) % 360 for k in opt.get("rots", (0, 90, 180, 270))]   # relative to the anchor
        ux, uy = Placement.screen_dir((1, 0), arot, aside)
        vx, vy = -uy, ux
        square = abs(round(arot / 90) * 90 - arot) < 1e-6
        for rot in rots:
            d = Placement.screen_dir(mine, rot, side)
            bx, by = tx - d[0], ty - d[1]
            gx, gy = (round(bx * 4) / 4, round(by * 4) / 4) if square else (bx, by)
            for ox, oy in _offsets():
                cx, cy = gx + ox * ux + oy * vx, gy + ox * uy + oy * vy
                box = _box(bb, cx, cy, rot, side)
                if not inside(box) or obst.hit(side, box):
                    continue
                score = math.hypot(cx + d[0] - tx, cy + d[1] - ty)
                if best is None or score < best[0]:
                    best = (score, cx, cy, rot)
                break
        if best is None:
            log.append("autoplace: no spot for " + ref)
            continue
        _, cx, cy, rot = best
        # line up with the group: snap the centre onto a row / column of a part already placed in the
        # anchor's frame (same rotation mod 90, within 10 mm) when it is less than 0.35 mm off
        lx = (cx - ax) * ux + (cy - ay) * uy
        ly = (cx - ax) * vx + (cy - ay) * vy
        xs, ys = [], []
        for r2, (x2, y2, rot2, s2) in place.pos.items():
            dr = (rot2 - arot) % 90
            if s2 != side or min(dr, 90 - dr) > 0.05 or math.hypot(x2 - ax, y2 - ay) > 10:
                continue
            xs.append((x2 - ax) * ux + (y2 - ay) * uy)
            ys.append((x2 - ax) * vx + (y2 - ay) * vy)
        nx = min(xs, key=lambda q: abs(q - lx), default=lx)
        ny = min(ys, key=lambda q: abs(q - ly), default=ly)
        nx = nx if abs(nx - lx) < 0.35 else lx
        ny = ny if abs(ny - ly) < 0.35 else ly
        for qx, qy in ((nx, ny), (nx, ly), (lx, ny)):
            if (qx, qy) == (lx, ly):
                continue
            px, py = ax + qx * ux + qy * vx, ay + qx * uy + qy * vy
            box = _box(bb, px, py, rot, side)
            if inside(box) and not obst.hit(side, box):
                cx, cy = px, py
                break
        place.at(ref, cx, cy, rot, side)
        for s, b in obstacles_of(geoms[ref], place.pos[ref]):
            obst.add(s, b, ref)


# ------------------------------------------------------------------ build
def build(netfile, pcbfile, place, extras=None, offboard_x=None, auto=(), extra_fps=None, silk_ref=None, no_pos=()):
    comps, nets = netlist.load(netfile)
    # BOM-only items (no footprint: socket strips, headers, the NAND on the Teensy) never go on the board
    comps = {r: c for r, c in comps.items() if c["footprint"]}
    for ref, (fpid, val) in (extra_fps or {}).items():      # fiducials etc. (no nets, not in the schematic)
        comps[ref] = {"ref": ref, "value": val, "footprint": fpid, "fields": {}}
    b = pcbnew.NewBoard(pcbfile)
    setup_board(b)
    outline(b)
    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
        netinfo[name] = ni
    padnet = {}
    for name, nodes in nets.items():
        for ref, pin in nodes:
            padnet[(ref, pin)] = name
    missing = []
    ox = offboard_x if offboard_x is not None else M.CX + M.R_BOARD + 15
    oy = M.CY - M.R_BOARD
    fps = {ref: load_fp(c["footprint"]) for ref, c in comps.items()}
    geoms = {ref: local_geom(fp) for ref, fp in fps.items()}
    obst = Obstacles()
    for ref, pos in place.pos.items():
        for s, bx in obstacles_of(geoms[ref], pos):
            obst.add(s, bx, ref)
    log = []
    autoplace(place, geoms, padnet, auto, obst, log)
    for ref, pos in place.pos.items():
        bx = obstacles_of(geoms[ref], pos)[0][1]
        if not inside(bx, 0.0):
            log.append("outside the board: " + ref)
    log += ["courtyard overlap %s / %s" % o for o in obst.overlaps()]
    for ref in sorted(comps, key=lambda r: (r.rstrip("0123456789"), int("0" + "".join(ch for ch in r if ch.isdigit())))):
        c = comps[ref]
        fp = fps[ref]
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetFPIDAsString(c["footprint"])
        for k in ("Manufacturer", "MPN", "LCSC", "Datasheet", "Description"):
            v = c["fields"].get(k)
            if v:
                fp.SetField(k, v)
                f = fp.GetFieldByName(k)
                if f and k != "Datasheet":
                    f.SetVisible(False)
        if c.get("path"):
            fp.SetPath(pcbnew.KIID_PATH(c["path"].rstrip("/")))
        if "dnp" in c["fields"]:
            fp.SetDNP(True)
            fp.SetExcludedFromPosFiles(True)
        if ref in no_pos:          # fitted by hand: stays in the BOM, but not in the assembler's CPL
            fp.SetExcludedFromPosFiles(True)
        b.Add(fp)
        for pad in fp.Pads():
            n = padnet.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netinfo[n])
        if ref in place.pos:
            x, y, rot, side = place.pos[ref]
            fp.SetPosition(V(x, y))
            if side == "bottom":
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(rot)
        else:
            missing.append(ref)
            fp.SetPosition(V(ox, oy))
            oy += 6
            if oy > M.CY + M.R_BOARD + 30:
                oy, ox = M.CY - M.R_BOARD, ox + 12
        # reference text: on silk only where silk_ref(ref) says so (connectors), else on the fab layer
        # (assembly drawing); value hidden
        rf = fp.Reference()
        fab_ref = any(isinstance(it, pcbnew.PCB_TEXT) and it.GetText() == "${REFERENCE}"
                      for it in fp.GraphicalItems())
        if silk_ref is not None and not silk_ref(ref) and fab_ref:
            rf.SetVisible(False)          # the footprint's own fab text already shows the refdes
        elif silk_ref is None or silk_ref(ref):
            rf.SetTextSize(V(0.8, 0.8))
            rf.SetTextThickness(MM(0.15))
        else:
            rf.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
            rf.SetTextSize(V(0.5, 0.5))
            rf.SetTextThickness(MM(0.08))
            rf.SetPosition(fp.GetPosition())
        fp.Value().SetVisible(False)
    global LAST_GEOMS
    LAST_GEOMS = geoms
    if extras:
        extras(b)
    pcbnew.SaveBoard(pcbfile, b)
    # stack-up: pcbnew python cannot set it, patch the file
    s = open(pcbfile, encoding="utf-8").read()
    if "(stackup" not in s:
        s = s.replace("\t(setup\n", "\t(setup\n" + STACKUP.replace("    ", "\t\t", 1), 1)
        open(pcbfile, "w", encoding="utf-8").write(s)
    return comps, missing, log


# ------------------------------------------------------------------ project file: net classes
def netclasses(pro, classes, patterns, track_widths=(), vias=()):
    """Write net classes {name: (track, clearance, via_d, via_drill)} and [(pattern, class)] into the .kicad_pro."""
    import json
    d = json.load(open(pro, encoding="utf-8"))
    ns = d.setdefault("net_settings", {})
    base = dict(ns["classes"][0])
    out = []
    for i, (name, (tw, cl, vd, vdr)) in enumerate(classes.items()):
        c = dict(base)
        c.update(name=name, track_width=tw, clearance=cl, via_diameter=vd, via_drill=vdr,
                 priority=2147483647 if name == "Default" else i)
        out.append(c)
    ns["classes"] = out
    ns["netclass_patterns"] = [{"netclass": c, "pattern": p} for p, c in patterns]
    ds = d["board"]["design_settings"]
    ds["track_widths"] = [0.0] + list(track_widths)
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}] + [{"diameter": a, "drill": b} for a, b in vias]
    json.dump(d, open(pro, "w", encoding="utf-8"), indent=2)
