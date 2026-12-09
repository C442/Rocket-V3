"""Build STEP models for the RocketX footprints that have no KiCad library model.

Run with a Python that has CadQuery (pip install cadquery):
    python tools/models3d/make_models.py
Writes coloured STEP files to lib/RocketX.3dshapes/.

Model frame = footprint frame: origin at the footprint origin, X right,
Y = -footprint y (KiCad flips Y for 3D), Z up from the board surface, mm.
Body sizes and heights come from the part datasheets (see each entry);
internal details (die, bond wires) are not modelled. Teensy 4.1 and the
Mill-Max socket are simplified envelopes from the PJRC / Mill-Max drawings.
"""
import os
import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "lib", "RocketX.3dshapes"))

C = {
    "black": cq.Color(0.10, 0.10, 0.11),
    "dgrey": cq.Color(0.22, 0.22, 0.24),
    "grey": cq.Color(0.55, 0.56, 0.58),
    "metal": cq.Color(0.80, 0.81, 0.83),
    "gold": cq.Color(0.85, 0.68, 0.25),
    "white": cq.Color(0.92, 0.92, 0.90),
    "green": cq.Color(0.10, 0.42, 0.20),
    "blue": cq.Color(0.10, 0.25, 0.60),
    "ceramic": cq.Color(0.86, 0.84, 0.78),
    "silver": cq.Color(0.72, 0.72, 0.74),
}


def box(x, y, z, cx=0.0, cy=0.0, z0=0.0, fillet=0.0):
    b = cq.Workplane("XY").box(x, y, z, centered=(True, True, False)).translate((cx, cy, z0))
    if fillet:
        b = b.edges("|Z").fillet(fillet)
    return b


def cyl(d, h, cx=0.0, cy=0.0, z0=0.0):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((cx, cy, z0))


def mark(cx, cy, z, d=0.25):
    """Pin-1 dot, slightly raised so it shows in renders."""
    return cyl(d, 0.01, cx, cy, z)


def lga(name, w, l, h, p1, body="black", lid=None):
    """Plain LGA / QFN body. w along X, l along model Y. p1 = footprint (x, y) of pad 1."""
    a = cq.Assembly(name=name)
    a.add(box(w, l, h, z0=0.02), name="body", color=C[body])
    sx = 1 if p1[0] > 0 else -1
    sy = 1 if -p1[1] > 0 else -1
    a.add(mark(sx * (w / 2 - 0.35), sy * (l / 2 - 0.35), h + 0.02, min(0.3, w / 8)), name="pin1", color=C["white"])
    return a


def save(a, fname):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, fname)
    a.save(p, exportType="STEP")
    print("wrote", os.path.relpath(p, os.path.join(HERE, "..", "..")))


def sensors():
    # ICM-45686: 3.0 x 2.5 x 0.81 mm LGA-14 (DS-000577)
    save(lga("ICM-45686", 3.0, 2.5, 0.81, (-1.1625, -0.75)), "TDK_LGA-14_3x2.5mm_P0.5mm_ICM-45686.step")
    # BMI088: 3.0 x 4.5 x 0.95 mm LGA-16 (BST-BMI088-DS001)
    save(lga("BMI088", 3.0, 4.5, 0.95, (1.2625, -1.5)), "Bosch_LGA-16_3x4.5mm_P0.5mm_BMI088.step")
    # ADXL375: 3 x 5 x 1.0 mm LGA-14 CC-14-1
    save(lga("ADXL375", 3.0, 5.0, 1.0, (-1.0975, -2.0)), "ADI_LGA-14_3x5mm_P0.8mm_ADXL375.step")
    # MMC5983MA: 3 x 3 x 1.0 mm LGA-16
    save(lga("MMC5983MA", 3.0, 3.0, 1.0, (0.75, -1.275)), "Memsic_LGA-16_3x3mm_P0.5mm_MMC5983MA.step")
    # TPS25947 RPW0010A VQFN-HR 2 x 2 x 1.0 mm
    save(lga("TPS25947", 2.0, 2.0, 1.0, (-0.9, -0.725)), "TI_RPW0010A_VQFN-HR-10_2x2mm.step")

    # BMP581: 2.0 x 2.0 x 0.8 mm metal-lid LGA with vent hole
    a = cq.Assembly(name="BMP581")
    a.add(box(2.0, 2.0, 0.25, z0=0.02), name="base", color=C["dgrey"])
    lid = box(2.0, 2.0, 0.55, z0=0.27).faces(">Z").workplane().hole(0.35, 0.2)
    a.add(lid, name="lid", color=C["metal"])
    a.add(mark(0.6, 0.6, 0.82, 0.2), name="pin1", color=C["dgrey"])
    save(a, "Bosch_LGA-10_2x2mm_P0.5mm_BMP581.step")

    # MS5607-02BA03: 5.0 x 3.0 mm ceramic base, metal cap with port, total 1.0 mm
    a = cq.Assembly(name="MS5607")
    a.add(box(3.0, 5.0, 0.45, z0=0.02), name="base", color=C["ceramic"])
    cap = (cq.Workplane("XY").box(2.6, 4.6, 0.55, centered=(True, True, False)).translate((0, 0, 0.47))
           .edges("|Z").fillet(0.3).faces(">Z").workplane().hole(1.0, 0.3))
    a.add(cap, name="cap", color=C["metal"])
    a.add(mark(-1.2, 2.2, 0.47, 0.25), name="pin1", color=C["gold"])
    save(a, "TE_MS5607-02BA03_5x3mm_P1.25mm.step")


