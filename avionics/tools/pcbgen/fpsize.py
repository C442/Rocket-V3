"""Print footprint courtyard sizes for every component of a netlist (run with KiCad python)."""
import sys, os, pcbnew
sys.path.insert(0, os.path.dirname(__file__))
import netlist
KI = os.environ.get("KICAD9_FOOTPRINT_DIR", r"C:\Users\liesb\AppData\Local\Programs\KiCad\9.0\share\kicad\footprints")
ROCKETX = os.path.join(os.path.dirname(__file__), "..", "..", "lib", "RocketX.pretty")


def libpath(lib):
    return ROCKETX if lib == "RocketX" else os.path.join(KI, lib + ".pretty")


def load_fp(fpid):
    lib, name = fpid.split(":")
    return pcbnew.FootprintLoad(libpath(lib), name)


if __name__ == "__main__":
    comps, nets = netlist.load(sys.argv[1])
    seen = {}
    for ref, c in sorted(comps.items()):
        fp = c["footprint"]
        if fp not in seen:
            m = load_fp(fp)
            bb = None
            for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                s = m.GetCourtyard(lay)
                if s.OutlineCount():
                    bb = s.BBox()
            if bb is None:
                bb = m.GetBoundingBox(False)
            seen[fp] = (pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()), m.HasThroughHolePads() if hasattr(m,'HasThroughHolePads') else None)
    for fp, (w, h, th) in sorted(seen.items(), key=lambda kv: -kv[1][0] * kv[1][1]):
        refs = [r for r, c in comps.items() if c["footprint"] == fp]
        print("%6.2f x %6.2f  %-3d %s  %s" % (w, h, len(refs), fp, ",".join(sorted(refs))[:80]))
