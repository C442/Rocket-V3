"""Engineering change: bring an existing, routed board in line with its schematic netlist without re-placing it.

Run with KiCad 9 python:  python eco.py <board.kicad_pcb> <netlist.net> [--dry]

- adds footprints that are in the netlist but not on the board (parked to the right of the board, fields and
  symbol path set, 3D model copied from a placed footprint with the same footprint id),
- re-assigns every pad to its netlist net (new nets are created),
- copper that carried a net which no longer exists, or whose pads all moved to one new net, follows that pad
  (tracks, vias and zones are renamed as one connected cluster; a renamed via that only touched a plane of
  its old net is deleted),
- prints what changed. Tracks whose pads now belong to DIFFERENT nets are reported and deleted (rip-up), so
  the ratsnest shows what needs routing again.
"""
import os
import sys
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "schgen"))
import netlist  # noqa: E402
import stack_mech as M  # noqa: E402
from fpsize import load_fp  # noqa: E402

MM = pcbnew.FromMM


def main(pcbfile, netfile, dry=False):
    b = pcbnew.LoadBoard(pcbfile)
    comps, nets = netlist.load(netfile)
    comps = {r: c for r, c in comps.items() if c["footprint"]}
    padnet = {(r, p): n for n, nodes in nets.items() for r, p in nodes}
    have = {fp.GetReference(): fp for fp in b.GetFootprints()}
    nis = {}

    def ni(name):
        if name not in nis:
            n = b.FindNet(name)
            if n is None:
                n = pcbnew.NETINFO_ITEM(b, name)
                b.Add(n)
                print("new net", name)
            nis[name] = n
        return nis[name]

    # ---- 1. new footprints, parked off-board
    ox, oy = M.CX + M.R_BOARD + 10, M.CY - M.R_BOARD
    for ref in sorted(set(comps) - set(have)):
        c = comps[ref]
        fp = load_fp(c["footprint"])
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
        twin = next((f for f in have.values() if f.GetFPIDAsString() == c["footprint"]), None)
        if twin is not None:
            fp.Models().clear()
            for m in twin.Models():
                fp.Models().push_back(m)
        rf = fp.Reference()
        rf.SetLayer(pcbnew.F_Fab)
        rf.SetTextSize(pcbnew.VECTOR2I(MM(0.5), MM(0.5)))
        rf.SetTextThickness(MM(0.08))
        fp.Value().SetVisible(False)
        fp.SetPosition(pcbnew.VECTOR2I(MM(ox), MM(oy)))
        rf.SetPosition(fp.GetPosition())
        oy += 5
        b.Add(fp)
        have[ref] = fp
        print("added", ref, c["footprint"])
    have = {fp.GetReference(): fp for fp in b.GetFootprints()}      # fresh wrappers after b.Add
    for ref in sorted(set(have) - set(comps)):
        if not ref.startswith("FID") and not ref.startswith("H"):
            print("WARNING: on board but not in netlist:", ref)
    # ---- 2. field updates (value / MPN / LCSC) for existing parts
    for ref, c in comps.items():
        fp = have[ref]
        if fp.GetValue() != c["value"]:
            print("value", ref, fp.GetValue(), "->", c["value"])
            fp.SetValue(c["value"])
        for k in ("Manufacturer", "MPN", "LCSC", "Description"):
            v = c["fields"].get(k)
            if v and fp.GetFieldText(k) != v:
                fp.SetField(k, v)
                f = fp.GetFieldByName(k)
                if f:
                    f.SetVisible(False)
    # ---- 3. pad nets
    moved = defaultdict(set)          # old net -> {new nets}
    changed_pads = []
    for ref, fp in have.items():
        for pad in fp.Pads():
            want = padnet.get((ref, pad.GetNumber()), "")
            old = pad.GetNetname()
            if want and old != want:
                moved[old].add(want)
                changed_pads.append((pad, old, want))
                pad.SetNet(ni(want))
            elif not want and old and ref in comps and pad.GetNumber():
                print("pad has no net now:", ref, pad.GetNumber(), old)
                pad.SetNet(b.FindNet(""))
    for pad, old, want in changed_pads:
        print("pad %s.%s  %s -> %s" % (pad.GetParentFootprint().GetReference(), pad.GetNumber(), old, want))
    # ---- 4. copper of changed nets: cluster by geometry, follow the pads
    still_used = {p.GetNetname() for fp in have.values() for p in fp.Pads()}
    ripped = renamed = 0
    to_remove = []
    for old, news in moved.items():
        items = [t for t in b.GetTracks() if t.GetNetname() == old]
        print("net %s: %d copper items, pads moved to %s" % (old, len(items), sorted(news)))
        if not items:
            continue
        # union-find over tracks/vias of the old net that touch each other
        parent = {id(t): id(t) for t in items}
        byid = {id(t): t for t in items}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def touches(a, c):
            if a.Type() == pcbnew.PCB_VIA_T and c.Type() == pcbnew.PCB_VIA_T:
                return False
            pa = [a.GetStart(), a.GetEnd()] if a.Type() != pcbnew.PCB_VIA_T else [a.GetPosition()]
            pc = [c.GetStart(), c.GetEnd()] if c.Type() != pcbnew.PCB_VIA_T else [c.GetPosition()]
            if a.Type() != pcbnew.PCB_VIA_T and c.Type() != pcbnew.PCB_VIA_T and a.GetLayer() != c.GetLayer():
                return False
            return any((p - q).EuclideanNorm() < 2000 for p in pa for q in pc)
        for i, a in enumerate(items):
            for c in items[i + 1:]:
                if touches(a, c):
                    ra, rc = find(id(a)), find(id(c))
                    if ra != rc:
                        parent[ra] = rc
        clusters = defaultdict(list)
        for t in items:
            clusters[find(id(t))].append(t)
        for cl in clusters.values():
            # which pads does this cluster touch (pad shape hit-test on the track ends)
            hit = set()
            for t in cl:
                pts = [t.GetStart(), t.GetEnd()] if t.Type() != pcbnew.PCB_VIA_T else [t.GetPosition()]
                for fp in have.values():
                    for pad in fp.Pads():
                        if any(pad.HitTest(p) for p in pts) and (
                                t.Type() == pcbnew.PCB_VIA_T or pad.IsOnLayer(t.GetLayer())):
                            hit.add(pad.GetNetname())
            hit.discard("")
            if hit == {old} or not hit:
                continue                      # still the old net (or floating stitching): keep
            target = hit - {old}
            if len(target) == 1 and old not in hit:
                nn = target.pop()
                for t in cl:
                    t.SetNet(ni(nn))
                renamed += len(cl)
                print("renamed %d items %s -> %s" % (len(cl), old, nn))
            else:
                print("rip-up %d items of %s (now touches %s)" % (len(cl), old, sorted(hit)))
                to_remove.extend(cl)
                ripped += len(cl)
    for t in to_remove:
        b.Remove(t)
    # zones of a net that no longer exists anywhere -> follow if unambiguous
    for z in b.Zones():
        n = z.GetNetname()
        if n and n not in still_used and n in moved and len(moved[n]) == 1:
            nn = next(iter(moved[n]))
            print("zone %s on %s -> %s" % (n, z.GetLayerName(), nn))
            z.SetNet(ni(nn))
    print("renamed %d, ripped %d copper items" % (renamed, ripped))
    if not dry:
        pcbnew.SaveBoard(pcbfile, b)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--dry" in sys.argv)
