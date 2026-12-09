"""RocketX Avionics RF board, rev A - schematic generator.
Run: python rf_build.py [sheet ...]   (no args = all sheets). Writes avionics/rf/*.kicad_sch."""
import os
import sys
import sch
import symgen
import fpgen
from sch import Sheet, Flow
from wired import W
import parts as P
from libdefs import custom_symbols
from stack_pinout import RF_J603, RF_J604

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "rf"))
PROJECT = "rf"
sch.PROJECT = PROJECT
ROOT_UUID = str(sch.uid("root"))
sch.ROOT_UUID = ROOT_UUID
sch.POWER = {"GND": "power:GND", "+3V3_SENS": "RocketX:+3V3_SENS", "+3V3_RF": "RocketX:+3V3_RF"}
BOARD = "RocketX Avionics – RF board, rev A, 2026-12-06"


def g(n):
    return n if n in sch.POWER else "^" + n


# ------------------------------------------------------------------ sheet 1
def gnss():
    s = Sheet("gnss", "GNSS: u-blox MAX-M10S, 18x18 mm patch, DNP active-antenna option", page=2,
              comments=(BOARD, "Sheet 1/4: gnss"))
    w = W(s)
    s.text("u-blox MAX-M10S-00B (UART to core Serial1, TIMEPULSE = PPS) on +3V3_SENS, RF_IN network wired at the pin",
           20.32, 25.4, 2.0, True)
    XU, YU = 101.6, 88.9
    u = w.part("U101", P.MAXM10S(), XU, YU, {"1": "GND", "10": "~GND", "12": "~GND", "2": "^GNSS_RX", "3": "^GNSS_TX",
                                            "4": "^GNSS_PPS", "5": "~GNSS_EXTINT", "6": "~GNSS_VBCKP",
                                            "7": "~GNSS_VCC", "8": "~GNSS_VCC", "9": "~GNSS_RESET_N",
                                            "11": "~GNSS_RF", "13": "NC", "14": "~GNSS_VCC_RF", "15": "NC",
                                            "16": "NC", "17": "NC", "18": "~GNSS_SAFEBOOT_N"})
    s.move_field("U101", "Reference", XU + 17.78, YU - 16.51, "left")
    s.move_field("U101", "Value", XU + 17.78, YU - 13.97, "left")
    # VCC + VCC_IO joined, rail to the left with 10u + 100n
    (xa, yt), (xb, _) = u["8"], u["7"]
    yr = yt - 13.97
    w.path((xb, yt), (xb, yr), (xa, yr))
    # +3V3_SENS (shared with the core sensors) -> C106 10u -> FB101 -> GNSS_VCC (C101 10u + C102 100n at the pins):
    # the GNSS current pulses stay local instead of reaching the baros / IMUs on the core board
    w.path((xa, yt), (xa, yr), (xa - 12.7, yr), (xa - 17.78, yr), (xa - 22.86, yr), (xa - 27.94, yr))
    w.v("C102", P.C("100n"), xa - 12.7, yr, "~GNSS_VCC", "GND")
    w.v("C101", P.C("10u25"), xa - 22.86, yr, "~GNSS_VCC", "GND")
    fl, fr = w.h("FB101", P.FERRITE(), xa - 40.64, yr, "~+3V3_SENS", "~GNSS_VCC", rot=90, fields="above")
    w.path(fr, (xa - 27.94, yr))
    w.flag("GNSS_VCC", xa - 17.78, yr)
    w.path((xa - 48.26, yr), fl)
    w.pwr("+3V3_SENS", xa - 48.26, yr)
    w.v("C106", P.C("10u25"), xa - 45.72, yr, "~+3V3_SENS", "GND", label_side="left")
    # V_BCKP: open by default; DNP 1k from +3V3_SENS + backup cap
    xv, _ = u["6"]
    yv = yt - 7.62
    xn = XU + 30.48
    w.path((xv, yt), (xv, yv), (xn, yv), (xn + 5.08, yv))
    w.pullup("R101", P.R("1k"), xn, yv, "+3V3_SENS", "~GNSS_VBCKP", dnp=True)
    w.v("C103", P.C("22u16"), xn + 5.08, yv, "~GNSS_VBCKP", "GND", dnp=True)
    w.path((xn + 5.08, yv), (xn + 12.7, yv))
    w.flag("GNSS_VBCKP", xn + 12.7, yv)
    # VCC_RF (bias supply for the DNP active-antenna option) - label to the bias-T below
    xr, _ = u["14"]
    w.label("GNSS_VCC_RF", xr, yt)
    # test pads on RESET_N / SAFEBOOT_N / EXTINT (staggered so no pad sits on another line)
    for pin, net, ref, val, dx in (("5", "GNSS_EXTINT", "TP103", "EXTINT", 7.62), ("18", "GNSS_SAFEBOOT_N", "TP102", "SAFEBOOT_N", 22.86),
                                   ("9", "GNSS_RESET_N", "TP101", "RESET_N", 38.1)):
        x, y = u[pin]
        w.path((x, y), (x - dx, y))
        w.part(ref, P.TP_PAD(), x - dx, y - 3.81, {"1": "~" + net}, value=val)
        s.move_field(ref, "Reference", x - dx - 1.27, y - 7.62, "right")
        s.move_field(ref, "Value", x - dx - 1.27, y - 5.08, "right")
    # ---------------- RF_IN: patch via 0R (fitted) or u.FL via 47p (DNP), ESD (DNP)
    rx, ry = u["11"]
    n1 = (XU + 43.18, ry)
    w.path((rx, ry), n1)
    l, r = w.h("R102", P.R0(), n1[0], ry, "~GNSS_RF", "~GNSS_ANT", rot=270, value="0R patch", fields="above")
    w.path(r, (r[0] + 15.24, ry))
    w.part("AE101", P.GNSS_PATCH(), r[0] + 25.4, ry, {"1": "~GNSS_ANT"})
    y2 = ry + 27.94
    w.path(n1, (n1[0], y2))
    d = w.part("D101", P.ESD101(), n1[0] + 16.51, ry + 10.16, {"1": "~GNSS_RF", "2": "GND"}, dnp=True)
    w.path((n1[0], d["1"][1]), d["1"])
    s.move_field("D101", "Reference", n1[0] + 24.13, ry + 8.89, "left")
    s.move_field("D101", "Value", n1[0] + 24.13, ry + 11.43, "left")
    l, r = w.h("C104", P.C("47p"), n1[0], y2, "~GNSS_RF", "~GNSS_UFL", rot=270, dnp=True, value="47p DC block",
               fields="below")
    n2 = (r[0] + 12.7, y2)
    n3 = (n2[0] + 33.02, y2)
    w.path(r, n2, n3)
    j = w.part("J101", P.UFL(), n2[0] + 10.16, y2 + 10.16, {"1": "~GNSS_UFL", "2": "GND"}, dnp=True)
    w.path(n2, (n2[0], j["1"][1]), j["1"])
    # bias-T stack on the u.FL line: VCC_RF - R103 10R - BIAS (C105 10n) - L101 27n - UFL
    t, bias = w.v("R103", P.R("10", "1206"), n3[0], y2 - 30.48, "~GNSS_VCC_RF", "~GNSS_BIAS", dnp=True)
    w.label("GNSS_VCC_RF", n3[0], y2 - 30.48)
    w.hcap_gnd("C105", P.C("10n"), n3[0], bias[1], "~GNSS_BIAS", dx=15.24, dnp=True)
    t, b2 = w.v("L101", P.L27N(), n3[0], bias[1], "~GNSS_BIAS", "~GNSS_UFL", dnp=True)
    s.text("RF_IN: 50 Ohm coplanar feed - passive patch via R102 0R (fitted) or u.FL active antenna via C104 (DNP),"
           " ESD D101 (DNP), bias-T R103 / C105 / L101 (DNP)", XU - 50.8, y2 + 25.4, 1.5, True)
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 150, 410)]
    f.y = 160.02
    f.notes(
        "DESIGN NOTES (u-blox MAX-M10S integration manual UBX-20053088, datasheet UBX-20035208)\n"
        "- VCC and V_IO tied to GNSS_VCC = +3V3_SENS via FB101 (BLM18PG221SN1D, DCR 0.1 Ohm < u-blox 0.2 Ohm limit) with\n"
        "  C106 10 uF on the harness side: keeps the GNSS pulses off the shared sensor rail. VIO_SEL open = 3.3 V I/O.\n"
        "  u-blox gives no decoupling values: 10 uF + 100 nF at the VCC/V_IO pins is a design choice.\n"
        "- V_BCKP: u-blox says leave open when no backup supply is used (it does NOT say tie to VCC), so it is open by default.\n"
        "  Hot-start option: fit R101 (1k from +3V3_SENS) + C103 (backup cap) or replace C103 with a small cell.\n"
        "- RESET_N / SAFEBOOT_N / EXTINT to test pads only (internal pull-ups). Never put a capacitor on RESET_N.\n"
        "  SDA/SCL, LNA_EN unused -> open. UART: TXD -> GNSS_RX (Teensy RX1), RXD <- GNSS_TX (Teensy TX1).\n"
        "- RF_IN has an internal DC block and 50 Ohm match: patch feed -> R102 0R -> RF_IN on a short 50 Ohm coplanar line.\n"
        "- Active nose-cone antenna: remove R102, fit J101 + C104 (47 pF C0G) + bias-T R103 10R / C105 10 nF / L101 27 nH\n"
        "  (u-blox Fig. 28/37, Table 52; VCC_RF = VCC - 0.1 V, max 50 mA).\n"
        "- D101 ESD101-B1 (0.2 pF) DNP: u-blox names no RF_IN ESD part; fit for an external (u.FL) antenna.\n"
        "- PATCH: Taoglas CGGBP.18.4.A.02 on the TOP side (facing the nose), centred, solid GND (L1/L2) under it, 3 mm\n"
        "  keep-out at the feed; Taoglas characterises it on 70x70 mm ground - our Ø70 mm round board is slightly smaller.",
        page_w=420, page_h=297)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES", "RF_IN:"))
    s.box(15.24, 15.24, 248.92, 152.4, "GNSS u-blox MAX-M10S-00B (UART to core Serial1, TIMEPULSE = PPS) on +3V3_SENS")
    s.notes_box(254, 15.24, 403.86, 152.4, "Design notes")
    s.text("option to switch between" + chr(10) + "passive / active antenna", 235.46, 99.82)  # Ben's note
    return s


