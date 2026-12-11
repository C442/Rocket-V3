"""Generate avionics/lib/RocketX.kicad_sym (custom symbols)."""
from sexpr import Q, dumps
import lib


def _font(hide=False, justify=None):
    e = ["effects", ["font", ["size", 1.27, 1.27]]]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


def _prop(k, v, x=0, y=0, hide=True, justify=None):
    return ["property", Q(k), Q(v), ["at", x, y, 0], _font(hide, justify)]


def _pin(ptype, x, y, ang, name, num, length=2.54, hidden=False):
    p = ["pin", ptype, "line", ["at", x, y, ang], ["length", length]]
    if hidden:
        p.append(["hide", "yes"])
    p += [["name", Q(name), _font()], ["number", Q(num), _font()]]
    return p


def power_symbol(net):
    return ["symbol", Q(net), ["power"], ["pin_numbers", ["hide", "yes"]], ["pin_names", ["offset", 0], ["hide", "yes"]],
            ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            _prop("Reference", "#PWR", 0, -3.81), _prop("Value", net, 0, 3.556, hide=False),
            _prop("Footprint", ""), _prop("Datasheet", ""),
            _prop("Description", 'Power symbol creates a global label with name "%s"' % net),
            _prop("ki_keywords", "global power"),
            ["symbol", Q(net + "_0_1"),
             ["polyline", ["pts", ["xy", -0.762, 1.27], ["xy", 0, 2.54]], ["stroke", ["width", 0], ["type", "default"]], ["fill", ["type", "none"]]],
             ["polyline", ["pts", ["xy", 0, 2.54], ["xy", 0.762, 1.27]], ["stroke", ["width", 0], ["type", "default"]], ["fill", ["type", "none"]]],
             ["polyline", ["pts", ["xy", 0, 0], ["xy", 0, 2.54]], ["stroke", ["width", 0], ["type", "default"]], ["fill", ["type", "none"]]]],
            ["symbol", Q(net + "_1_1"), _pin("power_in", 0, 0, 90, "~", "1", length=0)],
            ["embedded_fonts", "no"]]


def box_symbol(name, ref, props, left=(), right=(), top=(), bottom=(), width=15.24):
    """left/right/top/bottom: lists of (number, name, type) or None for a gap.
    stacked pins: number may be 'a,b' -> extra pins hidden at same location (passive)."""
    rows = max(len(left), len(right)) + (2 if top else 0) + (2 if bottom else 0)
    off = 2 if top else 0
    width = max(width, 5.08 * (len(bottom) + 1) + 2.54, 10.16 * (len(top) + 1))
    h = (rows + 1) * 2.54
    h2 = round((h / 2) / 2.54) * 2.54
    top_y, bot_y = h2, -h2
    if len(left) % 2 == 0 and len(right) % 2 == 0:
        pass
    pins = []

    def add(side, idx, entry, n):
        if entry is None:
            return
        num, nm, typ = entry
        nums = num.split(",")
        if side == "L":
            x, y, a = -width / 2 - 2.54, top_y - 2.54 * (idx + 1 + off), 0
        elif side == "R":
            x, y, a = width / 2 + 2.54, top_y - 2.54 * (idx + 1 + off), 180
        elif side == "T":
            x, y, a = (idx - (n - 1) / 2) * 10.16, top_y + 2.54, 270
        else:
            x, y, a = (idx - (n - 1) / 2) * 5.08, bot_y - 2.54, 90
        x = round(x, 4)
        for k, nn in enumerate(nums):
            pins.append(_pin(typ if k == 0 else "passive", x, round(y, 4), a, nm, nn, hidden=k > 0))

    for i, e in enumerate(left):
        add("L", i, e, len(left))
    for i, e in enumerate(right):
        add("R", i, e, len(right))
    for i, e in enumerate(top):
        add("T", i, e, len(top))
    for i, e in enumerate(bottom):
        add("B", i, e, len(bottom))
    p = [["symbol", Q(name), ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
          _prop("Reference", ref, -width / 2, top_y + (3.81 if top else 1.27), hide=False, justify="left bottom"),
          _prop("Value", props.get("Value", name), -width / 2, top_y + (6.35 if top else 3.81), hide=False,
                justify="left bottom")]]
    s = p[0]
    for k in ("Footprint", "Datasheet", "Description", "Manufacturer", "MPN", "LCSC"):
        s.append(_prop(k, props.get(k, "")))
    if props.get("ki_keywords"):
        s.append(_prop("ki_keywords", props["ki_keywords"]))
    s.append(["symbol", Q(name + "_0_1"),
              ["rectangle", ["start", -width / 2, top_y], ["end", width / 2, bot_y],
               ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]])
    s.append(["symbol", Q(name + "_1_1")] + pins)
    s.append(["embedded_fonts", "no"])
    return s


POWER_NETS = ("VBAT_PROT", "VBAT_SERVO_A", "VBAT_SERVO_B", "+5V_LOGIC", "+3V3_EXP", "SERVO_A", "SERVO_B",          # power_io
              "TEENSY_VIN", "VUSB", "+3V3_MCU", "+3V3_SENS", "+3V3_RF")          # core


def build(custom):
    doc = ["kicad_symbol_lib", ["version", 20241209], ["generator", Q("kicad_symbol_editor")],
           ["generator_version", Q("9.0")]]
    for net in POWER_NETS:
        doc.append(power_symbol(net))
    doc += custom
    with open(lib.ROCKETX_SYM, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(doc) + "\n")
    lib.reload_rocketx()
