"""Custom footprints for RocketX.pretty (from datasheet land patterns)."""
import os
import sys
from sexpr import Q, dumps
import sch
import uuid as _uuid


def fuid(*key):
    """footprint uuids independent of the board project"""
    return Q(str(_uuid.uuid5(sch.NS, "/".join(str(k) for k in key))))

HERE = os.path.dirname(os.path.abspath(__file__))
PRETTY = os.path.normpath(os.path.join(HERE, "..", "..", "lib", "RocketX.pretty"))


def _txt(kind, val, x, y, layer, hide=False, size=1.0):
    e = ["property", Q(kind), Q(val), ["at", x, y, 0], ["layer", Q(layer)]]
    if hide:
        e.append(["hide", "yes"])
    e += [["uuid", fuid("fp", kind, val)], ["effects", ["font", ["size", size, size], ["thickness", 0.15]]]]
    return e


def _line(x1, y1, x2, y2, layer, w):
    return ["fp_line", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]],
            ["layer", Q(layer)], ["uuid", fuid("fp", layer, x1, y1, x2, y2)]]


def _rect(x1, y1, x2, y2, layer, w):
    return ["fp_rect", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]],
            ["fill", "no"], ["layer", Q(layer)], ["uuid", fuid("fp", "rect", layer, x1, y1)]]


def _pad(num, x, y, w, h, i, paste=True):
    layers = ["F.Cu", "F.Mask"] + (["F.Paste"] if paste else [])
    return ["pad", Q(num), "smd", "roundrect", ["at", x, y], ["size", w, h],
            ["layers"] + [Q(l) for l in layers], ["roundrect_rratio", 0.2],
            ["uuid", fuid("fp", "pad", num, i)]]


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
            ["fill", "yes"], ["layer", Q("F.SilkS")], ["uuid", fuid("fp", "pin1dot")]],
           ["fp_text", "user", Q("${REFERENCE}"), ["at", 0, 0, 0], ["layer", Q("F.Fab")],
            ["uuid", fuid("fp", "reftext")], ["effects", ["font", ["size", 0.5, 0.5], ["thickness", 0.08]]]]]
    fp += pads
    fp.append(["embedded_fonts", "no"])
    return name, fp


def _th(num, x, y, size, drill, i, rect=False):
    return ["pad", Q(num), "thru_hole", "rect" if rect else "circle", ["at", x, y], ["size", size, size],
            ["drill", drill], ["layers", Q("*.Cu"), Q("*.Mask")], ["remove_unused_layers", "no"],
            ["uuid", fuid("fp", "th", num, i)]]


def _head(name, descr, tags, ytext, ds, attr="smd"):
    return ["footprint", Q(name), ["version", 20241229], ["generator", Q("pcbnew")], ["generator_version", Q("9.0")],
            ["layer", Q("F.Cu")], ["descr", Q(descr)], ["tags", Q(tags)],
            _txt("Reference", "REF**", 0, -ytext, "F.SilkS"), _txt("Value", name, 0, ytext, "F.Fab"),
            _txt("Datasheet", ds, 0, 0, "F.Fab", hide=True), _txt("Description", descr, 0, 0, "F.Fab", hide=True),
            ["attr"] + attr.split()]


TEENSY_LEFT = ["GND", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "3.3V",
               "24", "25", "26", "27", "28", "29", "30", "31", "32"]
TEENSY_RIGHT = ["VIN", "GND", "3.3V", "23", "22", "21", "20", "19", "18", "17", "16", "15", "14", "13", "GND",
                "41", "40", "39", "38", "37", "36", "35", "34", "33"]  # top (USB end) to bottom


def teensy_pad(label_idx_side):
    """(side, index from USB end) -> footprint pad number (DIP numbering, pad 1 = left/USB end)."""
    side, i = label_idx_side
    return str(i + 1) if side == "L" else str(48 - i)


