"""Export copper geometry of a board (F, In1, In2, B) as JSON for gridroute.py.

Usage (KiCad 9 python):  python geom_export.py board.kicad_pcb out.json
"""
import json
import sys

import pcbnew

LAY = {pcbnew.F_Cu: "F", pcbnew.In1_Cu: "In1", pcbnew.In2_Cu: "In2", pcbnew.B_Cu: "B"}


def _pts(sps):
    res = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        res.append([(o.CPoint(j).x / 1e6, o.CPoint(j).y / 1e6) for j in range(o.PointCount())])
    return res


def export(b, path):
    out = {"polys": [], "segs": [], "vias": [], "holes": [], "areas": []}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            smd = p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
            for L, n in LAY.items():
                if p.IsOnLayer(L) and p.FlashLayer(L):
                    sps = pcbnew.SHAPE_POLY_SET()
                    p.TransformShapeToPolygon(sps, L, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                    for o in _pts(sps):
                        out["polys"].append([n, p.GetNetname(), smd, o])
            if p.GetDrillSize().x > 0:
                q = p.GetPosition()
                out["holes"].append([q.x / 1e6, q.y / 1e6, max(p.GetDrillSize().x, p.GetDrillSize().y) / 2e6])
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            q = t.GetPosition()
            out["vias"].append([q.x / 1e6, q.y / 1e6, t.GetWidth() / 1e6, t.GetDrill() / 1e6, t.GetNetname()])
        elif t.GetLayer() in LAY:
            out["segs"].append([LAY[t.GetLayer()], t.GetNetname(), t.GetStart().x / 1e6, t.GetStart().y / 1e6,
                                t.GetEnd().x / 1e6, t.GetEnd().y / 1e6, t.GetWidth() / 1e6])
    for z in b.Zones():
        if z.GetIsRuleArea():
            for L in z.GetLayerSet().Seq():
                if L in LAY:
                    out["areas"].append([LAY[L], z.GetDoNotAllowTracks(), z.GetDoNotAllowVias(), _pts(z.Outline())])
    json.dump(out, open(path, "w"))
    return out


if __name__ == "__main__":
    export(pcbnew.LoadBoard(sys.argv[1]), sys.argv[2])
