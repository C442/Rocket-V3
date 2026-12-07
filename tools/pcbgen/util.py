"""Placement statistics of a board (KiCad python): courtyard area per side, connector angles."""
import math, sys, os
import pcbnew
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "schgen"))
import stack_mech as M

b = pcbnew.LoadBoard(sys.argv[1])
area = {"top": 0.0, "bottom": 0.0}
n = {"top": 0, "bottom": 0}
board = math.pi * M.R_BOARD ** 2 - 4 * math.pi * (M.HOLE_KEEPOUT / 2) ** 2
for fp in b.GetFootprints():
    side = "bottom" if fp.IsFlipped() else "top"
    lay = pcbnew.B_CrtYd if side == "bottom" else pcbnew.F_CrtYd
    poly = fp.GetCourtyard(lay)
    if fp.GetReference().startswith("H"):
        continue
    a = poly.Area() / 1e12 if poly.OutlineCount() else 0
    area[side] += a
    n[side] += 1
for s in area:
    print("%-6s %3d parts  courtyard %6.0f mm2 of %4.0f mm2 usable = %2.0f %%" % (s, n[s], area[s], board, 100 * area[s] / board))
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    r = fp.GetReference()
    if r[0] == "J" and not r.startswith("JP"):
        p = fp.GetPosition()
        x, y = pcbnew.ToMM(p.x) - M.CX, M.CY - pcbnew.ToMM(p.y)
        print("%-5s %-6s r=%5.1f ang=%6.1f deg  %s" % (r, "bottom" if fp.IsFlipped() else "top", math.hypot(x, y),
                                                     math.degrees(math.atan2(y, x)) % 360, fp.GetValue()))