# ------------------------------------------------------------------ sheet 2
def radio():
    s = Sheet("radio", "Radio: Ebyte E28-2G4M20S (SX1281 2.4 GHz, 20 dBm) on SPI0", page=3,
              comments=(BOARD, "Sheet 2/4: radio"))
    w = W(s)
    s.text("E28-2G4M20S on +3V3_RF (bottom side), DIO1 = IRQ, IPEX antenna connector on the module", 20.32, 25.4, 2.0, True)
    XU, YU = 139.7, 76.2
    u = w.part("U201", P.E28(), XU, YU, {"1": "~+3V3_RF", "2": "GND", "7": "~GND", "10": "~GND", "16": "~GND",
                                        "6": "^RADIO_NSS", "5": "^RADIO_SCK", "4": "^RADIO_MOSI", "3": "^RADIO_MISO",
                                        "11": "^RADIO_RST", "9": "~^RADIO_TXEN", "8": "~RADIO_RXEN",
                                        "12": "^RADIO_BUSY", "13": "^RADIO_IRQ", "14": "NC", "15": "NC"})
    s.move_field("U201", "Reference", XU + 15.24, YU - 19.05, "left")
    s.move_field("U201", "Value", XU + 15.24, YU - 16.51, "left")
    x, y = u["1"]
    yr = y - 12.7
    w.path((x, y), (x, yr), (x - 10.16, yr), (x - 20.32, yr), (x - 30.48, yr), (x - 38.1, yr))
    w.pwr("+3V3_RF", x - 38.1, yr)
    w.v("C203", P.C("100n"), x - 10.16, yr, "~+3V3_RF", "GND")
    w.v("C202", P.C("10u25"), x - 20.32, yr, "~+3V3_RF", "GND")
    w.v("C201", P.C("22u16"), x - 30.48, yr, "~+3V3_RF", "GND")
    w.part("AE201", P.ANT24(), XU + 50.8, YU - 30.48, {})
    # ---------------- PA / LNA switch
    s.text("PA / LNA switch: TX_EN = RADIO_TXEN (Teensy pin 17), RX_EN = NOR(TXEN, RFOFF)", 152.4, 116.84, 2.0, True)
    tx, rx = u["9"], u["8"]
    XN, YN = 91.44, YU + 40.64
    g = w.part("U202", P.LVC1G02(), XN, YN, {"1": "~^RADIO_TXEN", "2": "~^RADIO_RFOFF", "4": "~RADIO_RXEN",
                                            "5": "~+3V3_RF", "3": "GND"})
    s.move_field("U202", "Reference", XN + 3.81, YN + 8.89, "left")
    s.move_field("U202", "Value", XN + 3.81, YN + 11.43, "left")
    # NOR output -> RX_EN (and the RXEN test pad)
    o = g["4"]
    xu = rx[0] - 5.08
    w.path(o, (o[0] + 5.08, o[1]), (xu, o[1]), (xu, rx[1]), rx)
    w.part("TP201", P.TP_PAD(), o[0] + 5.08, o[1] - 3.81, {"1": "~RADIO_RXEN"}, value="RXEN")
    s.move_field("TP201", "Reference", o[0] + 6.35, o[1] - 7.62, "left")
    s.move_field("TP201", "Value", o[0] + 6.35, o[1] - 5.08, "left")
    # NOR supply: short rail right above the gate (below the TXEN line), 100n to the right
    vx, vy = g["5"]
    w.rail_cap("C204", P.C("100n"), (vx, vy), "+3V3_RF", right=False, up=12.7)
    # TXEN: E28 TX_EN <- line <- hierarchical label, branch down into NOR input 1, 100k pull-down
    i1, i2 = g["1"], g["2"]
    xn = i1[0] - 5.08
    w.path(tx, (xn, tx[1]), (xn, i1[1]), i1)
    xr = xn - 20.32
    w.path((xn, tx[1]), (xr - 10.16, tx[1]))
    w.hlabel("RADIO_TXEN", xr - 10.16, tx[1], "input", right=False)
    w.v("R201", P.R("100k"), xr, tx[1], "~^RADIO_TXEN", "GND", label_side="left")
    # RFOFF: NOR input 2 <- 10k pull-up to +3V3_RF <- hierarchical label
    xp = i2[0] - 10.16
    w.path(i2, (xp - 5.08, i2[1]))
    w.pullup("R202", P.R("10k"), xp, i2[1], "+3V3_RF", "~^RADIO_RFOFF")
    w.hlabel("RADIO_RFOFF", xp - 5.08, i2[1], "input", right=False)
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 150, 230)]
    f.x, f.y = 237.0, 120.0
    s.text("SWITCH TRUTH TABLE\nTXEN RFOFF | TX_EN RX_EN | mode\n  1    0   |   1     0   | TX (PA on)\n"
           "  0    0   |   0     1   | RX (LNA on)\n  x    1   |   x     0   | off (TXEN low: both off)\n"
           "boot: TXEN 100k pull-down, RFOFF 10k pull-up -> both off", 152.4, 124.46, 1.27)
    f.newline()
    f.notes(
        "DESIGN NOTES (Ebyte E28-2G4M20S user manual, chip SX1281)\n"
        "- TX_EN (pin 9) and RX_EN (pin 8) are host-driven, active-high PA / LNA enables. The SX128x has no automatic\n"
        "  RF-switch DIO (unlike SX126x DIO2), so the MCU must drive them (as ExpressLRS E28 targets do).\n"
        "- Teensy had no free pin: pin 17 was freed by moving the BMI088 gyro INT3 to the TCA9535 (core board).\n"
        "  One fast GPIO (TXEN) switches TX/RX through the NOR gate; RFOFF (TCA9535 P14, slow) turns both amps off.\n"
        "- Supply 1.8-3.6 V (>= 3.3 V for full power), 140 mA TX bursts: 22 uF + 10 uF + 100 nF at pin 1. Ebyte gives no values.\n"
        "  Set SX1281 output to about -2 dBm for 20 dBm at the module output (Ebyte recommendation).\n"
        "- NRESET has a 50k internal pull-up (+10k pull-up on the core board). DIO2/DIO3 unused.\n"
        "- Antenna: Molex 1461530100 2.4 GHz flex antenna (100 mm U.FL lead) plugged into the module IPEX, stuck to the\n"
        "  bay wall. No ESD footprint is possible in that path (connector on the module); handle the antenna with ESD care.\n"
        "- Module on the BOTTOM side; keep copper away from under its antenna end; module is 26.5 x 15 mm.\n"
        "- E28 land pattern built from the manual drawing (pitch 1.27 mm): verify against Ebyte's drawing before layout.",
        page_w=420, page_h=297)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES", "SWITCH TRUTH TABLE"))
    s.box(15.24, 15.24, 248.92, 147.32,
          "Radio E28-2G4M20S on +3V3_RF (bottom), DIO1 = IRQ, PA/LNA: TX_EN = TXEN, RX_EN = NOR(TXEN, RFOFF)")
    s.notes_box(254, 15.24, 403.86, 147.32, "Design notes")
    return s