def teensy41():
    """PJRC Teensy 4.1 in 2x Mill-Max 315-43-124-41-001000 socket strips. Rows 15.24 mm apart, pitch 2.54 mm,
    board 17.78 x 60.96 mm (pjrc.com/teensy/dimensions_teensy41.png). Pad 1 = GND, left row at the USB end.
    Drill 1.0 mm for the socket solder tails (check against the Mill-Max 315 drawing)."""
    name = "Teensy41_Socket_2x24_P2.54mm_W15.24mm"
    ds = "https://www.pjrc.com/store/teensy41.html"
    fp = _head(name, "PJRC Teensy 4.1 on two 1x24 low-profile machined-pin sockets (Mill-Max 315-43-124-41-001000), "
               "rows 15.24 mm, pitch 2.54 mm, pad 1 = GND at USB end", "Teensy 4.1 socket", 32.5, ds, "through_hole")
    pads = []
    for i in range(24):
        y = round(-29.21 + 2.54 * i, 3)
        pads.append(_th(teensy_pad(("L", i)), -7.62, y, 1.7, 1.0, 0, rect=(i == 0)))
        pads.append(_th(teensy_pad(("R", i)), 7.62, y, 1.7, 1.0, 0))
    fp += [_rect(-8.89, -30.48, 8.89, 30.48, "F.Fab", 0.1),
           _rect(-4.0, -31.7, 4.0, -26.5, "F.Fab", 0.1),          # micro-USB connector
           _rect(-9.4, -32.2, 9.4, 31.0, "F.CrtYd", 0.05),
           _rect(-9.0, -30.6, 9.0, 30.6, "F.SilkS", 0.12),
           ["fp_text", "user", Q("USB"), ["at", 0, -28.5, 0], ["layer", Q("F.SilkS")], ["uuid", fuid("fp", "usb")],
            ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]],
           ["fp_text", "user", Q("TEENSY 4.1"), ["at", 0, 0, 90], ["layer", Q("F.Fab")], ["uuid", fuid("fp", "t41")],
            ["effects", ["font", ["size", 1.5, 1.5], ["thickness", 0.2]]]]]
    fp += pads
    fp.append(["embedded_fonts", "no"])
    return name, fp


def mlt8530():
    """Jiangsu Huawha MLT-8530(H) 8.5x8.5 mm SMD magnetic buzzer. Soldering pattern per manufacturer spec
    (2019-11-30, section 5.1): four 2.3 x 2.3 mm pads, 4.8 mm gap between pads -> centres +-3.55 mm.
    Left-top = '+' lead (pad 1), left-bottom = '-' lead (pad 2), right pads = dummy (no number)."""
    name = "Buzzer_Huawha_MLT-8530_8.5x8.5mm"
    ds = "https://www.ickey.cn/static-pf/datasheet/d7/71/ec7a/d7/bbdf37929c805ce80b6f8f3895f74d07.pdf"
    fp = _head(name, "Magnetic buzzer 8.5x8.5 mm, MLT-8530, land pattern per Huawha spec sheet 5.1", "buzzer magnetic MLT-8530",
               5.6, ds)
    c = 3.55
    fp += [_pad("1", -c, -c, 2.3, 2.3, 0), _pad("2", -c, c, 2.3, 2.3, 0),
           _pad("", c, -c, 2.3, 2.3, 1), _pad("", c, c, 2.3, 2.3, 2),
           _rect(-4.25, -4.25, 4.25, 4.25, "F.Fab", 0.1),
           ["fp_circle", ["center", 0, 0], ["end", 0.75, 0], ["stroke", ["width", 0.1], ["type", "solid"]], ["fill", "no"],
            ["layer", Q("F.Fab")], ["uuid", fuid("fp", "bzport")]],
           _rect(-5.0, -5.0, 5.0, 5.0, "F.CrtYd", 0.05),
           _line(-2.2, -4.4, 2.2, -4.4, "F.SilkS", 0.12), _line(-2.2, 4.4, 2.2, 4.4, "F.SilkS", 0.12),
           ["fp_text", "user", Q("+"), ["at", -5.6, -3.55, 0], ["layer", Q("F.SilkS")], ["uuid", fuid("fp", "bzplus")],
            ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]],
           ["embedded_fonts", "no"]]
    return name, fp