def buzzer():
    # Huawha MLT-8530: 8.5 x 8.5 x 3.0 mm, sound hole on top
    a = cq.Assembly(name="MLT-8530")
    body = box(8.5, 8.5, 3.0, z0=0.05, fillet=0.4).faces(">Z").workplane().hole(1.8, 0.8)
    a.add(body, name="body", color=C["black"])
    a.add(mark(-3.5, 3.5, 3.05, 0.6), name="plus", color=C["white"])
    save(a, "Buzzer_Huawha_MLT-8530_8.5x8.5mm.step")


def e28():
    # Ebyte E28-2G4M20S: 15 x 26.5 mm module, shield over the pad area, IPEX at the far end
    a = cq.Assembly(name="E28-2G4M20S")
    a.add(box(15.0, 26.5, 0.8), name="pcb", color=C["blue"])
    a.add(box(13.0, 13.0, 1.8, cx=0, cy=6.2, z0=0.8), name="shield", color=C["silver"])
    a.add(box(2.6, 2.6, 1.2, cx=4.5, cy=-10.5, z0=0.8), name="ipex", color=C["gold"])
    for i in range(8):
        y = 10.56 - i * 1.27
        for x in (-7.2, 7.2):
            a.add(cyl(0.6, 0.81, x, y, -0.005), name="castel_%d_%d" % (i, x > 0), color=C["gold"])
    save(a, "Ebyte_E28-2G4M20S.step")


def patch():
    # Taoglas CGGBP.18.4.A.02: 18 x 18 x 4 mm ceramic patch, silver electrode, pin feed
    a = cq.Assembly(name="CGGBP")
    a.add(box(18.0, 18.0, 4.0, fillet=0.3), name="ceramic", color=C["ceramic"])
    a.add(box(15.0, 15.0, 0.02, z0=4.0), name="electrode", color=C["silver"])
    a.add(cyl(1.0, 0.04, 0, -1.8, 4.0), name="feed", color=C["metal"])
    a.add(cyl(0.9, 3.0, 0, -1.8, -3.0), name="pin", color=C["metal"])
    save(a, "Antenna_Taoglas_CGGBP.18.4.A.02.step")


def teensy():
    """Teensy 4.1 on two Mill-Max 315-43-124-41-001000 strips (round-pin 350-10 headers).

    Footprint: pins at x = +-7.62, y = -29.21..29.21 (pad 1 GND at the USB end, footprint -y).
    In the model the USB end is +Y.
    """
    SOCK_H = 3.0          # Mill-Max 315 low-profile strip body height (approx.)
    PCB_Z = SOCK_H + 0.2  # Teensy rests on the header pin shoulders
    PCB_T = 1.6
    TOP = PCB_Z + PCB_T
    a = cq.Assembly(name="Teensy41_socketed")
    for x in (-7.62, 7.62):
        a.add(box(2.5, 24 * 2.54, SOCK_H, cx=x), name="socket_%s" % ("L" if x < 0 else "R"), color=C["black"])
        for i in range(24):
            y = 29.21 - i * 2.54
            a.add(cyl(0.64, PCB_T + 0.9, x, y, PCB_Z), name="pin_%s_%d" % ("L" if x < 0 else "R", i), color=C["gold"])
            a.add(cyl(1.4, 0.05, x, y, SOCK_H - 0.04), name="rcpt_%s_%d" % ("L" if x < 0 else "R", i), color=C["gold"])
    # board 61 x 18 mm, holes are the pins
    a.add(box(17.78, 61.0, PCB_T, z0=PCB_Z, fillet=0.6), name="pcb", color=C["green"])
    # USB micro-B overhanging the USB end
    a.add(box(7.5, 5.6, 2.6, cx=0, cy=29.8, z0=TOP), name="usb", color=C["metal"])
    # i.MX RT1062 (10 x 10 BGA), flash, power IC, button, microSD
    a.add(box(10.0, 10.0, 1.2, cx=0, cy=4.0, z0=TOP), name="mcu", color=C["dgrey"])
    a.add(box(5.0, 6.0, 0.8, cx=-3.0, cy=-6.5, z0=TOP), name="flash", color=C["black"])
    a.add(box(3.0, 3.0, 0.9, cx=3.5, cy=-6.0, z0=TOP), name="pmic", color=C["black"])
    a.add(box(3.5, 3.0, 1.3, cx=4.5, cy=22.0, z0=TOP), name="button", color=C["white"])
    a.add(box(14.0, 15.0, 1.8, cx=0, cy=-23.5, z0=TOP), name="microsd", color=C["metal"])
    a.add(mark(-6.0, 25.0, TOP, 0.8), name="led", color=C["gold"])
    save(a, "Teensy41_Socket_2x24_P2.54mm_W15.24mm.step")


