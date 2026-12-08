"""Placement review helper: for every IC, list caps/resistors that share a
non-GND net with one of its pins and the pad-to-pad distance."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
fps = {f.GetReference(): f for f in b.GetFootprints()}
def pads(f):
    return [(p.GetNumber(), p.GetNetname(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in f.Pads()]
ics = [r for r in fps if r[0] == 'U' or r.startswith('Q') or r.startswith('D') or r.startswith('J') or r.startswith('F')]
for r in sorted(ics):
    f = fps[r]
    side = 'B' if f.IsFlipped() else 'F'
    print(f"\n{r} {f.GetValue()} {side} ({pcbnew.ToMM(f.GetPosition().x):.1f},{pcbnew.ToMM(f.GetPosition().y):.1f}) rot {f.GetOrientationDegrees():.0f}")
    for num, net, x, y in pads(f):
        if not net or net in ('GND',) or net.startswith('unconnected'):
            continue
        hits = []
        for o, g in fps.items():
            if o == r or o[0] not in 'CRLF' or o.startswith('FID'): continue
            for n2, net2, x2, y2 in pads(g):
                if net2 == net:
                    hits.append((math.hypot(x2-x, y2-y), o, g.GetValue(), 'B' if g.IsFlipped() else 'F'))
        if hits:
            hits.sort()
            print(f"  pin {num:>3} {net:<22} " + ", ".join(f"{o}({v},{s}) {d:.1f}" for d, o, v, s in hits[:4]))
