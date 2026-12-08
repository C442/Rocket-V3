"""Silkscreen / fab text engine for the generated boards (KiCad 9 python).

    s = Silk(board, place, geoms)
    s.box(side, members, title, desc, frame="rect"|"sector")   section frame + bold title (+ one-line description)
    s.label(side, text, candidates, size)                       function label at the first free candidate
    s.refdes(policy)                                            silk refdes where it fits, else fab only
    s.check()                                                   overlap report: text / frame vs pads, holes,
                                                                footprint silk, other text, board edge

Text angles follow the group: a group's direction is its anchor's local x axis; the text runs along it (or
across it), normalised so it reads left-to-right from the side it is on (bottom side mirrored correctly).
"""
import math

import pcbnew

from pcbgen import M, MM, V, Placement, _box, _xform

SILK = {"top": pcbnew.F_SilkS, "bottom": pcbnew.B_SilkS}
FAB = {"top": pcbnew.F_Fab, "bottom": pcbnew.B_Fab}
CU = {"top": pcbnew.F_Cu, "bottom": pcbnew.B_Cu}
MASK = {"top": pcbnew.F_Mask, "bottom": pcbnew.B_Mask}

PAD_CLR = 0.15          # silk to copper pad / hole
SILK_CLR = 0.12         # silk text to other silk
TEXT_CLR = 0.35         # silk text to other silk text (labels must not read as one word)
EDGE_CLR = 0.6          # silk to board edge
STROKE = 0.15


def readable(direction, side):
    """KiCad text angle for a baseline along `direction` (deg, CCW, seen from the top) that reads normally from
    `side`. Bottom text is mirrored; seen from below its baseline runs along 180 - direction."""
    if side == "top":
        a = direction % 360
        if 90 < a <= 270:
            a -= 180
        return a if a <= 180 else a - 360
    phi = (180 - direction) % 360
    if 90 < phi <= 270:
        phi -= 180
    if phi > 180:
        phi -= 360
    return -phi


def _shape(item, layer):
    """Collision shape on silk: a text counts as its whole box (a frame line must not pass between its letters
    or words), everything else as its own outline."""
    if isinstance(item, pcbnew.PCB_TEXT):
        return pcbnew.SHAPE_RECT(item.GetEffectiveShape(layer).BBox())      # tight box around the strokes
    return item.GetEffectiveShape(layer)


def _sep_free(a, b):
    """True when two convex polygons are separated (SAT), False when they overlap."""
    for poly in (a, b):
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
            nx, ny = y1 - y2, x2 - x1
            pa = [nx * x + ny * y for x, y in a]
            pb = [nx * x + ny * y for x, y in b]
            if max(pa) < min(pb) or max(pb) < min(pa):
                return True
    return False