# ------------------------------------------------------------------ sheet 3
def magnetometer():
    s = Sheet("magnetometer", "Magnetometer: Memsic MMC5983MA on I2C (0x30)", page=4, comments=(BOARD, "Sheet 3/4: magnetometer"))
    w = W(s)
    s.text("MMC5983MA, I2C mode (CS tied to VDDIO), address 0x30", 20.32, 25.4, 2.0, True)
    XU, YU = 139.7, 81.28
    u = w.part("U301", P.MMC5983MA(), XU, YU, {"16": "~^I2C_SDA", "1": "~^I2C_SCL", "4": "~+3V3_SENS", "5": "NC",
                                              "15": "~MAG_INT", "10": "~MAG_CAP", "3": "NC", "6": "NC", "7": "NC",
                                              "8": "NC", "12": "NC", "14": "NC", "2": "~+3V3_SENS",
                                              "13": "~+3V3_SENS", "9": "GND", "11": "~GND"})
    s.move_field("U301", "Reference", XU + 20.32, YU - 19.05, "left")
    s.move_field("U301", "Value", XU + 20.32, YU - 16.51, "left")
    # VDD + VDDIO joined at the rail, 1u at VDD (left), 100n at VDDIO (right)
    (x1, y), (x2, _) = u["2"], u["13"]
    xm = (x1 + x2) / 2
    yr = y - 25.4
    w.path((x1, y), (x1, yr), (xm, yr), (x2, yr), (x2, y))
    w.pwr("+3V3_SENS", xm, yr)
    w.hcap_gnd("C301", P.C("1u25"), x1, yr, "~+3V3_SENS", right=False, value="1u VDD")
    w.hcap_gnd("C303", P.C("100n"), x2, yr, "~+3V3_SENS", right=True, value="100n VDDIO")
    # I2C (pull-ups DNP: the core board has them), staggered so neither pull-up crosses a line
    xn = u["16"][0] - 10.16
    for p, name, ref in (("16", "I2C_SDA", "R301"), ("1", "I2C_SCL", "R302")):
        x, y = u[p]
        w.path((x, y), (xn - 5.08, y))
        w.pullup(ref, P.R("4.7k"), xn, y, "+3V3_SENS", "~^" + name, dnp=True)
        w.hlabel(name, xn - 5.08, y, "bidirectional", right=False)
        xn -= 27.94
    # CS tied high (I2C mode): run left under the I2C rows, rail symbol clear of everything
    x, y = u["4"]
    w.path((x, y), (xn + 2.54, y))
    w.pwr("+3V3_SENS", xn + 2.54, y)
    # CAP: 10u right at the pin
    x, y = u["10"]
    w.path((x, y), (x + 7.62, y))
    w.v("C302", P.C("10u25"), x + 7.62, y, "~MAG_CAP", "GND", value="10u CAP")
    # INT: to a test pad only (no free MCU pin)
    x, y = u["15"]
    w.path((x, y), (x + 25.4, y))
    w.part("TP301", P.TP_PAD(), x + 25.4, y - 3.81, {"1": "~MAG_INT"}, value="MAG_INT")
    s.move_field("TP301", "Reference", x + 26.67, y - 7.62, "left")
    s.move_field("TP301", "Value", x + 26.67, y - 5.08, "left")
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 130, 410)]
    f.y = 137.16
    f.notes(
        "DESIGN NOTES (MMC5983MA datasheet Rev A)\n"
        "- I2C address 0x30: no clash with INA237 (0x40, power board) or TCA9535 (0x20, core board).\n"
        "- CAP (pin 10): 10 uF low-ESR X5R right at the pin (SET/RESET supply, datasheet minimum 10 uF). VDD 1 uF.\n"
        "  100 nF on VDDIO is an addition (the datasheet circuit shows none).\n"
        "- INT (active high, hi-Z until enabled) to a test pad only - no free pin on the core.\n"
        "- Bus pull-ups are on the core board (4.7k); R301/R302 DNP for stand-alone testing.\n"
        "- PLACEMENT: as far as possible from the E28 module/antenna, the LDO/buck inductors and any current-carrying\n"
        "  traces; no traces under the sensor or on the opposite side; no magnetisable parts nearby (shield cans, battery,\n"
        "  steel screws - use brass/nylon M2.5 hardware near it). Fields > 10 G need a SET/RESET pulse afterwards.",
        page_w=420, page_h=297)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((15, 20, 200, 115, 0, 12.7))
    s.box(15.24, 15.24, 200.66, 129.54, "Magnetometer MMC5983MA, I2C mode (CS tied to VDDIO), address 0x30")
    s.notes_box(205.74, 15.24, 403.86, 129.54, "Design notes")
    return s


