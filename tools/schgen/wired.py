"""Helpers for hand-wired schematic blocks (support parts next to their pin, joined by real wires).

Conventions (Ben's drawing rules): power symbols point up, GND points down, net labels only between blocks.
All coordinates are absolute sheet coordinates in mm (y down) on the 1.27 mm grid.
"""
import lib
import sch
from sch import snap


def _term(net):
    """Pin net for Sheet.place: power nets and hierarchical labels keep their own terminal, everything else is
    wire-only ('~'), so the caller draws the wire."""
    if net == "NC" or net in sch.POWER or net.startswith("^") or net.startswith("~") or net.startswith("="):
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

    def flag(self, net, x, y):
        """PWR_FLAG sitting directly on a wire end at (x, y) of net `net`."""
        x, y = snap(x), snap(y)
        sch._counters["#FLG"] += 1
        ref = "#FLG%03d" % sch._counters["#FLG"]
        self.s._symbol("power:PWR_FLAG", ref, x, y, 0, 1, {"Reference": ref, "Value": "PWR_FLAG"}, in_bom=False,
                       hide_ref=True)
        self.s.intent.append(("#FLG", ref, self.s.netkey(net)))

    def label(self, net, x, y, right=True):
        """Local net label at a wire end; text runs to the right (or left)."""
        self.s.label(net, snap(x), snap(y), 0 if right else 180)
        self.s.local_nets[net] = self.s.local_nets.get(net, 0) + 1

    def hlabel(self, name, x, y, shape="bidirectional", right=True):
        self.s.hlabel(name, snap(x), snap(y), 0 if right else 180, shape)
        self.s.hlabels[name] = shape

    # ---------- parts ----------
    def part(self, ref, part, x, y, conns, **kw):
        """Place any part. Nets are wire-only (caller draws the wire) unless: '^hlabel' / 'NC' / '=NET' (label),
        or a power net on a pin that points up (GND: down) - those get their symbol directly at the stub end."""
        import math
        rot, mirror, unit = kw.get("rot", 0), kw.get("mirror"), kw.get("unit", 1)
        pins = lib.pins(part["lib_id"], unit)
        c = {}
        for k, v in conns.items():
            if v in sch.POWER:
                out = (pins[k][2] + 180 + rot) % 360
                if mirror == "y":
                    out = (180 - out) % 360
                ok = (v == "GND" and out == 270) or (v != "GND" and out == 90)
                c[k] = v if ok else "~" + v
            else:
                c[k] = _term(v)
        self.s.place(ref, part, snap(x), snap(y), c, **kw)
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

    def h(self, ref, part, xleft, y, left, right, fields="split", **kw):
        """Horizontal 2-pin part whose LEFT stub end is at (xleft, y). Returns (left_end, right_end).
        fields: 'split' (ref above, value below), 'above' or 'below' (both on one side)."""
        rot = kw.pop("rot", None)
        if rot is None:
            rot = 90 if part["lib_id"] in ("Device:R", "Device:C", "Device:L", "Device:Fuse", "Device:Polyfuse") else 0
        pos = self._two(part, rot)
        (n_l, (lx, ly)), (n_r, (rx, ry)) = sorted(pos.items(), key=lambda kv: kv[1][0])
        xc = snap(xleft - lx + 2.54)
        self.part(ref, part, xc, y, {n_l: left, n_r: right}, rot=rot, **kw)
        d = 2.54 if rot != 0 and part["lib_id"] != "Device:C" else 3.81
        ry, vy = {"split": (y - d, y + d), "above": (y - d - 2.54, y - d), "below": (y + d, y + d + 2.54)}[fields]
        self.s.move_field(ref, "Reference", xc, ry)
        self.s.move_field(ref, "Value", xc, vy)
        return (snap(xleft), snap(y)), (snap(xc + rx + 2.54), snap(y))

    def cap_down(self, ref, part, x, y, net, gnd="GND", **kw):
        """Part from a node on a horizontal wire at (x, y) down to GND (or another net)."""
        return self.v(ref, part, x, y, net, gnd, **kw)

    def pullup(self, ref, part, x, y, rail, net, **kw):
        """Part from a power rail (symbol pointing up) down to the node at (x, y)."""
        return self.v(ref, part, x, y - 15.24, rail, net, **kw)

    def caps(self, x, y, items, net, pitch=10.16, **kw):
        """Hang several parts from a horizontal rail node row starting at x (to the right). Returns next free x."""
        top = net if net.startswith("~") else "~" + net
        for ref, part in items:
            self.v(ref, part, x, y, top, "GND", **kw)
            x += pitch
        return x

    def hcap_gnd(self, ref, part, x, y, net, right=True, dx=7.62, **kw):
        """Decoupling cap hanging UPRIGHT from the node (x, y): short wire sideways (dx) to the cap top, cap down to a
        GND symbol pointing down. Needs ~20 mm free below the node. Returns (top, bottom) stub ends."""
        xc = snap(x + dx if right else x - dx)
        self.path((x, y), (xc, y))
        return self.v(ref, part, xc, y, net, "GND", label_side="right" if right else "left", **kw)

    def rail_cap(self, ref, part, pin_end, net, right=True, up=20.32, **kw):
        """Supply pin pointing up: wire up by `up` to the power symbol, decoupling cap hanging upright beside it."""
        x, y = pin_end
        n = net.lstrip("~")
        self.path((x, y), (x, y - up))
        self.pwr(n, x, y - up)
        return self.hcap_gnd(ref, part, x, y - up, "~" + n, right=right, **kw)