class Silk:
    def __init__(self, board, place, geoms):
        self.b, self.P, self.G = board, place, geoms
        self.fps = {f.GetReference(): f for f in board.GetFootprints()}
        self.items = {"top": [], "bottom": []}          # accepted silk items: (shape, kind, name)
        self.copper = {"top": [], "bottom": []}         # (shape, bbox, name)
        self.fpsilk = {"top": [], "bottom": []}
        for ref, fp in self.fps.items():
            for pad in fp.Pads():
                npth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                for side in ("top", "bottom"):
                    if npth:
                        sh = pad.GetEffectiveHoleShape()
                    elif pad.IsOnLayer(CU[side]):
                        sh = pad.GetEffectiveShape(CU[side])
                    else:
                        continue
                    self.copper[side].append((sh, pad.GetBoundingBox(), "%s.%s" % (ref, pad.GetNumber())))
                    exp = pad.GetSolderMaskExpansion(MASK[side]) if pad.IsOnLayer(MASK[side]) else 0
                    if not npth and exp > 0:          # mask opening wider than the copper (fiducials)
                        r = max(pad.GetSize().x, pad.GetSize().y) // 2 + exp
                        c = pad.GetPosition()
                        msh = pcbnew.SHAPE_CIRCLE(c, r)
                        self.copper[side].append((msh, pcbnew.BOX2I(pcbnew.VECTOR2I(c.x - r, c.y - r),
                                                  pcbnew.VECTOR2L(2 * r, 2 * r)), "%s.%s mask" % (ref, pad.GetNumber())))
            for it in fp.GraphicalItems():
                for side in ("top", "bottom"):
                    if it.GetLayer() == SILK[side] and (not isinstance(it, pcbnew.PCB_TEXT) or it.IsVisible()):
                        self.fpsilk[side].append((_shape(it, SILK[side]), it.GetBoundingBox(), ref,
                                                  isinstance(it, pcbnew.PCB_TEXT)))
        self.report = []
        self.strict_frames = False
        self.owned = {}                                  # ref -> function labels placed for it
        self.frames = []                                 # planned frames (side, title, poly, members)

    # ------------------------------------------------------------ geometry helpers
    def frame_of(self, ref):
        """(origin x, y, unit u, unit v, side) of a placed part: u = local x, v = local y (screen coords)."""
        x, y, rot, side = self.P.pos[ref]
        return x, y, Placement.screen_dir((1, 0), rot, side), Placement.screen_dir((0, 1), rot, side), side

    def court(self, ref):
        bb = self.G[ref][0]
        x, y, rot, side = self.P.pos[ref]
        return _box(bb, x, y, rot, side)

    def extent(self, ref):
        """Courtyard corners plus the corners of the footprint's own silk graphics (a frame drawn around a part
        must clear both)."""
        pts = list(self.court(ref))
        side = self.P.pos[ref][3]
        for fsh, fbb, name, is_text in self.fpsilk[side]:
            if name == ref:                          # graphics and visible texts (polarity marks)
                x0, y0 = pcbnew.ToMM(fbb.GetLeft()), pcbnew.ToMM(fbb.GetTop())
                x1, y1 = pcbnew.ToMM(fbb.GetRight()), pcbnew.ToMM(fbb.GetBottom())
                pts += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return pts

    @staticmethod
    def _bbox_hit(b1, b2, clr):
        c = MM(clr)
        return not (b1.GetRight() + c < b2.GetLeft() or b2.GetRight() + c < b1.GetLeft() or
                    b1.GetBottom() + c < b2.GetTop() or b2.GetBottom() + c < b1.GetTop())

    def conflicts(self, item, side, own=()):
        """Names of everything `item` (PCB_TEXT / PCB_SHAPE on silk) collides with."""
        lay = SILK[side]
        sh = _shape(item, lay)
        bb = sh.BBox() if isinstance(item, pcbnew.PCB_TEXT) else item.GetBoundingBox()
        out = []
        for csh, cbb, name in self.copper[side]:
            if name.split(".")[0] in own and isinstance(item, pcbnew.PCB_SHAPE):
                pass
            if self._bbox_hit(bb, cbb, PAD_CLR) and sh.Collide(csh, MM(PAD_CLR)):
                out.append("pad " + name)
        for fsh, fbb, name, is_text in self.fpsilk[side]:
            if name in own and not is_text:
                continue                    # a frame's own members / a label's own part outline
            if self._bbox_hit(bb, fbb, SILK_CLR) and sh.Collide(fsh, MM(SILK_CLR)):
                out.append("silk of " + name)
        for osh, obb, kind, name in self.items[side]:
            if isinstance(item, pcbnew.PCB_SHAPE) and kind == "frame":
                if self.strict_frames and self._bbox_hit(bb, obb, 0.15) and sh.Collide(osh, MM(0.15)):
                    out.append("frame " + name)
                continue            # otherwise frames may meet each other
            clr = TEXT_CLR if isinstance(item, pcbnew.PCB_TEXT) and kind != "frame" else SILK_CLR
            if self._bbox_hit(bb, obb, clr) and sh.Collide(osh, MM(clr)):
                out.append("%s %s" % (kind, name))
        lim = M.R_BOARD - EDGE_CLR
        for px, py in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()),
                       (bb.GetLeft(), bb.GetBottom()), (bb.GetRight(), bb.GetBottom())):
            if isinstance(item, pcbnew.PCB_TEXT) and math.hypot(pcbnew.ToMM(px) - M.CX, pcbnew.ToMM(py) - M.CY) > lim:
                out.append("board edge")
                break
        return out

    def _accept(self, item, side, kind, name):
        sh = _shape(item, SILK[side])
        bb = sh.BBox() if isinstance(item, pcbnew.PCB_TEXT) else item.GetBoundingBox()
        self.items[side].append((sh, bb, kind, name))

    # ------------------------------------------------------------ text
    def _text(self, s, x, y, side, size, bold, angle, layer=None):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetLayer(layer if layer is not None else SILK[side])
        t.SetTextSize(V(size, size))
        t.SetTextThickness(MM(STROKE if not bold else max(STROKE, size * 0.18)))
        t.SetMirrored(side == "bottom")
        t.SetTextAngleDegrees(angle)
        t.SetPosition(V(x, y))
        return t

    def width(self, s, size, bold=True):
        """Rendered length of a string in mm (stroke font)."""
        t = self._text(s, 0, 0, "top", size, bold, 0)
        return pcbnew.ToMM(t.GetBoundingBox().GetWidth())

    @staticmethod
    def free_spots(pref, rmax, step=0.5):
        """Horizontal label candidates on a grid inside radius rmax, nearest to `pref` first."""
        n = int(rmax / step)
        pts = [(M.CX + i * step, M.CY + j * step) for i in range(-n, n + 1) for j in range(-n, n + 1)
               if math.hypot(i * step, j * step) <= rmax]
        pts.sort(key=lambda p: math.hypot(p[0] - pref[0], p[1] - pref[1]))
        return [(x, y, 0) for x, y in pts]

    def label(self, side, s, cands, size=0.8, bold=True, kind="label", own=(), avoid_court=False):
        """cands: [(x, y, direction_deg)] in board coordinates; first free one wins."""
        def body(r, k=0.3):                  # courtyard shrunk by its margin ~ the part body
            c = self.court(r)
            mx, my = sum(p[0] for p in c) / 4, sum(p[1] for p in c) / 4
            out = []
            for px, py in c:
                d = math.hypot(px - mx, py - my) or 1
                out.append((px - (px - mx) / d * k, py - (py - my) / d * k))
            return out
        courts = [body(r) for r, pos in self.P.pos.items() if pos[3] == side and r in self.G
                  and not r.startswith(("H", "FID"))]
        for x, y, d in cands:
            t = self._text(s, x, y, side, size, bold, readable(d, side))
            if avoid_court:                  # never on top of a part body
                bb = _shape(t, SILK[side]).BBox()
                l, r_, tp, bt = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetRight(), bb.GetTop(), bb.GetBottom()))
                tb = [(l, tp), (r_, tp), (r_, bt), (l, bt)]
                if any(_sep_free(tb, c) is False for c in courts):
                    continue
            if not self.conflicts(t, side, own):
                self.b.Add(t)
                self._accept(t, side, kind, s)
                for r in own:
                    self.owned.setdefault(r, []).append(t)
                return t
        why = self.conflicts(self._text(s, *cands[0][:2], side, size, bold, readable(cands[0][2], side)), side, own)[:4] if cands else []
        self.report.append("no room for %s '%s' (%s): %s" % (kind, s, side, why))
        return None

    # ------------------------------------------------------------ section frames
    def _poly(self, side, pts, name):
        """Closed silk polyline (list of screen points) as segments; returns the shapes."""
        segs = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-3:
                continue
            sh = pcbnew.PCB_SHAPE(self.b)
            sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
            sh.SetStart(V(*a))
            sh.SetEnd(V(*b))
            sh.SetLayer(SILK[side])
            sh.SetWidth(MM(STROKE))
            segs.append(sh)
        return segs

    @staticmethod
    def _clip_circle(pts, r):
        """Clip a convex polygon (screen points) to the circle of radius r about the board centre."""
        n = 180
        circ = [(M.CX + r * math.cos(2 * math.pi * k / n), M.CY + r * math.sin(2 * math.pi * k / n)) for k in range(n)]

        def inside(p, a, b):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0

        def inter(p1, p2, a, b):
            x1, y1, x2, y2, x3, y3, x4, y4 = p1[0], p1[1], p2[0], p2[1], a[0], a[1], b[0], b[1]
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
            return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

        # make the clip polygon counter-clockwise in screen coordinates for `inside`
        out = list(pts)
        area = sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1] for i in range(len(out)))
        for i in range(n):
            a, b = circ[i], circ[(i + 1) % n]
            inp, out = out, []
            if not inp:
                break
            for j in range(len(inp)):
                cur, prv = inp[j], inp[j - 1]
                if inside(cur, a, b):
                    if not inside(prv, a, b):
                        out.append(inter(prv, cur, a, b))
                    out.append(cur)
                elif inside(prv, a, b):
                    out.append(inter(prv, cur, a, b))
        # simplify: merge collinear points on long straight edges (keep arc points)
        return out

    def _pad_hits(self, segs, side, own=()):
        return sorted({x for sh in segs for x in self.conflicts(sh, side, own)})

    def _texts_ok(self, texts, segs, side):
        """Title/desc texts free of everything accepted so far, of the frame being built and of each other."""
        lay = SILK[side]
        for i, t in enumerate(texts):
            if self.conflicts(t, side):
                return False
            sh = _shape(t, lay)
            for o in segs + texts[i + 1:]:
                if sh.Collide(_shape(o, lay), MM(SILK_CLR)):
                    return False
        return True

    def _rect_options(self, ox, oy, u, v, pts, margin, title, desc):
        """(poly, title centre, desc centre, direction) candidates for a rectangle in the anchor frame."""
        th, dh, gap, inner = 1.0, 0.8, 0.45, 0.4
        lx = [(p[0] - ox) * u[0] + (p[1] - oy) * u[1] for p in pts]
        ly = [(p[0] - ox) * v[0] + (p[1] - oy) * v[1] for p in pts]
        X0, X1, Y0, Y1 = min(lx) - margin, max(lx) + margin, min(ly) - margin, max(ly) + margin
        gdir = math.degrees(math.atan2(-u[1], u[0]))
        L = lambda a, b: (ox + a * u[0] + b * v[0], oy + a * u[1] + b * v[1])
        rect = lambda x0, x1, y0, y1: [L(x0, y0), L(x1, y0), L(x1, y1), L(x0, y1)]
        out = []
        tw = self.width(title, th, True)
        dw = self.width(desc, dh, False) if desc else 0
        for with_desc in ((True, False) if desc else (False,)):
            stack = th + ((inner + dh) if with_desc else 0)      # centre-to-centre title -> desc = th/2+inner+dh/2
            band = gap + stack + gap
            need = max(tw, dw if with_desc else 0) + 2 * gap + 0.6   # frame side must hold the text (+ stroke, clearance)
            def widen(a0, a1):
                extra = max(0.0, need - (a1 - a0)) / 2
                return a0 - extra, a1 + extra
            # band below (y0 side) / above (y1 side): text along u
            x0, x1 = widen(X0, X1)
            cx = (x0 + x1) / 2
            t0 = Y0 - band + gap + th / 2
            out.append((rect(x0, x1, Y0 - band, Y1), L(cx, t0), L(cx, t0 + th / 2 + inner + dh / 2) if with_desc else None, gdir))
            t1 = Y1 + gap + th / 2
            out.append((rect(x0, x1, Y0, Y1 + band), L(cx, t1), L(cx, t1 + th / 2 + inner + dh / 2) if with_desc else None, gdir))
            # band left / right: text along v
            y0, y1 = widen(Y0, Y1)
            cy = (y0 + y1) / 2
            s0 = X0 - band + gap + th / 2
            out.append((rect(X0 - band, X1, y0, y1), L(s0, cy), L(s0 + th / 2 + inner + dh / 2, cy) if with_desc else None, gdir + 90))
            s1 = X1 + gap + th / 2
            out.append((rect(X0, X1 + band, y0, y1), L(s1, cy), L(s1 + th / 2 + inner + dh / 2, cy) if with_desc else None, gdir + 90))
        # title inside the plain frame, in one of its corners
        w = self.width(title, th, True)
        for tx, ty in ((X0 + 0.3 + w / 2, Y0 + 0.3 + th / 2), (X1 - 0.3 - w / 2, Y0 + 0.3 + th / 2),
                       (X0 + 0.3 + w / 2, Y1 - 0.3 - th / 2), (X1 - 0.3 - w / 2, Y1 - 0.3 - th / 2)):
            out.append((rect(X0, X1, Y0, Y1), L(tx, ty), None, gdir))
        out.append((rect(X0, X1, Y0, Y1), None, None, gdir))
        return out

    @staticmethod
    def _hull(pts):
        """Convex hull (Andrew's monotone chain), counter-clockwise in a y-up sense."""
        pts = sorted(set((round(p[0], 4), round(p[1], 4)) for p in pts))
        if len(pts) < 3:
            return pts
        cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        lo, hi = [], []
        for p in pts:
            while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
                lo.pop()
            lo.append(p)
        for p in reversed(pts):
            while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
                hi.pop()
            hi.append(p)
        return lo[:-1] + hi[:-1]

    def _hull_options(self, ox, oy, u, v, pts, margin, title, desc):
        """Clean polygon: convex hull of the members (in the anchor frame, corners chamfered by the margin);
        the title sits just outside one hull edge, along it, and the hull is grown to take it in."""
        th, dh, gap, inner = 1.0, 0.8, 0.45, 0.4
        loc = [((p[0] - ox) * u[0] + (p[1] - oy) * u[1], (p[0] - ox) * v[0] + (p[1] - oy) * v[1]) for p in pts]
        grown = [(x + dx * margin, y + dy * margin) for x, y in loc
                 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (.7, -.7), (-.7, .7), (-.7, -.7))]
        H = self._hull(grown)
        L = lambda a, b: (ox + a * u[0] + b * v[0], oy + a * u[1] + b * v[1])
        gdir = math.degrees(math.atan2(-u[1], u[0]))
        cx = sum(p[0] for p in H) / len(H)
        cy = sum(p[1] for p in H) / len(H)
        tw = self.width(title, th, True)
        dw = self.width(desc, dh, False) if desc else 0
        out = []
        edges = [(H[i], H[(i + 1) % len(H)]) for i in range(len(H))]
        edges.sort(key=lambda e: -math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]))
        for with_desc in ((True, False) if desc else (False,)):
            for a, b in edges:
                ex, ey = b[0] - a[0], b[1] - a[1]
                el = math.hypot(ex, ey)
                if el < 1e-6:
                    continue
                ex, ey = ex / el, ey / el
                nx, ny = -ey, ex
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                if (mx - cx) * nx + (my - cy) * ny < 0:
                    nx, ny = -nx, -ny                          # outward normal
                for along in (0.0, -0.25, 0.25):
                    px, py = mx + ex * along * el, my + ey * along * el
                    tcx, tcy = px + nx * (gap + th / 2 + 0.1), py + ny * (gap + th / 2 + 0.1)
                    dcx, dcy = tcx + nx * (th / 2 + inner + dh / 2), tcy + ny * (th / 2 + inner + dh / 2)
                    w = max(tw, dw if with_desc else 0) / 2 + gap
                    far = (dcx, dcy) if with_desc else (tcx, tcy)
                    hh = (dh if with_desc else th) / 2 + gap
                    extra = [(far[0] + sx * ex * w + nx * hh, far[1] + sx * ey * w + ny * hh) for sx in (-1, 1)] +                             [(tcx + sx * ex * w, tcy + sx * ey * w) for sx in (-1, 1)]
                    poly = [L(*p) for p in self._hull(H + extra)]
                    d = gdir - math.degrees(math.atan2(ey, ex)) if False else None
                    # direction of the edge on the board
                    bx, by = ex * u[0] + ey * v[0], ex * u[1] + ey * v[1]
                    d = math.degrees(math.atan2(-by, bx))
                    out.append((poly, L(tcx, tcy), L(dcx, dcy) if with_desc else None, d))
        out.append(([L(*p) for p in H], None, None, gdir))
        return out

    def _sector_options(self, pts, margin, title, desc):
        th, dh, gap, inner = 1.0, 0.8, 0.45, 0.4
        ang = [math.degrees(math.atan2(M.CY - p[1], p[0] - M.CX)) for p in pts]
        a_ref = ang[0]
        ang = [a_ref + ((a - a_ref + 180) % 360) - 180 for a in ang]
        rad = [math.hypot(p[0] - M.CX, p[1] - M.CY) for p in pts]
        R0, r1 = min(rad) - margin, max(rad) + margin
        a0, a1 = min(ang) - math.degrees(margin / R0), max(ang) + math.degrees(margin / R0)
        am = (a0 + a1) / 2
        out = []
        for with_desc in ((True, False) if desc else (False,)):
            band = gap + th + ((inner + dh) if with_desc else 0) + gap
            r0 = R0 - band
            n = 40
            poly = [M.polar(r1, a0 + (a1 - a0) * k / n) for k in range(n + 1)] +                    [M.polar(r0, a1 - (a1 - a0) * k / n) for k in range(n + 1)]
            tr = R0 - gap - th / 2
            dr = tr - th / 2 - inner - dh / 2
            out.append((poly, M.polar(tr, am), M.polar(dr, am) if with_desc else None, am - 90))
        return out

    def _upright_options(self, pts, margin, title, desc, kind):
        """Upright text (Ben, 2026-12-07): the title reads horizontally at the top of the frame, the description
        under it. `kind` rect: an axis-aligned rectangle around the group and its title block; hull: the convex
        hull of the (turned) group plus the title block. Fallback: the block under the group."""
        th, dh, gap, inner = 1.0, 0.8, 0.45, 0.4
        grown = [(x + dx * margin, y + dy * margin) for x, y in pts
                 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (.7, -.7), (-.7, .7), (-.7, -.7))]
        H = self._hull(grown)
        xs = [p[0] for p in H]
        ys = [p[1] for p in H]
        X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
        tw = self.width(title, th, True)
        dw = self.width(desc, dh, False) if desc else 0

        def edge_y(x, top):
            """y of the hull boundary at x (top: smallest y)."""
            hits = []
            for i in range(len(H)):
                (ax, ay), (bx, by) = H[i], H[(i + 1) % len(H)]
                if min(ax, bx) - 1e-9 <= x <= max(ax, bx) + 1e-9 and abs(bx - ax) > 1e-9:
                    hits.append(ay + (by - ay) * (x - ax) / (bx - ax))
            if not hits:
                return None
            return min(hits) if top else max(hits)

        out = []
        for mode in (("stack", "inline") if desc else ()) + ("none",):
            with_desc = mode != "none"
            inline = mode == "inline"                       # title and description on one line
            stack = th + ((inner + dh) if mode == "stack" else 0)
            W = ((tw + 0.6 + dw) if inline else max(tw, dw if with_desc else 0)) + 2 * gap + 0.6

            def centres(bx, tcy, W=W, inline=inline, with_desc=with_desc):
                if inline:
                    tcx = bx - W / 2 + gap + 0.3 + tw / 2
                    return (tcx, tcy), (tcx + tw / 2 + 0.6 + dw / 2, tcy + 0.08)
                return (bx, tcy), ((bx, tcy + th / 2 + inner + dh / 2) if with_desc else None)
            cxs = [(X0 + X1) / 2, X0 + W / 2, X1 - W / 2]
            if kind == "hull":
                tx = min(H, key=lambda p: p[1])[0]
                cxs = [sum(xs) / len(xs), tx] + cxs
            # above the group (preferred), beside it top-aligned (right, left), then below it
            places = [("top", bx) for bx in cxs] + [("inside", bx) for bx in cxs] +                      [("right", X1 + W / 2), ("left", X0 - W / 2)] + [("bottom", bx) for bx in cxs]
            # last resort: a free spot anywhere inside the frame (scan; once, for the plain hull)
            if margin < 0.5 and (kind == "hull" or margin > 0.4):
                nx = max(1, int((X1 - X0 - W) / 0.5))
                ny = max(1, int((Y1 - Y0 - (2 * gap + stack)) / 0.5))
                places += [("scan", (X0 + W / 2 + i * 0.5, Y0 + j * 0.5))
                           for j in range(ny + 1) for i in range(nx + 1)]
            for where, bx in places:
                top = where != "bottom"
                if where == "scan":
                    bx, b0 = bx
                    tcy = b0 + gap + th / 2
                    dcy = tcy + th / 2 + inner + dh / 2
                    poly = H if kind == "hull" else [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
                    out.append((poly,) + centres(bx, tcy) + (0.0,))
                    continue
                if True:
                    if where in ("left", "right", "inside"):
                        yb = Y0 + gap + stack + gap            # block top-aligned with the group / inside it
                    elif kind == "rect":
                        yb = Y0 if top else Y1
                    else:
                        smp = [edge_y(bx + f * W / 2, top) for f in (-1, -0.5, 0, 0.5, 1)]
                        smp = [q for q in smp if q is not None]
                        if not smp:
                            continue
                        yb = min(smp) if top else max(smp)
                    if top:
                        b0 = yb - (gap + stack + gap)           # block top
                    else:
                        b0 = yb
                    tcy = b0 + gap + th / 2
                    dcy = tcy + th / 2 + inner + dh / 2
                    blk = [(bx - W / 2, b0), (bx + W / 2, b0), (bx + W / 2, b0 + gap + stack + gap),
                           (bx - W / 2, b0 + gap + stack + gap)]
                    if kind == "rect":
                        a0 = min(X0, bx - W / 2); a1 = max(X1, bx + W / 2)
                        c0 = min(Y0, b0); c1 = max(Y1, b0 + gap + stack + gap)
                        poly = [(a0, c0), (a1, c0), (a1, c1), (a0, c1)]
                    else:
                        poly = self._hull(H + blk)
                    out.append((poly,) + centres(bx, tcy) + (0.0,))
        out.append((H if kind == "hull" else [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], None, None, 0.0))
        return out

    def box(self, side, anchor, members, title, desc=None, margin=0.45, frame="rect"):
        """Frame around the members (rectangle in the anchor's frame, or an annular sector for rim rows) with a
        title band added on the first side that has room: bold title, and the description under it if it fits.
        Everything goes on silk and on the fab layer."""
        ox, oy, u, v, _ = self.frame_of(anchor)
        pts = [p for m in members for p in self.court(m)]
        for m in members:                    # function labels and silk texts of the members live inside
            fp_texts = [t for t in self.fps[m].GraphicalItems() if isinstance(t, pcbnew.PCB_TEXT)
                        and t.GetLayer() == SILK[side] and t.IsVisible()]
            for t in (self.owned.get(m, []) if frame != "sector" else []) + fp_texts:
                bb = t.GetBoundingBox()
                pts += [(pcbnew.ToMM(x), pcbnew.ToMM(y)) for x in (bb.GetLeft(), bb.GetRight())
                        for y in (bb.GetTop(), bb.GetBottom())]
        lim = M.R_BOARD - EDGE_CLR
        options = []
        for mg in (margin, 0.3, 0.7, 1.0, 1.4):
            if frame == "sector":
                options += [(p, t, d, 0.0) for p, t, d, _ in self._sector_options(pts, mg, title, desc)]
            else:
                options += self._upright_options(pts, mg, title, desc, "rect")     # upright box first
        if frame != "sector":
            for mg in (margin, 0.3, 0.7):
                options += self._upright_options(pts, mg, title, desc, "hull")     # then a clean polygon
        chosen, first_hits = None, None
        hit_cache = {}
        # pass 1: the frame stays clear of the other frames; pass 2 lets frames touch
        with_d = [o for o in options if o[2] is not None]
        without = [o for o in options if o[2] is None]
        # a description beats a frame gap: (desc, apart), (desc, touching), (no desc, apart), (no desc, touching)
        for strict, opts in ((True, with_d), (False, with_d), (True, without), (False, without)):
            self.strict_frames = strict
            for poly, tc, dc, d in opts:
                if any(math.hypot(p[0] - M.CX, p[1] - M.CY) > lim for p in poly):
                    poly = self._clip_circle(poly, lim)
                segs = self._poly(side, poly, title)
                key = (strict, tuple((round(p[0], 3), round(p[1], 3)) for p in poly))
                if key not in hit_cache:
                    hit_cache[key] = self._pad_hits(segs, side, members)
                hits = hit_cache[key]
                if hits:
                    if not strict and (first_hits is None or len(hits) < len(first_hits)):
                        first_hits = hits
                    continue
                texts = []
                if tc is not None and title:
                    texts.append(self._text(title, tc[0], tc[1], side, 1.0, True, readable(d, side)))
                    if dc is not None:
                        texts.append(self._text(desc, dc[0], dc[1], side, 0.8, False, readable(d, side)))
                    if not self._texts_ok(texts, segs, side):
                        continue
                chosen = (segs, texts)
                break
            if chosen is not None:
                if not strict:
                    self.strict_frames = True
                    touch = sorted({x for sh in chosen[0] for x in self.conflicts(sh, side) if x.startswith("frame")})
                    self.report.append("frame %s touches %s" % (title, ", ".join(touch)))
                break
        self.strict_frames = False
        if chosen is None:
            first_hits = first_hits or []
            self.report.append("frame %s: crosses %s in every variant - left out" % (title, first_hits[:6]))
            return None
        segs, texts = chosen
        for sh in segs:
            self.b.Add(sh)
            self._accept(sh, side, "frame", title)
            fab = sh.Duplicate()
            fab.SetLayer(FAB[side])
            self.b.Add(fab)
        for t, kind in zip(texts, ("title", "desc")):
            self.b.Add(t)
            self._accept(t, side, kind, t.GetText())
            f = self._text(t.GetText(), pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), side,
                           pcbnew.ToMM(t.GetTextSize().x), kind == "title", t.GetTextAngleDegrees(), FAB[side])
            self.b.Add(f)
        if not texts and title:
            self.report.append("frame %s: no room for its title" % title)
        elif len(texts) == 1 and desc:
            self.report.append("frame %s: description left out (no room)" % title)
        return True

    # ------------------------------------------------------------ planned frames (floorplan)
    def member_box(self, members, margin=0.45):
        pts = [p for m in members for p in self.court(m)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin

    def plan_rect(self, side, members, title, desc=None, band="bottom", grow=None, margin=0.45, pref=None):
        """Planned frame (Ben, 2026-12-07: clean rectangles): the members' courtyard box (+ margin), grown to
        `grow` (x0, y0, x1, y1) if given, with the title band on `band` (bottom / top: title, description under
        it; right / left: the same block beside the parts, top-aligned). Always drawn; problems are reported."""
        th, dh, gap, inner = 1.0, 0.8, 0.45, 0.4
        X0, Y0, X1, Y1 = self.member_box(members, margin)
        if grow:
            g = [v if v is not None else d for v, d in zip(grow, (X0, Y0, X1, Y1))]
            X0, Y0, X1, Y1 = min(X0, g[0]), min(Y0, g[1]), max(X1, g[2]), max(Y1, g[3])
        tw = self.width(title, th, True) if title else 0
        dw = self.width(desc, dh, False) if desc else 0
        need = max(tw, dw) + 2 * gap + 0.6
        stack = (th + ((inner + dh) if desc else 0)) if title else 0
        bh = gap + stack + gap if title else 0
        if band == "scan":                  # fixed box, the title goes to the free spot inside nearest pref
            poly = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
            tc, dc = self._scan_text(side, poly, title, desc, pref or ((X0 + X1) / 2, (Y0 + Y1) / 2), members)
            return self._draw_planned(side, poly, title, desc, tc, dc, members)
        if band in ("bottom", "top"):
            if X1 - X0 < need:
                e = (need - (X1 - X0)) / 2
                X0, X1 = X0 - e, X1 + e
            cx = (X0 + X1) / 2
            if band == "bottom":
                t0 = Y1 + gap + th / 2
                Y1 += bh
            else:
                Y0 -= bh
                t0 = Y0 + gap + th / 2
        else:
            W = need
            cx = X1 + W / 2 if band == "right" else X0 - W / 2
            t0 = Y0 + gap + th / 2
            if band == "right":
                X1 += W
            else:
                X0 -= W
            Y1 = max(Y1, Y0 + bh)
        poly = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
        lim = M.R_BOARD - EDGE_CLR - STROKE
        if any(math.hypot(p[0] - M.CX, p[1] - M.CY) > lim for p in poly):
            poly = self._clip_circle(poly, lim)
        return self._draw_planned(side, poly, title, desc, (cx, t0) if title else None,
                                  (cx, t0 + th / 2 + inner + dh / 2) if desc else None, members)

    def plan_sector(self, side, members, title, desc=None, r_out=None, margin=0.45, mode="scan", pref=None,
                    r_in=None):
        """Ring sector around rim members, from their innermost courtyard point to r_out (default: the board
        edge clearance). mode "band": the sector grows inwards by a text band and the title / description sit on
        the bisector (servo fans at 90 / 270 deg, where that band is horizontal); mode "scan": the upright title
        goes to the free spot inside the sector nearest `pref` (default: the bisector, mid-radius)."""
        th, dh, gap, inner = 1.0, 0.8, 0.45, 0.4
        pts = [p for m in members for p in self.extent(m)]
        ang = [math.degrees(math.atan2(M.CY - p[1], p[0] - M.CX)) for p in pts]
        a_ref = ang[0]
        ang = [a_ref + ((a - a_ref + 180) % 360) - 180 for a in ang]
        rad = [math.hypot(p[0] - M.CX, p[1] - M.CY) for p in pts]
        r0 = min(rad) - margin
        r1 = r_out if r_out else M.R_BOARD - EDGE_CLR - STROKE
        # angular margin per courtyard point (margin / its own radius): the frame edge keeps `margin` from
        # every point, not more (the inner radius would over-widen the sector at the rim)
        a0 = min(a - math.degrees(margin / r) for a, r in zip(ang, rad))
        a1 = max(a + math.degrees(margin / r) for a, r in zip(ang, rad))
        am = (a0 + a1) / 2
        tc = dc = None
        if mode == "band" and title:
            band = gap + th + ((inner + dh) if desc else 0) + gap
            R0 = r0
            r0 = R0 - band
            tc = M.polar(R0 - gap - th / 2, am)
            if desc:
                dc = M.polar(R0 - gap - th - inner - dh / 2, am)
        if r_in is not None:            # common inner radius (one ring for all rim groups of a side)
            r0 = min(r0, r_in)
        n = max(8, int((a1 - a0) / 2))
        poly = [M.polar(r1, a0 + (a1 - a0) * k / n) for k in range(n + 1)] +                [M.polar(r0, a1 - (a1 - a0) * k / n) for k in range(n + 1)]
        if mode == "scan" and title:
            tc, dc = self._scan_text(side, poly, title, desc, pref or M.polar((r0 + r1) / 2, am), members)
        return self._draw_planned(side, poly, title, desc, tc, dc, members, sector=(r0, r1, a0, a1))

    def plan_orect(self, side, anchor, members, title, desc=None, margin=0.45, grow=(0, 0, 0, 0), pref=None):
        """Rectangle in the anchor connector's own frame (bottom rim groups that sit at an angle): the members'
        courtyards + margin, grown by `grow` (local -x, -y, +x, +y, mm) to make room for the title, which goes
        upright to the free spot inside nearest `pref` (default: the rectangle centre)."""
        ox, oy, u, v, _ = self.frame_of(anchor)
        pts = [p for m in members for p in self.extent(m)]
        lx = [(p[0] - ox) * u[0] + (p[1] - oy) * u[1] for p in pts]
        ly = [(p[0] - ox) * v[0] + (p[1] - oy) * v[1] for p in pts]
        X0, X1 = min(lx) - margin - grow[0], max(lx) + margin + grow[2]
        Y0, Y1 = min(ly) - margin - grow[1], max(ly) + margin + grow[3]
        L = lambda a, b: (ox + a * u[0] + b * v[0], oy + a * u[1] + b * v[1])
        poly = [L(X0, Y0), L(X1, Y0), L(X1, Y1), L(X0, Y1)]
        lim = M.R_BOARD - EDGE_CLR - STROKE
        if any(math.hypot(p[0] - M.CX, p[1] - M.CY) > lim for p in poly):
            poly = self._clip_circle(poly, lim)
        tc = dc = None
        if title:
            c = L((X0 + X1) / 2, (Y0 + Y1) / 2)
            tc, dc = self._scan_text(side, poly, title, desc, pref or c, members)
        return self._draw_planned(side, poly, title, desc, tc, dc, members)

    @staticmethod
    def _inside(poly, x, y):
        c = False
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[i - 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c

    def _scan_text(self, side, poly, title, desc, pref, members, inset=0.35):
        """Free spot for an upright title (+ description under it) fully inside poly, nearest pref."""
        th, dh, inner = 1.0, 0.8, 0.4
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        for with_desc in ((True, False) if desc else (False,)):
            tw = self.width(title, th, True)
            dw = self.width(desc, dh, False) if with_desc else 0
            W = max(tw, dw) / 2 + inset
            H0 = th / 2 + inset
            H1 = (th / 2 + inner + dh + inset) if with_desc else H0
            cands = []
            x = min(xs)
            while x <= max(xs):
                y = min(ys)
                while y <= max(ys):
                    if all(self._inside(poly, x + dx, y + dy) for dx in (-W, 0, W) for dy in (-H0, H1)):
                        cands.append((math.hypot(x - pref[0], y - pref[1]), x, y))
                    y += 0.25
                x += 0.25
            cands.sort()
            for _, x, y in cands[:4000]:
                t = self._text(title, x, y, side, th, True, readable(0, side))
                ts = [t]
                d = None
                if with_desc:
                    d = (x, y + th / 2 + inner + dh / 2)
                    ts.append(self._text(desc, d[0], d[1], side, dh, False, readable(0, side)))
                if not any(self.conflicts(q, side) for q in ts) and self._texts_ok(ts, [], side):
                    return (x, y), d
        self.report.append("PLAN sector %s: no room for its title" % title)
        return None, None

    def _draw_planned(self, side, poly, title, desc, tc, dc, members, sector=None):
        segs = self._poly(side, poly, title)
        hits = self._pad_hits(segs, side, members)
        if hits:
            self.report.append("PLAN frame %s crosses %s" % (title, hits[:6]))
        texts = []
        if tc and title:
            texts.append(self._text(title, tc[0], tc[1], side, 1.0, True, readable(0, side)))
            if dc and desc:
                texts.append(self._text(desc, dc[0], dc[1], side, 0.8, False, readable(0, side)))
            for t in texts:
                c = self.conflicts(t, side)
                if c:
                    self.report.append("PLAN text %r: %s" % (t.GetText(), c[:6]))
        for sh in segs:
            self.b.Add(sh)
            self._accept(sh, side, "frame", title)
            fab = sh.Duplicate()
            fab.SetLayer(FAB[side])
            self.b.Add(fab)
        for t, kind in zip(texts, ("title", "desc")):
            self.b.Add(t)
            self._accept(t, side, kind, t.GetText())
        self.frames.append({"side": side, "title": title, "poly": poly, "members": list(members),
                            "sector": sector})
        return poly

    # ------------------------------------------------------------ reference designators
    def refdes(self, on_silk, size=0.8, fab_size=0.5):
        """Silk refdes for parts where on_silk(ref) is true and a free spot next to the part exists (along the
        part's long side: above / below / left / right in its frame); all others only on the fab layer.
        Fab refdes: uniform size, centred, readable."""
        placed, fab_only = [], []
        for ref, fp in sorted(self.fps.items()):
            if ref not in self.P.pos or ref.startswith(("H", "FID")):
                fp.Reference().SetVisible(False)
                continue
            x, y, rot, side = self.P.pos[ref]
            bb = self.G[ref][0]
            w, h = bb[2] - bb[0], bb[3] - bb[1]
            cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
            # fab: uniform, at the part centre, along its long side
            for it in fp.GraphicalItems():
                if isinstance(it, pcbnew.PCB_TEXT) and it.GetText() == "${REFERENCE}":
                    it.SetTextSize(V(fab_size, fab_size))
                    it.SetTextThickness(MM(0.08))
                    it.SetPosition(V(*_xform((cx, cy), x, y, rot, side)))
                    d = rot if w >= h else rot + 90
                    it.SetTextAngleDegrees(readable(d, side))
            rf = fp.Reference()
            rf.SetVisible(False)
            if not on_silk(ref):
                fab_only.append(ref)
                continue
            d_long = rot if w >= h else rot + 90
            g = 0.25 + size / 2
            local = [((cx, bb[1] - g), d_long if w >= h else d_long), ((cx, bb[3] + g), d_long),
                     ((bb[0] - g, cy), d_long), ((bb[2] + g, cy), d_long)] if w >= h else \
                    [((bb[0] - g, cy), d_long), ((bb[2] + g, cy), d_long), ((cx, bb[1] - g), d_long),
                     ((cx, bb[3] + g), d_long)]
            ok = False
            for (lx, ly), d in local:
                # keep the text clear of the part along its length too: shift out by half the text height
                px, py = _xform((lx, ly), x, y, rot, side)
                rf.SetLayer(SILK[side])
                rf.SetTextSize(V(size, size))
                rf.SetTextThickness(MM(STROKE))
                rf.SetKeepUpright(False)
                rf.SetMirrored(side == "bottom")
                rf.SetTextAngleDegrees(readable(d, side))
                rf.SetPosition(V(px, py))
                rf.SetVisible(True)
                probe = self._text(ref, px, py, side, size, False, readable(d, side))
                if not self.conflicts(probe, side, own=(ref,)):
                    self._accept(probe, side, "refdes", ref)
                    ok = True
                    break
            if ok:
                placed.append(ref)
            else:
                rf.SetVisible(False)
                fab_only.append(ref)
        return placed, fab_only

    # ------------------------------------------------------------ final check of everything on silk
    def check(self):
        """Re-check every accepted silk text against everything else; returns the list of problems."""
        probs = []
        for side in ("top", "bottom"):
            items = list(self.items[side])
            lim = M.R_BOARD - EDGE_CLR + 0.01
            for i, (sh, bb, kind, name) in enumerate(items):
                corners = [(pcbnew.ToMM(x), pcbnew.ToMM(y)) for x in (bb.GetLeft(), bb.GetRight())
                           for y in (bb.GetTop(), bb.GetBottom())]
                if kind == "frame":
                    for csh, cbb, cname in self.copper[side]:
                        if self._bbox_hit(bb, cbb, PAD_CLR - 0.01) and sh.Collide(csh, MM(PAD_CLR - 0.01)):
                            probs.append("%s: frame '%s' crosses pad %s" % (side, name, cname))
                    # a segment's ends are one diagonal of its bbox (shrunk by half the stroke)
                    h = STROKE / 2
                    l_, r_ = pcbnew.ToMM(bb.GetLeft()) + h, pcbnew.ToMM(bb.GetRight()) - h
                    t_, b_ = pcbnew.ToMM(bb.GetTop()) + h, pcbnew.ToMM(bb.GetBottom()) - h
                    rr = lambda p: math.hypot(p[0] - M.CX, p[1] - M.CY)
                    worst = min(max(rr((l_, t_)), rr((r_, b_))), max(rr((l_, b_)), rr((r_, t_))))
                    for fsh, fbb, fname, is_text in self.fpsilk[side]:
                        if self._bbox_hit(bb, fbb, 0.0) and sh.Collide(fsh, 0):
                            probs.append("%s: frame '%s' crosses footprint silk of %s" % (side, name, fname))
                    if worst > lim:
                        probs.append("%s: frame '%s' in the edge keep-out" % (side, name))
                    continue
                if any(math.hypot(x - M.CX, y - M.CY) > lim for x, y in corners):
                    probs.append("%s: %s '%s' in the edge keep-out" % (side, kind, name))
                for csh, cbb, cname in self.copper[side]:
                    if self._bbox_hit(bb, cbb, PAD_CLR - 0.01) and sh.Collide(csh, MM(PAD_CLR - 0.01)):
                        probs.append("%s: %s '%s' on pad %s" % (side, kind, name, cname))
                for j, (sh2, bb2, kind2, name2) in enumerate(items):
                    if j == i or (kind2 == "refdes" and kind == "refdes" and j < i):
                        continue
                    if self._bbox_hit(bb, bb2, 0.0) and sh.Collide(sh2, 0):
                        probs.append("%s: %s '%s' overlaps %s '%s'" % (side, kind, name, kind2, name2))
        return probs