def _lga(name, descr, ds, tags, pads, bw, bh, pin1, mask=0.0):
    """pads: (num, x, y_up, w, h) in datasheet top view (y up) -> KiCad (y down)."""
    fp = _head(name, descr, tags, bh / 2 + 1.2, ds)
    for i, (num, x, y, w, h) in enumerate(pads):
        p = _pad(num, x, round(-y, 4), w, h, i)
        if mask:
            p.insert(-1, ["solder_mask_margin", mask])
        fp.append(p)
    hx, hy = bw / 2, bh / 2
    xs = [abs(p[1]) + p[3] / 2 for p in pads] + [hx]
    ys = [abs(p[2]) + p[4] / 2 for p in pads] + [hy]
    cx, cy = round(max(xs) + 0.25, 2), round(max(ys) + 0.25, 2)
    px, py = pin1
    fp += [_rect(-hx, -hy, hx, hy, "F.Fab", 0.1),
           _rect(-cx, -cy, cx, cy, "F.CrtYd", 0.05),
           ["fp_circle", ["center", round(px * (hx + 0.35), 3), round(-py * (hy + 0.35), 3)],
            ["end", round(px * (hx + 0.35) + 0.1, 3), round(-py * (hy + 0.35), 3)],
            ["stroke", ["width", 0.12], ["type", "solid"]], ["fill", "yes"], ["layer", Q("F.SilkS")],
            ["uuid", fuid("fp", name, "pin1")]],
           ["fp_text", "user", Q("${REFERENCE}"), ["at", 0, 0, 0], ["layer", Q("F.Fab")],
            ["uuid", fuid("fp", name, "ref")], ["effects", ["font", ["size", 0.4, 0.4], ["thickness", 0.06]]]],
           ["embedded_fonts", "no"]]
    return name, fp


def icm45686():
    """TDK ICM-45686 LGA-14 3.0x2.5 mm (DS-000577 package drawing; TDK AN-000393: copper = package pad,
    mask +0.05 per side, no copper/vias under the part). Pin 1 top-left, counter-clockwise (top view)."""
    pads = []
    for i, n in enumerate((1, 2, 3, 4)):
        pads.append((str(n), -1.1625, 0.75 - 0.5 * i, 0.475, 0.25))
    for i, n in enumerate((5, 6, 7)):
        pads.append((str(n), -0.5 + 0.5 * i, -0.9125, 0.25, 0.475))
    for i, n in enumerate((8, 9, 10, 11)):
        pads.append((str(n), 1.1625, -0.75 + 0.5 * i, 0.475, 0.25))
    for i, n in enumerate((12, 13, 14)):
        pads.append((str(n), 0.5 - 0.5 * i, 0.9125, 0.25, 0.475))
    return _lga("TDK_LGA-14_3x2.5mm_P0.5mm_ICM-45686", "TDK ICM-45686 LGA-14 3.0x2.5x0.81 mm, pitch 0.5 mm, pads per DS-000577 + AN-000393",
                "https://www.invensense.tdk.com/en-us/products/6-axis/icm-45686", "LGA-14 ICM-45686 IMU", pads, 3.0, 2.5, (-1, 1), mask=0.05)


def bmi088():
    """Bosch BMI088 LGA-16 3.0x4.5 mm, land pattern per BST-BMI088-DS001 Fig. 11. Pin 1 top-right, clockwise."""
    pads = [(str(1 + i), 1.2625, 1.5 - 0.5 * i, 0.675, 0.25) for i in range(7)]
    pads += [(str(9 + i), -1.2625, -1.5 + 0.5 * i, 0.675, 0.25) for i in range(7)]
    pads += [("8", 0, -2.0125, 0.25, 0.675), ("16", 0, 2.0125, 0.25, 0.675)]
    return _lga("Bosch_LGA-16_3x4.5mm_P0.5mm_BMI088", "Bosch BMI088 LGA-16 3.0x4.5x0.95 mm, land pattern per datasheet Fig. 11",
                "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi088-ds001.pdf",
                "LGA-16 BMI088 IMU", pads, 3.0, 4.5, (1, 1))


def adxl375():
    """ADI ADXL375 CC-14-1 LGA 3x5 mm, land pattern per datasheet Rev. B Fig. 38. Pin 1 top-left, counter-clockwise."""
    ys = (2.0, 1.2, 0.4, -0.4, -1.2, -2.0)
    pads = [(str(1 + i), -1.0975, y, 1.145, 0.55) for i, y in enumerate(ys)]
    pads += [(str(8 + i), 1.0975, -y, 1.145, 0.55) for i, y in enumerate(ys)]
    pads += [("7", 0, -2.0975, 0.55, 1.145), ("14", 0, 2.0975, 0.55, 1.145)]
    return _lga("ADI_LGA-14_3x5mm_P0.8mm_ADXL375", "ADI ADXL375 CC-14-1 LGA 3x5 mm, land pattern per datasheet Fig. 38",
                "https://www.analog.com/media/en/technical-documentation/data-sheets/ADXL375.pdf",
                "LGA-14 ADXL375 accelerometer", pads, 3.0, 5.0, (-1, 1))


