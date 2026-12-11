"""RocketX logo on the boards (KiCad 9 python + opencv).

    python logo.py footprint            lib/art/rocketx_logo.png -> lib/RocketX.pretty/RocketX_Logo_<w>mm.kicad_mod
    python logo.py place                put the logo footprints on power_io, core and rf (PLACES below), then check
    python logo.py check                clearance of the logos to holes, exposed pads, other silk, board edge

The logo is a filled hexagon with the white rocket strokes knocked out: every non-white pixel (red fill and black
outline) becomes silkscreen, the white strokes stay bare solder mask. Polygons with holes are fractured the same way
KiCad's image converter does it. The footprints are board-only (no schematic symbol, not in BOM / CPL), so parity
and the JLC exports ignore them.
"""
import os
import re
import sys
import tempfile

import cv2
import numpy as np
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
AV = os.path.normpath(os.path.join(HERE, "..", ".."))
PNG = os.path.join(AV, "lib", "art", "rocketx_logo.png")
LIB = os.path.join(AV, "lib", "RocketX.pretty")
SIZES = (9.0, 11.0, 12.0)          # logo widths in mm (hexagon corner to corner)

# board, side, logo width, centre (x, y) mm, extra moves {text-start: (x, y)}
PLACES = [
    ("power_io", "bottom", 12.0, (100.6, 96.4), {"RocketX Power/IO rev B": (100.0, 107.4)}),
    ("core", "bottom", 9.0, (84.3, 116.2), {}),
    ("rf", "bottom", 11.0, (100.0, 117.6), {"RocketX RF rev A\\n": (100.0, 125.6)}),
]


def name(w):
    return f"RocketX_Logo_{w:g}mm"