# ------------------------------------------------------------------ sheet 4
def stack_interface():
    s = Sheet("stack_interface", "Harness to core board (J401 radio GH-15, J402 GNSS/mag GH-8), test points", page=5,
              comments=(BOARD, "Sheet 4/4: stack_interface"))
    w = W(s)
    s.text("Harness connectors - pin-for-pin mates of core J603 / J604 (tools/schgen/stack_pinout.py)", 15.24, 25.4, 2.0, True)

    def fan_conn(ref, part, pins, XS, Y1, P_, xh):
        """Pins on the left, pin k fanned out to row Y1 + P_*(k-1) (staircase: no crossings); hierarchical label at
        xh, rails with an up symbol, a repeated rail pin joins row 1, GND pins get their own down symbol."""
        N = len(pins)
        c = {str(i + 1): ("~" + n if n in sch.POWER else "~^" + n) for i, n in enumerate(pins)}
        j = w.part(ref, part, XS + 7.62, Y1 + 2.54 * ((N - 1) // 2), c)
        s.move_field(ref, "Reference", XS + 10.16, Y1 - 3.81, "left")
        s.move_field(ref, "Value", XS + 10.16, Y1 - 1.27, "left")
        for i, n in enumerate(pins):
            k = i + 1
            px, py = j[str(k)]
            xk = XS - 2.54 * (N + 2 - k)
            yk = Y1 + P_ * (k - 1)
            if n == "GND":
                w.path((px, py), (xk, py))
                w.gnd(xk, py, text=False)
            elif k > 1 and n == pins[0] and n in sch.POWER:
                w.path((px, py), (xk, py), (xk, Y1))
            elif k == 1:
                w.path((xh + 12.7, Y1), (px, py))
                w.pwr(n, xh + 12.7, Y1)
            else:
                w.path((xh, yk), (xk, yk), (xk, py), (px, py))
                w.hlabel(n, xh, yk, "passive", right=False)
    fan_conn("J401", P.CONN("BM15B-GHS-TBT", 15), RF_J603, 116.84, 40.64, 5.08, 66.04)
    fan_conn("J402", P.CONN("BM08B-GHS-TBT", 8), RF_J604, 241.3, 40.64, 5.08, 200.66)
    tbl = ("HARNESS PINOUT" + chr(10) + "J401 radio = core J603 (BM15B-GHS-TBT)" + chr(10) +
           chr(10).join("%2d: %s" % (i + 1, n) for i, n in enumerate(RF_J603)) +
           chr(10) + "J402 GNSS / mag = core J604 (BM08B-GHS-TBT)" + chr(10) +
           chr(10).join("%2d: %s" % (i + 1, n) for i, n in enumerate(RF_J604)))
    s.text(tbl, 287.02, 38.1, 1.27)
    # ---- test points
    s.text("Test points: rails (Keystone 5019), UART / PPS / I2C / radio (1 mm copper pads)", 15.24, 132.08, 2.0, True)
    n = 401
    x = 25.4
    for net in ("+3V3_RF", "+3V3_SENS"):
        w.part("TP%d" % n, P.TP(), x, 149.86, {"1": net}, rot=180, value=net)
        s.move_field("TP%d" % n, "Reference", x + 2.54, 152.4, "left")
        s.move_field("TP%d" % n, "Value", x + 2.54, 154.94, "left")
        n += 1
        x += 22.86
    for net in ("GND", "GND"):
        w.part("TP%d" % n, P.TP(), x, 149.86, {"1": "GND"}, value=net)
        s.move_field("TP%d" % n, "Reference", x + 2.54, 147.32, "left")
        s.move_field("TP%d" % n, "Value", x + 2.54, 149.86, "left")
        n += 1
        x += 15.24
    x, y = 25.4, 170.18
    for net in ("GNSS_TX", "GNSS_RX", "GNSS_PPS", "I2C_SDA", "I2C_SCL", "RADIO_IRQ", "RADIO_BUSY", "RADIO_TXEN"):
        e = w.part("TP%d" % n, P.TP_PAD(), x, y, {"1": "~^" + net}, value=net)
        s.move_field("TP%d" % n, "Reference", x + 2.54, y - 2.54, "left")
        s.move_field("TP%d" % n, "Value", x + 2.54, y, "left")
        ex, ey = e["1"]
        w.path((ex, ey), (ex, ey + 2.54), (ex + 5.08, ey + 2.54))
        w.hlabel(net, ex + 5.08, ey + 2.54, "passive")
        n += 1
        x += 27.94
    s.text("Power flags (rails arrive through the harness only)", 15.24, 190.5, 1.5, True)
    s.pwr_flag("+3V3_RF", 30, 203.2, gap=12.7)
    s.pwr_flag("+3V3_SENS", 75, 203.2, gap=12.7)
    s.pwr_flag("GND", 120, 203.2, gap=12.7)
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 210, 410)]
    f.y = 215.9
    f.notes(
        "DESIGN NOTES\n"
        "- Rails come from the core board: +3V3_RF (TLV75533, radio) and +3V3_SENS (TPS7A2033, GNSS + magnetometer).\n"
        "- J401/J402 net lists are the same Python lists the core generator uses, so pin n mates pin n.\n"
        "- All signals 3.3 V logic. GNSS_TX = Teensy TX1 -> GNSS RXD, GNSS_RX = GNSS TXD -> Teensy RX1.",
        page_w=420, page_h=297)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES", "HARNESS PINOUT"))
    s.move((15, 192, 140, 210, 256.54, -38.1))
    s.set_text("HARNESS PINOUT", 279.4, 27.94)
    s.box(15.24, 15.24, 269.24, 116.84, "Harness connectors: pin-for-pin mates of core J603 / J604")
    s.box(274.32, 15.24, 403.86, 116.84, "Harness pinout")
    s.box(15.24, 121.92, 269.24, 180.34, "Test points: rails (Keystone 5019), UART / PPS / I2C / radio (1 mm pads)")
    s.notes_box(274.32, 121.92, 403.86, 180.34, "Design notes + Power flags")
    return s