def bmp581():
    """Bosch BMP581 LGA-10 2x2 mm, land pattern per BST-BMP581-DS004 section 8.2 (package pad + 25 um).
    Pin 1 top-right, counter-clockwise (top view)."""
    a, w, d = 0.7625, 0.30, 0.325
    pads = [("1", 0.25, a, w, d), ("2", -0.25, a, w, d),
            ("3", -a, 0.5, d, w), ("4", -a, 0, d, w), ("5", -a, -0.5, d, w),
            ("6", -0.25, -a, w, d), ("7", 0.25, -a, w, d),
            ("8", a, -0.5, d, w), ("9", a, 0, d, w), ("10", a, 0.5, d, w)]
    return _lga("Bosch_LGA-10_2x2mm_P0.5mm_BMP581", "Bosch BMP581 LGA-10 2.0x2.0x0.8 mm, land pattern per datasheet 8.2",
                "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp581-ds004.pdf",
                "LGA-10 BMP581 barometer", pads, 2.0, 2.0, (1, 1), mask=0.02)


def ms5607():
    """TE MS5607-02BA03 SMD-8 5x3 mm, 'recommended pad layout' in the datasheet. Pin 1 top-left, counter-clockwise."""
    ys = (1.875, 0.625, -0.625, -1.875)
    pads = [(str(1 + i), -1.1, y, 1.1, 0.6) for i, y in enumerate(ys)]
    pads += [(str(5 + i), 1.1, -y, 1.1, 0.6) for i, y in enumerate(ys)]
    return _lga("TE_MS5607-02BA03_5x3mm_P1.25mm", "TE MS5607-02BA03 5.0x3.0 mm SMD, recommended pad layout per datasheet",
                "https://www.te.com/en/product-MS560702BA03-50.html", "MS5607 barometer", pads, 3.0, 5.0, (-1, 1))


def mmc5983ma():
    """Memsic MMC5983MA LGA-16 3x3 mm, land pattern per datasheet Rev A p.20 (0.30 x 0.45 mm pads, rows 2.55 mm apart).
    Pin 1 top-right of the top row, counter-clockwise (top view)."""
    a = 1.275
    xs = (0.75, 0.25, -0.25, -0.75)
    pads = [(str(1 + i), x, a, 0.30, 0.45) for i, x in enumerate(xs)]
    pads += [(str(5 + i), -a, y, 0.45, 0.30) for i, y in enumerate(xs)]
    pads += [(str(9 + i), -x, -a, 0.30, 0.45) for i, x in enumerate(xs)]
    pads += [(str(13 + i), a, -y, 0.45, 0.30) for i, y in enumerate(xs)]
    return _lga("Memsic_LGA-16_3x3mm_P0.5mm_MMC5983MA", "Memsic MMC5983MA LGA-16 3x3x1 mm, land pattern per datasheet Rev A",
                "https://www.memsic.com/Public/Uploads/uploadfile/files/20220119/MMC5983MADatasheetRevA.pdf",
                "LGA-16 MMC5983MA magnetometer", pads, 3.0, 3.0, (1, 1))


def e28():
    """Ebyte E28-2G4M20S, 26.5 x 15.0 mm, 16 castellated pads at 1.27 mm (user manual p.4-5): pins 1-8 down the left
    edge, 16-9 down the right, pin 1 centre 2.69 mm from the top edge (end opposite the antenna).
    Land: 1.8 x 0.8 mm pads centred 0.3 mm inside the module edge (1.2 mm under the module, 0.6 mm outside)."""
    name = "Ebyte_E28-2G4M20S"
    ds = "https://www.cdebyte.com/pdf-down.aspx?id=3657"
    fp = _head(name, "Ebyte E28-2G4M20S SX1281 2.4 GHz module 26.5x15 mm, 16 castellated pads P1.27, per user manual",
               "Ebyte E28 SX1280 SX1281 2.4GHz module", 14.6, ds)
    top = -13.25
    for i in range(8):
        y = round(top + 2.69 + 1.27 * i, 3)
        fp.append(_pad(str(1 + i), -7.2, y, 1.8, 0.8, 0))
        fp.append(_pad(str(16 - i), 7.2, y, 1.8, 0.8, 0))
    fp += [_rect(-7.5, -13.25, 7.5, 13.25, "F.Fab", 0.1),
           _rect(-7.5, 1.0, 7.5, 13.25, "Dwgs.User", 0.1),
           ["fp_text", "user", Q("ANTENNA END - no copper under module PCB antenna"), ["at", 0, 7, 0], ["layer", Q("Dwgs.User")],
            ["uuid", fuid("fp", name, "ant")], ["effects", ["font", ["size", 0.6, 0.6], ["thickness", 0.1]]]],
           _rect(-8.4, -13.75, 8.4, 13.75, "F.CrtYd", 0.05),
           _line(-7.62, -13.37, 7.62, -13.37, "F.SilkS", 0.12),
           ["fp_circle", ["center", -8.6, -10.56], ["end", -8.45, -10.56], ["stroke", ["width", 0.12], ["type", "solid"]],
            ["fill", "yes"], ["layer", Q("F.SilkS")], ["uuid", fuid("fp", name, "pin1")]],
           ["embedded_fonts", "no"]]
    return name, fp