# ---------------------------------------------------------------------------
# Stock KiCad footprints whose model file does not exist in the KiCad 3D
# library (checked against kicad-packages3D master, 2026-12-08). Same file
# names, kept in RocketX.3dshapes; link_models.py repoints the footprints.

def gull(a, n_side, pitch, span, body_w, z_top, x_sign_rows=(-1, 1), lead_w=0.22, t=0.13):
    """Gull-wing leads for SO-type packages, rows along Y at x = +-span/2."""
    for s in x_sign_rows:
        for i in range(n_side):
            y = (i - (n_side - 1) / 2) * pitch
            foot = box(0.5, lead_w, t, cx=s * (span / 2 - 0.25), cy=y)
            leg = box(span / 2 - body_w / 2 - 0.45, lead_w, t, cx=s * (body_w / 2 + (span / 2 - body_w / 2 - 0.45) / 2), cy=y, z0=0.45)
            riser = box(t, lead_w, 0.45 + t, cx=s * (span / 2 - 0.5), cy=y)
            for k, part in enumerate((foot, leg, riser)):
                a.add(part, name="lead_%d_%d_%d" % (s > 0, i, k), color=C["silver"])


def stock_fixes():
    # JST GH BM15B-GHS-TBT vertical: housing 22.0 x 4.25 x 4.2 mm (BM14B + 1.25 mm)
    a = cq.Assembly(name="GH15V")
    hous = (cq.Workplane("XY").box(22.0, 4.25, 4.2, centered=(True, True, False)).translate((0, 0.375, 0))
            .faces(">Z").workplane().rect(19.6, 2.9).cutBlind(-3.6))
    a.add(hous, name="housing", color=C["white"])
    for i in range(15):
        x = -8.75 + i * 1.25
        a.add(box(0.3, 1.5, 0.15, cx=x, cy=-1.6), name="tail_%d" % i, color=C["gold"])
        a.add(box(0.3, 0.3, 3.5, cx=x, cy=0.6, z0=0.5), name="pin_%d" % i, color=C["gold"])
    for x in (-10.6, 10.6):
        a.add(box(1.0, 2.6, 0.2, cx=x, cy=1.4), name="mp_%d" % (x > 0), color=C["silver"])
    save(a, "JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical.step")

    # AMASS XT30UPB-M vertical: housing ~10.2 x 5.2 x 8.0 mm, pins at x 0 / 5 (pin 1 square)
    a = cq.Assembly(name="XT30UPB-M")
    hous = (cq.Workplane("XY").box(10.2, 5.2, 8.0, centered=(True, True, False)).translate((2.5, 0, 0))
            .edges("|Z and <X").chamfer(1.3))
    hous = hous.faces(">Z").workplane().pushPoints([(0.0, 0), (5.0, 0)]).hole(2.4, 7.0)
    a.add(hous, name="housing", color=cq.Color(0.95, 0.80, 0.10))
    for x in (0.0, 5.0):
        a.add(cyl(1.0, 7.5, x, 0, 0.5), name="contact_%d" % x, color=C["gold"])
        a.add(cyl(1.0, 3.0, x, 0, -3.0), name="tail_%d" % x, color=C["gold"])
    save(a, "AMASS_XT30UPB-M_1x02_P5.0mm_Vertical.step")

    # 1812 PTC (Bourns MF-MSMF/16X): 4.5 x 3.2 x 1.0 mm, metal end caps
    a = cq.Assembly(name="PTC1812")
    a.add(box(3.5, 3.2, 1.0), name="body", color=cq.Color(0.55, 0.35, 0.15))
    for x in (-2.0, 2.0):
        a.add(box(0.5, 3.2, 1.02, cx=x), name="cap_%d" % (x > 0), color=C["silver"])
    save(a, "Fuse_1812_4532Metric.step")

    # Coilcraft XxL4020 (XAL4020): 4.0 x 4.0 x 2.1 mm (pads along X)
    a = cq.Assembly(name="XxL4020")
    a.add(box(4.0, 4.0, 2.1, fillet=0.3), name="body", color=C["dgrey"])
    for x in (-1.2, 1.2):
        a.add(box(0.9, 3.2, 0.05, cx=x, z0=-0.02), name="term_%d" % (x > 0), color=C["silver"])
    save(a, "L_Coilcraft_XxL4020.step")

    # VQFN-16 3 x 3 x 0.9 mm, EP 1.68 mm
    a = cq.Assembly(name="VQFN16")
    a.add(box(3.0, 3.0, 0.88, z0=0.02), name="body", color=C["black"])
    for i in range(4):
        d = -0.75 + i * 0.5
        for sx, sy, w, l in ((-1.45, d, 0.4, 0.25), (1.45, d, 0.4, 0.25), (d, -1.45, 0.25, 0.4), (d, 1.45, 0.25, 0.4)):
            a.add(box(w, l, 0.2, cx=sx, cy=sy), name="t_%s_%s" % (sx, sy), color=C["silver"])
    a.add(mark(-1.1, 1.1, 0.9, 0.3), name="pin1", color=C["white"])
    save(a, "VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm.step")

    # VSSOP-10 3 x 3 x 1.1 mm (TI DGS), lead span 4.9 mm
    a = cq.Assembly(name="VSSOP10")
    a.add(box(3.0, 3.0, 0.95, z0=0.1), name="body", color=C["black"])
    gull(a, 5, 0.5, 4.9, 3.0, 1.05)
    a.add(mark(-1.05, 1.0, 1.05, 0.3), name="pin1", color=C["white"])
    save(a, "VSSOP-10_3x3mm_P0.5mm.step")

    # TI DPY0002A X1SON 1.0 x 0.6 x 0.4 mm (pads along X)
    a = cq.Assembly(name="DPY0002A")
    a.add(box(1.0, 0.6, 0.38, z0=0.02), name="body", color=C["black"])
    a.add(box(0.12, 0.6, 0.02, cx=-0.25, z0=0.4), name="cathode_bar", color=C["white"])
    save(a, "Texas_DPY0002A_0.6x1mm_P0.65mm.step")

    # Keystone 5019 miniature SMT test point: 3.4 x 1.8 mm base, loop 1.7 mm high
    a = cq.Assembly(name="Keystone5019")
    a.add(box(3.4, 1.8, 0.2), name="base", color=C["silver"])
    loop = (cq.Workplane("XZ").center(0, 0.2).moveTo(-1.2, 0).lineTo(-1.2, 1.1).threePointArc((0, 1.6), (1.2, 1.1))
            .lineTo(1.2, 0).lineTo(0.95, 0).lineTo(0.95, 1.05).threePointArc((0, 1.35), (-0.95, 1.05)).lineTo(-0.95, 0).close()
            .extrude(0.6, both=True))
    a.add(loop, name="loop", color=C["silver"])
    save(a, "TestPoint_Keystone_5019_Miniature.step")


