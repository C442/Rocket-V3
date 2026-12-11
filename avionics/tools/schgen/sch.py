"""Schematic builder: places library symbols, connects pins with stubs + labels."""
import math
import uuid as _uuid
from sexpr import Q, dumps, find, findall
import lib

PROJECT = "power_io"
GRID = 1.27
NS = _uuid.UUID("6d5c8a52-3b8e-4c1f-9a49-2f3a8f0e0001")

# Global power nets -> power symbol lib_id
POWER = {
    "GND": "power:GND",
    "VBAT_PROT": "RocketX:VBAT_PROT",
    "VBAT_SERVO_A": "RocketX:VBAT_SERVO_A",
    "VBAT_SERVO_B": "RocketX:VBAT_SERVO_B",
    "+5V_LOGIC": "RocketX:+5V_LOGIC",
    "+3V3_EXP": "RocketX:+3V3_EXP",
    "SERVO_A": "RocketX:SERVO_A",
    "SERVO_B": "RocketX:SERVO_B",
}

_counters = {"#PWR": 0, "#FLG": 0}
ROOT_UUID = None  # set by build
_all_refs = {}


def uid(*key):
    k = "/".join(str(k) for k in key)
    if PROJECT != "power_io":
        k = PROJECT + "//" + k
    return Q(str(_uuid.uuid5(NS, k)))


def snap(v):
    return round(round(v / GRID) * GRID, 4)


def fnt(size=1.27, hide=False, justify=None, bold=False):
    f = ["font", ["size", size, size]]
    if bold:
        f.append(["bold", "yes"])
    e = ["effects", f]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


def text_width(s, size=1.27):
    return len(s) * size * 0.85 + 1.5