SHEETS = [gnss, radio, magnetometer, stack_interface]


def root(children):
    r = Sheet("rf", BOARD.replace(", 2026-12-06", ""), paper="A3", page=1,
              comments=("Root sheet", "3-board stack (RF / Core / Power-IO), Ø70 mm, 3-inch airframe"))
    r.uuid = sch.Q(ROOT_UUID)
    r.inst_path = "/" + ROOT_UUID
    pos = {"gnss": (45, 30), "radio": (165, 30), "magnetometer": (165, 100), "stack_interface": (290, 30)}
    for c in children:
        x, y = pos[c.name]
        r.sheet_block(c, x, y, 50, [(p, "passive") for p in sorted(c.hlabels)], [], c.page)
    for i in range(4):
        r.place("H%d" % (i + 1), P.HOLE(), 250 + 15 * i, 232, {})
    r.textbox(
        "BOARD NOTES - " + BOARD + "\n"
        "- Outline: round, Ø70 mm, 1.6 mm JLC04161H-7628, 4 layers: L1 RF + parts, L2 solid GND (RF reference), L3 signals + GND, L4 GND + radio\n"
        "- Mounting: 4x M2.5 holes (H1-H4, NPTH 2.7 mm) on Ø60 mm bolt circle, 90° spacing (same as Core / Power-IO)\n"
        "- RF feeds: 50 Ohm grounded coplanar waveguide on L1 referenced to L2; compute width/gap with the fab's\n"
        "  impedance calculator for the ordered 4-layer stack-up (patch feed on L4 over L3 GND), keep feeds short, GND via fences\n"
        "- GNSS patch (Taoglas CGGBP.18.4.A.02) on TOP, centred, facing the nose; solid GND under it\n"
        "- Radio module (E28-2G4M20S) on BOTTOM; flex antenna on the bay wall via the module IPEX lead\n"
        "- Magnetometer: keep away from the radio module, its antenna lead and any inductors / high-current traces\n"
        "\n"
        "RAILS (from core board): +3V3_RF 3.3 V (radio, 140 mA TX)   +3V3_SENS 3.3 V (GNSS, magnetometer)\n"
        "Sheet pins on this page connect by label name; global rails use power symbols.",
        20, 210, 215, 75)
    return r


def write(sheet, is_root=False):
    path = os.path.join(OUT, sheet.name + ".kicad_sch")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(sheet.render(ROOT_UUID, is_root=is_root))
    return path


def main(only=None):
    symgen.build(custom_symbols())
    fpgen.build()
    children = [fn() for fn in SHEETS if not only or fn.__name__ in only]
    for c in children:
        write(c)
    r = root(children)
    write(r, is_root=True)
    return children, r


if __name__ == "__main__":
    main(sys.argv[1:] or None)