def contours(width_mm):
    img = cv2.imread(PNG, cv2.IMREAD_COLOR)
    ink = (img.min(axis=2) < 170).astype(np.uint8) * 255           # red fill + black outline
    ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    x, y, w, h = cv2.boundingRect(cv2.findNonZero(ink))
    s = width_mm / w
    cx, cy = x + w / 2, y + h / 2
    cs, hier = cv2.findContours(ink, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    eps = 0.02 / s                                                  # 20 um chord error
    polys = []                                                      # (outline, [holes]) in mm
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1 or cv2.contourArea(c) * s * s < 0.02:
            continue
        def mm(cc):
            a = cv2.approxPolyDP(cc, eps, True).reshape(-1, 2)
            return [(float((px - cx) * s), float((py - cy) * s)) for px, py in a]
        holes, j = [], hier[0][i][2]
        while j != -1:
            if cv2.contourArea(cs[j]) * s * s >= 0.02:
                holes.append(mm(cs[j]))
            j = hier[0][j][0]
        polys.append((mm(c), holes))
    return polys, h * s


def footprint(width_mm):
    polys, height = contours(width_mm)
    ps = pcbnew.SHAPE_POLY_SET()
    for outline, holes in polys:
        ps.NewOutline()
        for x, y in outline:
            ps.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        for hole in holes:
            k = ps.NewHole()
            for x, y in hole:
                ps.Append(pcbnew.FromMM(x), pcbnew.FromMM(y), ps.OutlineCount() - 1, k)
    ps.Simplify()
    ps.Fracture()
    n = name(width_mm)
    out = [f'(footprint "{n}"', '\t(version 20241229)', '\t(generator "rocketx_logo")', '\t(layer "F.Cu")',
           f'\t(descr "RocketX logo, {width_mm:g} x {height:.1f} mm, silkscreen knock-out")',
           '\t(tags "logo graphic")', '\t(attr board_only exclude_from_pos_files exclude_from_bom)',
           '\t(property "Reference" "LOGO**" (at 0 0 0) (layer "F.SilkS") (hide yes)'
           ' (effects (font (size 1 1) (thickness 0.15))))',
           f'\t(property "Value" "{n}" (at 0 {height / 2 + 1:.2f} 0) (layer "F.Fab") (hide yes)'
           ' (effects (font (size 1 1) (thickness 0.15))))']
    for k in range(ps.OutlineCount()):
        ol = ps.Outline(k)
        pts = " ".join(f"(xy {pcbnew.ToMM(ol.CPoint(i).x):.4f} {pcbnew.ToMM(ol.CPoint(i).y):.4f})"
                       for i in range(ol.PointCount()))
        out.append(f'\t(fp_poly (pts {pts}) (stroke (width 0) (type solid)) (fill yes) (layer "F.SilkS"))')
    out.append(')')
    path = os.path.join(LIB, n + ".kicad_mod")
    open(path, "w", newline="\n").write("\n".join(out) + "\n")
    print(path, f"{width_mm:g} x {height:.2f} mm, {ps.OutlineCount()} polys")


def _blocks(text, head):
    """(start, end) of every top-level s-expression block in a .kicad_pcb that starts with `head`."""
    out, i = [], 0
    while (i := text.find("\n\t" + head, i)) != -1:
        j, depth = i + 2, 0
        while True:
            c = text[j]
            depth += c == "("
            depth -= c == ")"
            j += 1
            if depth == 0:
                break
        out.append((i, j))
        i = j
    return out


def place():
    """Edits the board files as text (only the logo block and moved texts change), so a re-save by this KiCad
    build doesn't reorder the whole file."""
    for board, side, w, (x, y), moves in PLACES:
        path = os.path.join(AV, board, board + ".kicad_pcb")
        text = open(path, newline="").read()
        for a, e in reversed(_blocks(text, '(footprint "RocketX:RocketX_Logo')):
            text = text[:a] + text[e:]
        b = pcbnew.BOARD()
        fp = pcbnew.FootprintLoad(LIB, name(w))
        fp.SetReference("LOGO1")
        fp.SetFPID(pcbnew.LIB_ID("RocketX", name(w)))
        b.Add(fp)
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        if side == "bottom":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        with tempfile.TemporaryDirectory() as td:
            tmp = os.path.join(td, "logo.kicad_pcb")
            b.Save(tmp)
            t = open(tmp).read()
        a, e = _blocks(t, '(footprint "RocketX:RocketX_Logo')[0]
        blk = t[a:e]
        k = text.rfind("\n\t(embedded_fonts")
        text = text[:k] + blk + text[k:]
        for start, (tx, ty) in moves.items():
            k = text.index('(gr_text "' + start)
            m = re.compile(r"\(at [-\d.]+ [-\d.]+").search(text, k)
            text = text[:m.start()] + f"(at {tx:g} {ty:g}" + text[m.end():]
        open(path, "w", newline="").write(text)
        print(board, side, name(w), x, y)


def check():
    """Clearance of each placed logo to holes, exposed copper on its side, other silk and the board edge (mm).
    KiCad's DRC has silk_over_copper as a warning only, and open thermal-via holes need their own look."""
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union

    def shp(item, layer):
        ps = pcbnew.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(ps, layer, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
        return unary_union([Polygon([(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y))
                                     for i in range(o.PointCount())]).buffer(0)
                            for o in (ps.Outline(k) for k in range(ps.OutlineCount()))])

    ok = True
    for board, side, *_ in PLACES:
        b = pcbnew.LoadBoard(os.path.join(AV, board, board + ".kicad_pcb"))
        silk, mask = (pcbnew.B_SilkS, pcbnew.B_Mask) if side == "bottom" else (pcbnew.F_SilkS, pcbnew.F_Mask)
        logo, near = None, []
        for fp in b.GetFootprints():
            if fp.GetReference() == "LOGO1":
                logo = unary_union([shp(g, silk) for g in fp.GraphicalItems()])
                continue
            for pad in fp.Pads():
                if pad.GetDrillSizeX() > 0:
                    p = pad.GetPosition()
                    near.append((0.3, f"hole {fp.GetReference()}.{pad.GetNumber()}",
                                 Point(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)).buffer(pcbnew.ToMM(pad.GetDrillSizeX()) / 2)))
                if pad.IsOnLayer(mask):
                    near.append((0.15, f"pad {fp.GetReference()}.{pad.GetNumber()}", shp(pad, mask)))
            for g in fp.GraphicalItems():
                if g.GetLayer() == silk:
                    near.append((0.15, f"silk {fp.GetReference()}", shp(g, silk)))
        for d in b.GetDrawings():
            if d.GetLayer() in (silk, mask, pcbnew.Edge_Cuts):
                lim = 0.6 if d.GetLayer() == pcbnew.Edge_Cuts else 0.15
                near.append((lim, f"{d.GetLayerName()} {getattr(d, 'GetText', lambda: '')()[:20]!r}", shp(d, d.GetLayer())))
        for t in b.GetTracks():
            if isinstance(t, pcbnew.PCB_VIA) and not t.IsTented(mask):         # tented vias may carry silk
                p = t.GetPosition()
                near.append((0.3, "via hole", Point(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)).buffer(pcbnew.ToMM(t.GetDrill()) / 2)))
        worst = sorted((logo.distance(g) - lim, logo.distance(g), n) for lim, n, g in near if not g.is_empty)[:3]
        bad = [w for w in worst if w[0] < 0]
        ok &= not bad
        print(board, "OK" if not bad else "TOO CLOSE", [(round(d, 2), n) for _, d, n in worst])
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["footprint"]:
        for w in SIZES:
            footprint(w)
    elif sys.argv[1:] == ["place"]:
        place()
        sys.exit(0 if check() else 1)
    elif sys.argv[1:] == ["check"]:
        sys.exit(0 if check() else 1)
    else:
        print(__doc__)