class Sheet:
    def __init__(self, name, title, paper="A3", page=1, comments=()):
        self.name = name
        self.title = title
        self.paper = paper
        self.page = page
        self.comments = comments
        self.uuid = uid("sheet", name)
        self.items = []
        self.libids = set()
        self.intent = []        # (ref, pin, netkey)
        self.local_nets = {}    # name -> count
        self.hlabels = {}       # name -> shape
        self.parts = []         # (ref, partinfo, dnp)
        self.inst_path = "/%s/%s" % (ROOT_UUID, self.uuid)
        self.sheet_blocks = []
        self.max_y = 0
        self.wire_pts = set()

    # ---------- primitives ----------
    def wire(self, x1, y1, x2, y2):
        self.items.append(["wire", ["pts", ["xy", x1, y1], ["xy", x2, y2]],
                           ["stroke", ["width", 0], ["type", "default"]], ["uuid", uid(self.name, "w", x1, y1, x2, y2)]])

    def label(self, name, x, y, ang):
        just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[ang]
        self.items.append(["label", Q(name), ["at", x, y, ang], ["fields_autoplaced", "yes"],
                           fnt(justify=just), ["uuid", uid(self.name, "l", name, x, y)]])

    def hlabel(self, name, x, y, ang, shape="bidirectional"):
        just = {0: "left", 180: "right", 90: "left", 270: "right"}[ang]
        self.items.append(["hierarchical_label", Q(name), ["shape", shape], ["at", x, y, ang],
                           ["fields_autoplaced", "yes"], fnt(justify=just), ["uuid", uid(self.name, "h", name, x, y)]])

    def move_field(self, ref, key, x, y, justify=None, unit=None, hide=False):
        """Re-position a placed symbol's visible field (Reference/Value), drawn horizontal on the sheet.
        KiCad shows field angles relative to the symbol rotation, so 90/270 symbols need a 90 deg field.
        unit: pick that unit of a multi-unit symbol (default: the first one placed). hide: hide the field."""
        for it in self.items:
            if it[0] == "symbol" and any(p[0] == "property" and p[1] == Q("Reference") and p[2] == Q(ref)
                                         for p in it if isinstance(p, list)) and \
                    (unit is None or any(isinstance(p, list) and p[0] == "unit" and p[1] == unit for p in it)):
                rot = next(p for p in it if isinstance(p, list) and p[0] == "at")[3]
                for i, p in enumerate(it):
                    if isinstance(p, list) and p[0] == "fields_autoplaced":
                        it[i] = ["fields_autoplaced", "no"]
                for p in it:
                    if isinstance(p, list) and p[0] == "property" and p[1] == Q(key):
                        p[3] = ["at", x, y, 90 if rot in (90, 270) else 0]
                        if rot in (90, 180) and justify in ("left", "right"):
                            # KiCad keeps the text upright by flipping it: mirror the justification to compensate
                            justify = {"left": "right", "right": "left"}[justify]
                        p[4] = fnt(justify=justify)
                        if hide:
                            p.insert(4, ["hide", "yes"])
                return
        raise KeyError(ref)

    def junction(self, x, y):
        """Explicit junction (render() also adds one wherever >= 3 wire ends meet or a wire ends on another wire)."""
        self.wire_pts.add((round(x, 4), round(y, 4)))

    def noconn(self, x, y):
        self.items.append(["no_connect", ["at", x, y], ["uuid", uid(self.name, "nc", x, y)]])

    def text(self, s, x, y, size=1.27, bold=False):
        self.items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0],
                           fnt(size, justify="left top", bold=bold), ["uuid", uid(self.name, "t", x, y, s[:20])]])

    def textbox(self, s, x, y, w, h, size=1.27):
        self.items.append(["text_box", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0], ["size", w, h],
                           ["margins", 1.5, 1.5, 1.5, 1.5],
                           ["stroke", ["width", 0.2], ["type", "solid"]], ["fill", ["type", "none"]],
                           fnt(size, justify="left top"), ["uuid", uid(self.name, "tb", x, y)]])

    def rect(self, x, y, w, h):
        self.items.append(["rectangle", ["start", x, y], ["end", x + w, y + h],
                           ["stroke", ["width", 0.2], ["type", "dash"]], ["fill", ["type", "none"]],
                           ["uuid", uid(self.name, "r", x, y)]])

    # ---------- block layout (Ben's style: every functional block in a framed box with its title inside) ----------
    BOX_STROKE = 0.5

    def box(self, x0, y0, x1, y1, title=None):
        """Frame (0.5 mm solid, default graphics colour) around a functional block, title 2.54 mm inside the corner."""
        self.items.append(["rectangle", ["start", x0, y0], ["end", x1, y1],
                           ["stroke", ["width", self.BOX_STROKE], ["type", "solid"]], ["fill", ["type", "none"]],
                           ["uuid", uid(self.name, "box", x0, y0)]])
        if title:
            self.text(title, round(x0 + 2.54, 4), round(y0 + 2.54, 4), 2.0, True)

    def move(self, *regions):
        """Translate blocks: regions = (x0, y0, x1, y1, dx, dy), ... Everything anchored inside a region (judged on the
        ORIGINAL coordinates, first matching region wins) moves by its (dx, dy). A wire end inside a region moves with
        it (KiCad move with rubber-banding)."""
        if regions and not isinstance(regions[0], (tuple, list)):
            regions = (regions,)

        def delta(x, y):
            for x0, y0, x1, y1, dx, dy in regions:
                if x0 <= x <= x1 and y0 <= y <= y1:
                    return dx, dy
            return None
        for it in self.items:
            k = it[0]
            if k == "wire":
                for xy in it[1][1:]:
                    d = delta(xy[1], xy[2])
                    if d:
                        xy[1], xy[2] = round(xy[1] + d[0], 4), round(xy[2] + d[1], 4)
                continue
            at = next((p for p in it if isinstance(p, list) and p and p[0] in ("at", "start")), None)
            d = delta(at[1], at[2]) if at is not None else None
            if not d:
                continue
            dx, dy = d
            if k == "rectangle":
                for p in it:
                    if isinstance(p, list) and p and p[0] in ("start", "end"):
                        p[1], p[2] = round(p[1] + dx, 4), round(p[2] + dy, 4)
                continue
            at[1], at[2] = round(at[1] + dx, 4), round(at[2] + dy, 4)
            for p in it:
                if isinstance(p, list) and p and p[0] == "property":
                    pa = p[3]
                    pa[1], pa[2] = round(pa[1] + dx, 4), round(pa[2] + dy, 4)
        pts = set()
        for x, y in self.wire_pts:
            d = delta(x, y) or (0, 0)
            pts.add((round(x + d[0], 4), round(y + d[1], 4)))
        self.wire_pts = pts

    def drop_texts(self, keep=()):
        """Remove free texts (old headings / captions) except those starting with one of `keep`. Returns removed."""
        out = [it for it in self.items if it[0] == "text" and not any(str(it[1]).startswith(k) for k in keep)]
        for it in out:
            self.items.remove(it)
        return out

    def set_text(self, prefix, x, y, new=None):
        """Move (and optionally replace) the free text starting with `prefix`."""
        for it in self.items:
            if it[0] == "text" and str(it[1]).startswith(prefix):
                at = next(p for p in it if isinstance(p, list) and p[0] == "at")
                at[1], at[2] = x, y
                if new is not None:
                    it[1] = Q(new)
                return it
        raise KeyError(prefix)

    def notes_box(self, x0, y0, x1, y1, title="Design notes", body_dy=7.62):
        """Box for the sheet's DESIGN NOTES text: header line dropped, body placed under the box title."""
        for it in self.items:
            if it[0] == "text" and str(it[1]).startswith("DESIGN NOTES"):
                body = str(it[1]).split("\n", 1)[1]
                self.items.remove(it)
                self.text(body, round(x0 + 2.54, 4), round(y0 + 2.54 + body_dy, 4))
                break
        self.box(x0, y0, x1, y1, title)

    # ---------- symbols ----------
    def _symbol(self, lib_id, ref, x, y, rot, unit, props, dnp=False, in_bom=True, mirror=None, hide_ref=False, on_board=True):
        self.libids.add(lib_id)
        emb = lib.embedded(lib_id)
        s = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot]]
        if mirror:
            s.append(["mirror", mirror])
        s += [["unit", unit], ["exclude_from_sim", "no"], ["in_bom", "yes" if in_bom else "no"],
              ["on_board", "yes" if on_board else "no"], ["dnp", "yes" if dnp else "no"], ["fields_autoplaced", "yes"],
              ["uuid", uid(self.name, "sym", ref, unit)]]
        libprops = {str(p[1]): p for p in findall(emb, "property")}
        order = ["Reference", "Value", "Footprint", "Datasheet", "Description"]
        keys = order + [k for k in props if k not in order]
        for k in keys:
            val = props.get(k)
            if val is None:
                lp = libprops.get(k)
                val = str(lp[2]) if lp else ""
            lp = libprops.get(k)
            if lp is not None:
                at = find(lp, "at")
                ox, oy = lib.xform(float(at[1]), float(at[2]), rot)
                pang = (float(at[3]) if len(at) > 3 else 0) + rot
                pang = pang % 180
                hide = bool(find(find(lp, "effects") or [], "hide")) if k not in ("Reference", "Value") else False
                eff = find(lp, "effects")
                just = find(eff, "justify") if eff else None
            else:
                ox, oy, pang, hide, just = 0, 0, 0, True, None
            if k == "Reference" and hide_ref:
                hide = True
            if k not in ("Reference", "Value"):
                hide = True
            e = fnt(hide=hide, justify=" ".join(just[1:]) if just else None)
            s.append(["property", Q(k), Q(val), ["at", round(x + ox, 4), round(y + oy, 4), pang], e])
        for num in lib.pins(lib_id, unit):
            s.append(["pin", Q(num), ["uuid", uid(self.name, "pin", ref, unit, num)]])
        s.append(["instances", ["project", Q(PROJECT), ["path", Q(self.inst_path), ["reference", Q(ref)], ["unit", unit]]]])
        self.items.append(s)
        return s

    def power(self, net, x, y, direction, hide_value=False):
        """Place power symbol whose pin is at (x,y); direction = outward screen angle (0,90,180,270)."""
        lib_id = POWER[net]
        base = 270 if net == "GND" else 90
        rot = (direction - base) % 360
        _counters["#PWR"] += 1
        ref = "#PWR%03d" % _counters["#PWR"]
        sym = self._symbol(lib_id, ref, x, y, rot, 1, {"Reference": ref, "Value": net}, in_bom=False, hide_ref=True)
        if hide_value:
            for p in sym:
                if isinstance(p, list) and p and p[0] == "property" and p[1] == Q("Value"):
                    p[4] = fnt(hide=True)

    def pwr_flag(self, net, x, y, gap=5.08):
        """PWR_FLAG on a global power net, drawn at (x,y)."""
        x, y = snap(x), snap(y)
        if net in POWER:
            self.power(net, x, y, 270 if net == "GND" else 90)
        else:
            self.label(net, x, y, 180)
            self.local_nets[net] = self.local_nets.get(net, 0) + 1
        self.wire(x, y, x + gap, y)
        _counters["#FLG"] += 1
        ref = "#FLG%03d" % _counters["#FLG"]
        self._symbol("power:PWR_FLAG", ref, x + gap, y, 0, 1, {"Reference": ref, "Value": "PWR_FLAG"}, in_bom=False, hide_ref=True)
        self.intent.append(("#FLG", ref, self.netkey(net)))

    def place(self, ref, part, x, y, conns, unit=1, dnp=False, stub=2.54, value=None, rot=0, extra=None, mirror=None):
        """Place a part. conns: {pin_number: net}. Every pin must be assigned (or 'NC')."""
        lib_id = part["lib_id"]
        x, y = snap(x), snap(y)
        props = {"Reference": ref, "Value": value or part["value"], "Footprint": part["footprint"],
                 "Datasheet": part["datasheet"], "Description": part["description"],
                 "Manufacturer": part["manufacturer"], "MPN": part["mpn"], "LCSC": part.get("lcsc", "")}
        if extra:
            props.update(extra)
        key = (ref, unit)
        assert key not in _all_refs, "duplicate ref %s" % (key,)
        _all_refs[key] = self.name
        self._symbol(lib_id, ref, x, y, rot, unit, props, dnp=dnp, in_bom=part.get("in_bom", True),
                     on_board=part.get("on_board", True), mirror=mirror)
        if unit == min(lib.units(lib_id)) or unit == 1:
            self.parts.append((ref, part, dnp, value or part["value"]))
        pins = lib.pins(lib_id, unit)
        missing = set(pins) - set(conns)
        extra_c = set(conns) - set(pins)
        assert not missing, "%s: unassigned pins %s" % (ref, sorted(missing))
        assert not extra_c, "%s: unknown pins %s" % (ref, sorted(extra_c))
        done = {}
        self.ends = {}
        for num, (px, py, pang, pname, ptype) in pins.items():
            net = conns[num]
            wired = net.startswith("~")  # stub only: caller draws the wire (and a net label) itself
            if wired:
                net = net[1:]
            ox, oy = lib.xform(px, py, rot)
            if mirror == "y":
                ox = -ox
            ex, ey = round(x + ox, 4), round(y + oy, 4)
            if (ex, ey) in done:
                assert done[(ex, ey)] == net, "%s pin %s stacked with different net" % (ref, num)
                self.intent.append((ref, num, self.netkey(net)))
                continue
            done[(ex, ey)] = net
            if net == "NC":
                self.noconn(ex, ey)
                self.intent.append((ref, num, ("NC", ref, num)))
                continue
            out = (pang + 180 + rot) % 360
            if mirror == "y":
                out = (180 - out) % 360
            dx, dy = round(math.cos(math.radians(out)), 4), round(-math.sin(math.radians(out)), 4)
            st = stub if out in (0, 180) else stub + 1.27
            sx, sy = round(ex + dx * st, 4), round(ey + dy * st, 4)
            self.wire(ex, ey, sx, sy)
            self.ends[num] = (sx, sy)
            if not wired:
                self.terminal(net, sx, sy, int(out), vertical=len(pins) > 2)
            self.intent.append((ref, num, self.netkey(net)))
        return pins

    def netkey(self, net):
        if net in POWER:
            return ("G", net)
        if net.startswith("^"):
            return ("G", net[1:].split(":")[0])
        return ("L", self.name, net)

    def terminal(self, net, x, y, out, vertical=False):
        if net in POWER:
            self.power(net, x, y, out)
        elif net.startswith("^"):
            name, _, shape = net[1:].partition(":")
            shape = {"in": "input", "out": "output", "bi": "bidirectional", "pas": "passive", "": "passive"}[shape]
            ang = out if out in (0, 180) else (0 if out == 90 else 180)
            self.hlabel(name, x, y, out if out in (0, 180) else ((90 if out == 90 else 270) if vertical else 180), shape)
            self.hlabels[name] = shape
        else:
            self.local_nets[net] = self.local_nets.get(net, 0) + 1
            ang = out if out in (0, 180) else ((90 if out == 90 else 270) if vertical else 180)
            self.label(net, x, y, ang)

    # ---------- sheet blocks (root) ----------
    def sheet_block(self, child, x, y, w, pins_left, pins_right, page):
        """pins_*: list of (name, shape). Pins get stub + local label on root."""
        x, y, w = snap(x), snap(y), snap(w)
        h = (max(len(pins_left), len(pins_right)) + 1) * 2.54
        h = max(h, 10.16)
        blk = ["sheet", ["at", x, y], ["size", w, h], ["exclude_from_sim", "no"], ["in_bom", "yes"],
               ["on_board", "yes"], ["dnp", "no"], ["fields_autoplaced", "yes"],
               ["stroke", ["width", 0.1524], ["type", "solid"]], ["fill", ["color", 0, 0, 0, 0.0]],
               ["uuid", child.uuid],
               ["property", Q("Sheetname"), Q(child.name), ["at", x, round(y - 0.7, 4), 0], fnt(1.524, justify="left bottom")],
               ["property", Q("Sheetfile"), Q(child.name + ".kicad_sch"), ["at", x, round(y + h + 0.6, 4), 0],
                fnt(1.27, justify="left top")]]
        for side, plist in (("L", pins_left), ("R", pins_right)):
            for i, (nm, shape) in enumerate(plist):
                py = round(y + 2.54 * (i + 1), 4)
                px = x if side == "L" else round(x + w, 4)
                ang = 180 if side == "L" else 0
                blk.append(["pin", Q(nm), shape, ["at", px, py, ang], ["uuid", uid(child.name, "sp", nm)],
                            fnt(justify="left" if side == "L" else "right")])
                sx = round(px - 5.08, 4) if side == "L" else round(px + 5.08, 4)
                self.wire(px, py, sx, py)
                self.label(nm, sx, py, ang)
                self.local_nets[nm] = self.local_nets.get(nm, 0) + 1
        blk.append(["instances", ["project", Q(PROJECT), ["path", Q(self.inst_path), ["page", Q(str(page))]]]])
        self.items.append(blk)
        return h

    # ---------- output ----------
    def _junctions(self):
        """Split wires where another wire ends on them (T joints) and add junction dots where >= 3 wire ends meet."""
        def pts(w):
            a, b = w[1][1], w[1][2]
            return (round(a[1], 4), round(a[2], 4)), (round(b[1], 4), round(b[2], 4))
        changed = True
        while changed:
            changed = False
            wires = [it for it in self.items if it[0] == "wire"]
            ends = set(p for w in wires for p in pts(w))
            for w in wires:
                (x1, y1), (x2, y2) = pts(w)
                for (px, py) in ends:
                    inside = ((x1 == x2 == px and min(y1, y2) < py < max(y1, y2)) or
                              (y1 == y2 == py and min(x1, x2) < px < max(x1, x2)))
                    if inside:
                        self.items.remove(w)
                        self.wire(x1, y1, px, py)
                        self.wire(px, py, x2, y2)
                        changed = True
                        break
                if changed:
                    break
        cnt = {}
        for w in (it for it in self.items if it[0] == "wire"):
            for p in pts(w):
                cnt[p] = cnt.get(p, 0) + 1
        for p in sorted(set(p for p, n in cnt.items() if n >= 3) | self.wire_pts):
            self.items.append(["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0],
                               ["uuid", uid(self.name, "j", p[0], p[1])]])

    def render(self, root_uuid, date="2026-12-06", rev="A", company="RocketX", is_root=False):
        self._junctions()
        ys = [float(p[2]) for it in self.items if it[0] in ("symbol", "label", "hierarchical_label", "text")
              for p in it[1:] if isinstance(p, list) and p and p[0] == "at"]
        self.max_y = max([self.max_y] + ys)
        if self.max_y > 268 and self.paper == "A3":
            self.paper = "A2"
        tb = ["title_block", ["title", Q(self.title)], ["date", Q(date)], ["rev", Q(rev)], ["company", Q(company)]]
        for i, c in enumerate(self.comments, 1):
            tb.append(["comment", i, Q(c)])
        libsyms = ["lib_symbols"] + [lib.embedded(l) for l in sorted(self.libids)]
        doc = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
               ["uuid", Q(root_uuid) if is_root else uid("file", self.name)], ["paper", Q(self.paper)], tb, libsyms] + self.items
        if is_root:
            doc.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        doc.append(["embedded_fonts", "no"])
        return dumps(doc) + "\n"