def taoglas_patch():
    """Taoglas CGGBP.18.4.A.02 18x18x4 mm GNSS patch (datasheet SPE-14-8-072 rev H, sections 5 and 7.5): 0.9 mm feed pin on
    the vertical centre line, 1.8 mm from the centre away from the C2 chamfer (chamfer at top-right). PCB: 1.1 mm plated
    hole (datasheet 1.0; +0.1 for JLC's -0.08 mm PTH tolerance, review 2026-12-09), 2.5 mm solder ring on the bottom, 3.5 mm keep-out; top side solid ground under the patch with 3 mm keep-out."""
    name = "Antenna_Taoglas_CGGBP.18.4.A.02"
    ds = "https://www.taoglas.com/datasheets/CGGBP.18.4.A.02.pdf"
    fp = _head(name, "Taoglas CGGBP.18.4.A.02 GNSS patch 18x18 mm, pin feed, footprint per datasheet 7.5",
               "GNSS GPS patch antenna Taoglas", 10.2, ds, "through_hole")
    pad = ["pad", Q("1"), "thru_hole", "circle", ["at", 0, 1.8], ["size", 2.5, 2.5], ["drill", 1.1],
           ["layers", Q("*.Cu"), Q("*.Mask")], ["remove_unused_layers", "no"], ["clearance", 0.5],
           ["uuid", fuid("fp", name, "feed")]]
    c = 9.0
    fp += [pad,
           ["fp_poly", ["pts", ["xy", -c, -c], ["xy", c - 2, -c], ["xy", c, -c + 2], ["xy", c, c], ["xy", -c, c]],
            ["stroke", ["width", 0.1], ["type", "solid"]], ["fill", "no"], ["layer", Q("F.Fab")], ["uuid", fuid("fp", name, "body")]],
           ["fp_poly", ["pts", ["xy", -c - 0.15, -c - 0.15], ["xy", c - 1.9, -c - 0.15], ["xy", c + 0.15, -c + 1.9],
                        ["xy", c + 0.15, c + 0.15], ["xy", -c - 0.15, c + 0.15]],
            ["stroke", ["width", 0.12], ["type", "solid"]], ["fill", "no"], ["layer", Q("F.SilkS")], ["uuid", fuid("fp", name, "silk")]],
           _rect(-9.5, -9.5, 9.5, 9.5, "F.CrtYd", 0.05),
           ["fp_circle", ["center", 0, 1.8], ["end", 1.5, 1.8], ["stroke", ["width", 0.1], ["type", "solid"]], ["fill", "no"],
            ["layer", Q("Dwgs.User")], ["uuid", fuid("fp", name, "ko")]],
           ["fp_text", "user", Q("top: solid GND under patch, 3 mm keep-out at feed"), ["at", 0, -4, 0], ["layer", Q("Dwgs.User")],
            ["uuid", fuid("fp", name, "note")], ["effects", ["font", ["size", 0.6, 0.6], ["thickness", 0.1]]]],
           ["embedded_fonts", "no"]]
    return name, fp


def build():
    os.makedirs(PRETTY, exist_ok=True)
    for fn in (rpw0010a, teensy41, mlt8530, icm45686, bmi088, adxl375, bmp581, ms5607, mmc5983ma, e28, taoglas_patch):
        name, fp = fn()
        with open(os.path.join(PRETTY, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
            f.write(dumps(fp) + "\n")
    # keep the 3D model links (tools/models3d/link_models.py) that a plain re-write would drop
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models3d"))
    import link_models
    link_models.link_lib()
