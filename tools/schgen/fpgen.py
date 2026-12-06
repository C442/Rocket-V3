"""Custom footprints for RocketX.pretty (from datasheet land patterns)."""
import os
from sexpr import Q, dumps
import sch

HERE = os.path.dirname(os.path.abspath(__file__))
PRETTY = os.path.normpath(os.path.join(HERE, "..", "..", "lib", "RocketX.pretty"))


def _txt(kind, val, x, y, layer, hide=False, size=1.0):
    e = ["property", Q(kind), Q(val), ["at", x, y, 0], ["layer", Q(layer)]]
    if hide:
        e.append(["hide", "yes"])
    e += [["uuid", sch.uid("fp", kind, val)], ["effects", ["font", ["size", size, size], ["thickness", 0.15]]]]
    return e


def _line(x1, y1, x2, y2, layer, w):
    return ["fp_line", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]],
            ["layer", Q(layer)], ["uuid", sch.uid("fp", layer, x1, y1, x2, y2)]]


def _rect(x1, y1, x2, y2, layer, w):
    return ["fp_rect", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]],
            ["fill", "no"], ["layer", Q(layer)], ["uuid", sch.uid("fp", "rect", layer, x1, y1)]]


def _pad(num, x, y, w, h, i, paste=True):
    layers = ["F.Cu", "F.Mask"] + (["F.Paste"] if paste else [])
    return ["pad", Q(num), "smd", "roundrect", ["at", x, y], ["size", w, h],
            ["layers"] + [Q(l) for l in layers], ["roundrect_rratio", 0.2],
            ["uuid", sch.uid("fp", "pad", num, i)]]


def rpw0010a():
    """TI RPW0010A VQFN-HR 2x2 mm, 10 pins (TPS25947). Land pattern per TPS25947 datasheet
    (SLVSFC9C) 'Example board layout' 4225183/A. Corner pads 1,4,7,10 are L-shaped: modelled as two
    overlapping rectangles with the same pad number. Pads 5 (IN) and 6 (OUT) are full-length strips."""
    name = "TI_RPW0010A_VQFN-HR-10_2x2mm"
    fp = ["footprint", Q(name), ["version", 20241229], ["generator", Q("pcbnew")], ["generator_version", Q("9.0")],
          ["layer", Q("F.Cu")],
          ["descr", Q("TI RPW0010A VQFN-HR 10-pin 2x2mm (TPS25947), land pattern per https://www.ti.com/lit/ds/symlink/tps25947.pdf")],
          ["tags", Q("VQFN-HR RPW0010A TPS25947 HotRod")],
          _txt("Reference", "REF**", 0, -2.2, "F.SilkS"),
          _txt("Value", name, 0, 2.2, "F.Fab"),
          _txt("Datasheet", "https://www.ti.com/lit/ds/symlink/tps25947.pdf", 0, 0, "F.Fab", hide=True),
          _txt("Description", "VQFN-HR-10 2x2mm", 0, 0, "F.Fab", hide=True),
          ["attr", "smd"]]
    pads, i = [], 0
    # signal pads: centre x +-0.9, size 0.6 x 0.25 ; y pitch 0.475 from corner (0.725)
    yrow = {1: -0.725, 2: -0.25, 3: 0.225, 4: 0.7}
    for n in (2, 3):
        pads.append(_pad(str(n), -0.9, yrow[n], 0.6, 0.25, 0))
        pads.append(_pad(str(11 - n), 0.9, yrow[n], 0.6, 0.25, 0))
    # corner L pads: horizontal 0.6x0.3 + vertical 0.25x0.65
    for n, sx, sy in ((1, -1, -1), (4, -1, 1), (7, 1, 1), (10, 1, -1)):
        yh = yrow[1] if sy < 0 else yrow[4]
        pads.append(_pad(str(n), 0.9 * sx, yh, 0.6, 0.3, 0))
        pads.append(_pad(str(n), 0.725 * sx, 0.875 * sy, 0.25, 0.65, 1))
    pads.append(_pad("5", -0.25, 0, 0.3, 2.4, 0))
    pads.append(_pad("6", 0.25, 0, 0.3, 2.4, 0))
    fp += [_rect(-1.0, -1.0, 1.0, 1.0, "F.Fab", 0.1),
           _line(-1.0, -0.6, -0.6, -1.0, "F.Fab", 0.1),
           _rect(-1.5, -1.45, 1.5, 1.45, "F.CrtYd", 0.05),
           _line(-1.11, 1.3, -0.95, 1.3, "F.SilkS", 0.12),
           _line(0.95, 1.3, 1.11, 1.3, "F.SilkS", 0.12),
           _line(0.95, -1.3, 1.11, -1.3, "F.SilkS", 0.12),
           ["fp_circle", ["center", -1.35, -1.25], ["end", -1.25, -1.25], ["stroke", ["width", 0.12], ["type", "solid"]],
            ["fill", "yes"], ["layer", Q("F.SilkS")], ["uuid", sch.uid("fp", "pin1dot")]],
           ["fp_text", "user", Q("${REFERENCE}"), ["at", 0, 0, 0], ["layer", Q("F.Fab")],
            ["uuid", sch.uid("fp", "reftext")], ["effects", ["font", ["size", 0.5, 0.5], ["thickness", 0.08]]]]]
    fp += pads
    fp.append(["embedded_fonts", "no"])
    return name, fp


def build():
    os.makedirs(PRETTY, exist_ok=True)
    for fn in (rpw0010a,):
        name, fp = fn()
        with open(os.path.join(PRETTY, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
            f.write(dumps(fp) + "\n")