def bbox(part, conns, unit=1, rot=0, stub=2.54, value=None):
    """Approximate extents (minx, miny, maxx, maxy) relative to symbol origin, incl. labels."""
    lib_id = part["lib_id"]
    pins = lib.pins(lib_id, unit)
    xs, ys = [0.0], [0.0]
    for num, (px, py, pang, pname, ptype) in pins.items():
        ox, oy = lib.xform(px, py, rot)
        net = conns.get(num, "NC")
        xs.append(ox); ys.append(oy)
        if net == "NC":
            continue
        out = (pang + 180 + rot) % 360
        nm = net.lstrip("^").split(":")[0]
        tw = 0 if net in POWER else text_width(nm) + (2.5 if net.startswith("^") else 0)
        if out == 180:
            xs.append(ox - stub - tw); ys += [oy - 1.5, oy + 1]
        elif out == 0:
            xs.append(ox + stub + tw); ys += [oy - 1.5, oy + 1]
        elif len(pins) > 2 and net not in POWER:
            ys.append(oy + (1 if out == 270 else -1) * (stub + 1.27 + tw)); xs += [ox - 2, ox + 2]
        elif out == 90:
            ys.append(oy - stub - 1.27 - (4 if net in POWER else 2)); xs.append(ox - max(tw, 3))
        else:
            ys.append(oy + stub + 1.27 + (4 if net in POWER else 1.5)); xs.append(ox - max(tw, 3))
    # body/fields
    v = value or part["value"]
    if len(pins) <= 2 and all(abs(p[0]) < 0.01 for p in pins.values()):  # vertical 2-pin
        xs.append(2.5 + text_width(v)); xs.append(-2); ys.append(-7)
    else:
        top = max([p[1] for p in pins.values()] + [2.54])
        ys.append(-(top + 3))
        bot = min([p[1] for p in pins.values()] + [-2.54])
        ys.append(-bot + 4)
        xs.append(text_width(v) / 2 + 2); xs.append(-(text_width(v) / 2 + 2))
    return min(xs), min(ys), max(xs), max(ys)


