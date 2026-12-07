"""Helpers for hand-wired schematic blocks (support parts next to their pin, joined by real wires).

Conventions (Ben's drawing rules): power symbols point up, GND points down, net labels only between blocks.
All coordinates are absolute sheet coordinates in mm (y down) on the 1.27 mm grid.
"""
import lib
import sch
from sch import snap

POWER = sch.POWER


def _term(net):
    """Pin net for Sheet.place: power nets and hierarchical labels keep their own terminal, everything else is
    wire-only ('~'), so the caller draws the wire."""
    if net == "NC" or net in POWER or net.startswith("^") or net.startswith("~") or net.startswith("="):
        return net[1:] if net.startswith("=") else net
    return "~" + net


class W:
    def __init__(self, s):
        self.s = s

    # ---------- primitives ----------
    def path(self, *pts):
        pts = [(snap(x), snap(y)) for x, y in pts]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if (x1, y1) != (x2, y2):
                assert x1 == x2 or y1 == y2, "diagonal wire %s" % ((x1, y1, x2, y2),)
                self.s.wire(x1, y1, x2, y2)

    def gnd(self, x, y, text=True):
        self.s.power("GND", snap(x), snap(y), 270, hide_value=not text)

    def pwr(self, net, x, y):
        self.s.power(net, snap(x), snap(y), 90)

    def label(self, net, x, y, right=True):
        """Local net label at a wire end; text runs to the right (or left)."""
        self.s.label(net, snap(x), snap(y), 0 if right else 180)
        self.s.local_nets[net] = self.s.local_nets.get(net, 0) + 1

    def hlabel(self, name, x, y, shape="bidirectional", right=True):
        self.s.hlabel(name, snap(x), snap(y), 0 if right else 180, shape)
        self.s.hlabels[name] = shape

    # ---------- parts ----------
    def part(self, ref, part, x, y, conns, **kw):
        """Place any part; nets are wire-only unless power/GND/^hlabel/NC ('=NET' forces a normal label)."""
        self.s.place(ref, part, snap(x), snap(y), {k: _term(v) for k, v in conns.items()}, **kw)
        return dict(self.s.ends)

    def _two(self, part, rot):
        pins = lib.pins(part["lib_id"], 1)
        pos = {n: lib.xform(p[0], p[1], rot) for n, p in pins.items()}
        return pos

    def v(self, ref, part, x, ytop, top, bot, top_pin=None, label_side="right", **kw):
        """Vertical 2-pin part whose UPPER stub end is at (x, ytop). Returns (upper_end, lower_end).
        Diodes/LEDs: pass rot (270 = pin 1 (K) on top, 90 = pin 2 on top)."""
        rot = kw.pop("rot", 0)
        pos = self._two(part, rot)
        (n_top, (tx, ty)), (n_bot, (bx, by)) = sorted(pos.items(), key=lambda kv: kv[1][1])
        assert abs(tx) < 0.01 and abs(bx) < 0.01, "%s is not vertical at rot %s" % (ref, rot)
        yc = snap(ytop - ty + 3.81)
        e = self.part(ref, part, x, yc, {n_top: top, n_bot: bot}, rot=rot, **kw)
        if label_side:
            side = -1 if label_side == "left" else 1
            just = "right" if side < 0 else "left"
            self.s.move_field(ref, "Reference", x + side * 2.54, yc - 1.27, just)
            self.s.move_field(ref, "Value", x + side * 2.54, yc + 1.27, just)
        return (x, snap(ytop)), (x, snap(ytop + 15.24))

    def h(self, ref, part, xleft, y, left, right, **kw):
        """Horizontal 2-pin part whose LEFT stub end is at (xleft, y). Returns (left_end, right_end)."""
        rot = kw.pop("rot", None)
        if rot is None:
            rot = 90 if part["lib_id"] in ("Device:R", "Device:C", "Device:L", "Device:Fuse", "Device:Polyfuse") else 0
        pos = self._two(part, rot)
        (n_l, (lx, ly)), (n_r, (rx, ry)) = sorted(pos.items(), key=lambda kv: kv[1][0])
        xc = snap(xleft - lx + 2.54)
        self.part(ref, part, xc, y, {n_l: left, n_r: right}, rot=rot, **kw)
        self.s.move_field(ref, "Reference", xc, y - 2.54)
        self.s.move_field(ref, "Value", xc, y + 2.54 if rot != 0 else y + 3.81)
        return (snap(xleft), snap(y)), (snap(xc + rx + 2.54), snap(y))

    def cap_down(self, ref, part, x, y, net, gnd="GND", **kw):
        """Part from a node on a horizontal wire at (x, y) down to GND (or another net)."""
        return self.v(ref, part, x, y, net, gnd, **kw)

    def pullup(self, ref, part, x, y, rail, net, **kw):
        """Part from a power rail (symbol pointing up) down to the node at (x, y)."""
        return self.v(ref, part, x, y - 15.24, rail, net, **kw)