def rf_stock_fixes():
    """RF board footprints whose KiCad model file does not exist."""
    # u-blox MAX-M10S: LCC 9.7 x 10.1 x 2.5 mm (integration manual UBX-20053088 3.3.1), shield can on a carrier,
    # castellations at the pad rows x = +-4.75
    a = cq.Assembly(name="MAX-M10S")
    a.add(box(9.7, 10.1, 0.8, z0=0.0), name="carrier", color=C["green"])
    a.add(box(9.3, 9.7, 1.7, z0=0.8), name="shield", color=C["silver"])
    for i in range(9):
        y = -4.4 + 1.1 * i
        for sx in (-1, 1):
            a.add(box(0.3, 0.7, 0.8, cx=sx * 4.75, cy=y), name="c_%d_%d" % (i, sx), color=C["gold"])
    a.add(mark(-3.9, 4.0, 2.5, 0.5), name="pin1", color=C["black"])
    save(a, "ublox_MAX.step")

    # 0201 diode (Infineon TSSLP-2 / 0201 outline) 0.6 x 0.3 x 0.3 mm, pads along X, cathode bar at pin 1 (-X)
    a = cq.Assembly(name="D0201")
    a.add(box(0.6, 0.3, 0.29, z0=0.01), name="body", color=C["black"])
    a.add(box(0.08, 0.3, 0.01, cx=-0.2, z0=0.3), name="cathode_bar", color=C["white"])
    save(a, "D_0201_0603Metric.step")


if __name__ == "__main__":
    sensors()
    buzzer()
    e28()
    patch()
    teensy()
    stock_fixes()
    rf_stock_fixes()
