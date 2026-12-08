"""Print local pad positions + nets of parts (KiCad python): python padmap.py <netlist> REF [REF ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import netlist
from fpsize import load_fp

comps, nets = netlist.load(sys.argv[1])
pn = {(r, p): n for n, nodes in nets.items() for r, p in nodes}
for ref in sys.argv[2:]:
    fp = load_fp(comps[ref]["footprint"])
    print(ref, comps[ref]["value"], comps[ref]["footprint"])
    for p in sorted(fp.Pads(), key=lambda p: (p.GetNumber().zfill(3))):
        q = p.GetPosition(); s = p.GetSize()
        print("   %-3s (%6.2f, %6.2f) %4.2fx%4.2f %s" % (p.GetNumber(), pcbnew.ToMM(q.x), pcbnew.ToMM(q.y),
              pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pn.get((ref, p.GetNumber()), "")))