class Flow:
    """Row-based auto placement inside a region of a sheet."""

    def __init__(self, sheet, x0, y0, x1, gap=6.35):
        self.s, self.x0, self.x1, self.gap = sheet, x0, x1, gap
        self.x, self.y, self.rowh = x0, y0, 0
        self.rows = []  # (y0, y1, x_end) of finished rows

    def newline(self, extra=0):
        if self.rowh:
            self.rows.append((self.y, self.y + self.rowh, self.x))
        self.y += self.rowh + self.gap + extra
        self.x, self.rowh = self.x0, 0

    def skip(self, dx):
        self.x += dx

    def place(self, ref, part, conns, **kw):
        bb = bbox(part, conns, kw.get("unit", 1), kw.get("rot", 0), kw.get("stub", 2.54), kw.get("value"))
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        if self.x + w > self.x1 and self.x > self.x0:
            self.newline()
        ox = snap(self.x - bb[0] + 1.27)
        oy = snap(self.y - bb[1] + 1.27)
        self.s.place(ref, part, ox, oy, conns, **kw)
        self.x = ox + bb[2] + self.gap
        self.rowh = max(self.rowh, oy + bb[3] - self.y)
        return ox, oy

    def text(self, s, size=1.27, bold=False, width=None):
        lines = s.split("\n")
        w = width or max(len(l) for l in lines) * size * 0.75 + 2
        h = len(lines) * size * 1.7 + 1
        if self.x + w > self.x1 and self.x > self.x0:
            self.newline()
        self.s.text(s, snap(self.x), snap(self.y), size, bold)
        self.s.max_y = max(self.s.max_y, self.y + h)
        self.x += w + self.gap
        self.rowh = max(self.rowh, h)

    def heading(self, s):
        if self.x > self.x0:
            self.newline()
        self.s.text(s, snap(self.x), snap(self.y), 2.0, True)
        self.rows.append((self.y, self.y + 8, self.x0 + len(s) * 1.6))
        self.y += 8

    def notes(self, s, size=1.27, page_w=420, page_h=297):
        """Place a notes block in the free area right of / below the content."""
        if self.rowh:
            self.newline()
        lines = s.split(chr(10))
        w = max(len(l) for l in lines) * size * 0.9 + 4
        h = len(lines) * size * 1.6 + 3
        X = snap(page_w - 12 - w)
        y = 25
        while y + h < page_h - 12:
            clash = [r for r in self.rows if r[0] < y + h + 3 and r[1] > y - 3 and r[2] > X - 3]
            tb = X + w > page_w - 125 and y + h > page_h - 45  # title block
            if not clash and not tb:
                self.s.text(s, X, snap(y), size)
                return
            y += 2.54
        # below the content
        self.s.text(s, self.x0, snap(self.y), size)
        self.s.max_y = self.y + h
