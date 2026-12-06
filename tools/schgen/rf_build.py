"""RocketX Avionics RF board, rev A - schematic generator.
Run: python rf_build.py [sheet ...]   (no args = all sheets). Writes avionics/rf/*.kicad_sch."""
import os
import sys
import sch
import symgen
import fpgen
from sch import Sheet, Flow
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
    f = Flow(s, 20, 25, 400)
    f.heading("u-blox MAX-M10S-00B (UART to core Serial1, TIMEPULSE = PPS) on +3V3_SENS")
    f.place("U101", P.MAXM10S(), {"1": "GND", "10": "GND", "12": "GND", "2": "^GNSS_RX", "3": "^GNSS_TX",
                                   "4": "^GNSS_PPS", "5": "GNSS_EXTINT", "6": "GNSS_VBCKP", "7": "+3V3_SENS",
                                   "8": "+3V3_SENS", "9": "GNSS_RESET_N", "11": "GNSS_RF", "13": "NC", "14": "GNSS_VCC_RF",
                                   "15": "NC", "16": "NC", "17": "NC", "18": "GNSS_SAFEBOOT_N"})
    f.place("C101", P.C("10u25"), {"1": "+3V3_SENS", "2": "GND"})
    f.place("C102", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"})
    f.place("R101", P.R("1k"), {"1": "+3V3_SENS", "2": "GNSS_VBCKP"}, dnp=True)
    f.place("C103", P.C("22u16"), {"1": "GNSS_VBCKP", "2": "GND"}, dnp=True)
    f.newline()
    f.place("TP101", P.TP_PAD(), {"1": "GNSS_RESET_N"}, value="RESET_N")
    f.place("TP102", P.TP_PAD(), {"1": "GNSS_SAFEBOOT_N"}, value="SAFEBOOT_N")
    f.place("TP103", P.TP_PAD(), {"1": "GNSS_EXTINT"}, value="EXTINT")
    s.pwr_flag("GNSS_VBCKP", f.x + 15, f.y + 8, gap=12.7)
    f.skip(40)
    f.newline()
    f.heading("RF_IN: 50 Ohm coplanar feed - passive patch (fitted) or u.FL active antenna (DNP)")
    f.place("AE101", P.GNSS_PATCH(), {"1": "GNSS_ANT"})
    f.place("R102", P.R0(), {"1": "GNSS_ANT", "2": "GNSS_RF"}, value="0R patch")
    f.place("D101", P.ESD101(), {"1": "GNSS_RF", "2": "GND"}, dnp=True)
    f.place("C104", P.C("47p"), {"1": "GNSS_UFL", "2": "GNSS_RF"}, dnp=True, value="47p DC block")
    f.place("J101", P.UFL(), {"1": "GNSS_UFL", "2": "GND"}, dnp=True)
    f.newline()
    f.heading("Active-antenna bias-T (all DNP): VCC_RF - 10R - 10n - 27 nH onto the u.FL line")
    f.place("R103", P.R("10", "1206"), {"1": "GNSS_VCC_RF", "2": "GNSS_BIAS"}, dnp=True)
    f.place("C105", P.C("10n"), {"1": "GNSS_BIAS", "2": "GND"}, dnp=True)
    f.place("L101", P.L27N(), {"1": "GNSS_BIAS", "2": "GNSS_UFL"}, dnp=True)
    f.newline()
    f.notes(
        "DESIGN NOTES (u-blox MAX-M10S integration manual UBX-20053088, datasheet UBX-20035208)\n"
        "- VCC and V_IO tied to +3V3_SENS (u-blox 3.3 V reference design); VIO_SEL open = 3.3 V I/O. No series R > 0.2 Ohm on VCC.\n"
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
    return s


# ------------------------------------------------------------------ sheet 2
def radio():
    s = Sheet("radio", "Radio: Ebyte E28-2G4M20S (SX1281 2.4 GHz, 20 dBm) on SPI0", page=3,
              comments=(BOARD, "Sheet 2/4: radio"))
    f = Flow(s, 20, 25, 400)
    f.heading("E28-2G4M20S on +3V3_RF (bottom side), DIO1 = IRQ, IPEX antenna connector on the module")
    f.place("U201", P.E28(), {"1": "+3V3_RF", "2": "GND", "7": "GND", "10": "GND", "16": "GND",
                               "6": "^RADIO_NSS", "5": "^RADIO_SCK", "4": "^RADIO_MOSI", "3": "^RADIO_MISO",
                               "11": "^RADIO_RST", "9": "^RADIO_TXEN", "8": "RADIO_RXEN", "12": "^RADIO_BUSY",
                               "13": "^RADIO_IRQ", "14": "NC", "15": "NC"})
    f.place("C201", P.C("22u16"), {"1": "+3V3_RF", "2": "GND"})
    f.place("C202", P.C("10u25"), {"1": "+3V3_RF", "2": "GND"})
    f.place("C203", P.C("100n"), {"1": "+3V3_RF", "2": "GND"})
    f.place("AE201", P.ANT24(), {})
    f.newline()
    f.heading("PA / LNA switch: TX_EN = RADIO_TXEN (Teensy pin 17), RX_EN = NOR(TXEN, RFOFF)")
    f.place("U202", P.LVC1G02(), {"1": "^RADIO_TXEN", "2": "^RADIO_RFOFF", "4": "RADIO_RXEN", "5": "+3V3_RF", "3": "GND"})
    f.place("C204", P.C("100n"), {"1": "+3V3_RF", "2": "GND"})
    f.place("R201", P.R("100k"), {"1": "^RADIO_TXEN", "2": "GND"})
    f.place("R202", P.R("10k"), {"1": "+3V3_RF", "2": "^RADIO_RFOFF"})
    f.place("TP201", P.TP_PAD(), {"1": "RADIO_RXEN"}, value="RXEN")
    f.newline()
    f.text("SWITCH TRUTH TABLE\nTXEN RFOFF | TX_EN RX_EN | mode\n  1    0   |   1     0   | TX (PA on)\n"
           "  0    0   |   0     1   | RX (LNA on)\n  x    1   |   x     0   | off (TXEN low: both off)\n"
           "boot: TXEN 100k pull-down, RFOFF 10k pull-up -> both off", width=48)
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
    return s


# ------------------------------------------------------------------ sheet 3
def magnetometer():
    s = Sheet("magnetometer", "Magnetometer: Memsic MMC5983MA on I2C (0x30)", page=4, comments=(BOARD, "Sheet 3/4: magnetometer"))
    f = Flow(s, 20, 25, 400)
    f.heading("MMC5983MA, I2C mode (CS tied to VDDIO), address 0x30")
    f.place("U301", P.MMC5983MA(), {"16": "^I2C_SDA", "1": "^I2C_SCL", "4": "+3V3_SENS", "5": "NC", "15": "MAG_INT",
                                     "10": "MAG_CAP", "3": "NC", "6": "NC", "7": "NC", "8": "NC", "12": "NC", "14": "NC",
                                     "2": "+3V3_SENS", "13": "+3V3_SENS", "9": "GND", "11": "GND"})
    f.place("C301", P.C("1u25"), {"1": "+3V3_SENS", "2": "GND"}, value="1u VDD")
    f.place("C302", P.C("10u25"), {"1": "MAG_CAP", "2": "GND"}, value="10u CAP")
    f.place("C303", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, value="100n VDDIO")
    f.place("TP301", P.TP_PAD(), {"1": "MAG_INT"}, value="MAG_INT")
    f.place("R301", P.R("4.7k"), {"1": "+3V3_SENS", "2": "^I2C_SDA"}, dnp=True)
    f.place("R302", P.R("4.7k"), {"1": "+3V3_SENS", "2": "^I2C_SCL"}, dnp=True)
    f.newline()
    f.notes(
        "DESIGN NOTES (MMC5983MA datasheet Rev A)\n"
        "- I2C address 0x30: no clash with INA228 (0x40, power board) or TCA9535 (0x20, core board).\n"
        "- CAP (pin 10): 10 uF low-ESR X5R right at the pin (SET/RESET supply, datasheet minimum 10 uF). VDD 1 uF.\n"
        "  100 nF on VDDIO is an addition (the datasheet circuit shows none).\n"
        "- INT (active high, hi-Z until enabled) to a test pad only - no free pin on the core.\n"
        "- Bus pull-ups are on the core board (4.7k); R301/R302 DNP for stand-alone testing.\n"
        "- PLACEMENT: as far as possible from the E28 module/antenna, the LDO/buck inductors and any current-carrying\n"
        "  traces; no traces under the sensor or on the opposite side; no magnetisable parts nearby (shield cans, battery,\n"
        "  steel screws - use brass/nylon M2.5 hardware near it). Fields > 10 G need a SET/RESET pulse afterwards.",
        page_w=420, page_h=297)
    return s


# ------------------------------------------------------------------ sheet 4
def stack_interface():
    s = Sheet("stack_interface", "Harness to core board (J401 radio GH-15, J402 GNSS/mag GH-8), test points", page=5,
              comments=(BOARD, "Sheet 4/4: stack_interface"))
    f = Flow(s, 20, 25, 400)
    f.heading("Harness connectors - pin-for-pin mates of core J603 / J604 (tools/schgen/stack_pinout.py)")
    f.place("J401", P.CONN("BM15B-GHS-TBT", 15), {str(i + 1): g(n) for i, n in enumerate(RF_J603)})
    f.place("J402", P.CONN("BM08B-GHS-TBT", 8), {str(i + 1): g(n) for i, n in enumerate(RF_J604)})
    tbl = ("HARNESS PINOUT\nJ401 radio = core J603 (BM15B-GHS-TBT)\n" +
           "\n".join("%2d: %s" % (i + 1, n) for i, n in enumerate(RF_J603)) +
           "\nJ402 GNSS / mag = core J604 (BM08B-GHS-TBT)\n" + "\n".join("%2d: %s" % (i + 1, n) for i, n in enumerate(RF_J604)))
    f.text(tbl, width=45)
    f.newline()
    f.heading("Test points: rails (Keystone 5019), UART / PPS / I2C / radio (1 mm copper pads)")
    n = 401
    for net in ("+3V3_RF", "+3V3_SENS", "GND", "GND"):
        f.place("TP%d" % n, P.TP(), {"1": net}, value=net)
        n += 1
    f.newline()
    for net in ("GNSS_TX", "GNSS_RX", "GNSS_PPS", "I2C_SDA", "I2C_SCL", "RADIO_IRQ", "RADIO_BUSY", "RADIO_TXEN"):
        f.place("TP%d" % n, P.TP_PAD(), {"1": "^" + net}, value=net)
        n += 1
    f.newline()
    s.pwr_flag("+3V3_RF", 30, f.y + 5, gap=12.7)
    s.pwr_flag("+3V3_SENS", 75, f.y + 5, gap=12.7)
    s.pwr_flag("GND", 120, f.y + 5, gap=12.7)
    f.rows.append((f.y, f.y + 12, 150))
    f.y += 15
    f.notes(
        "DESIGN NOTES\n"
        "- Rails come from the core board: +3V3_RF (TLV75533, radio) and +3V3_SENS (TPS7A2033, GNSS + magnetometer).\n"
        "- J401/J402 net lists are the same Python lists the core generator uses, so pin n mates pin n.\n"
        "- All signals 3.3 V logic. GNSS_TX = Teensy TX1 -> GNSS RXD, GNSS_RX = GNSS TXD -> Teensy RX1.",
        page_w=420, page_h=297)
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
        "- Outline: round, Ø70 mm, 1.0 mm thick, 4 layers: L1 RF + parts, L2 solid GND (RF reference), L3 power/signals, L4 GND + radio\n"
        "- Mounting: 4x M2.5 holes (H1-H4, NPTH 2.7 mm) on Ø60 mm bolt circle, 90° spacing (same as Core / Power-IO)\n"
        "- RF feeds: 50 Ohm grounded coplanar waveguide on L1 referenced to L2; compute width/gap with the fab's\n"
        "  impedance calculator for the ordered 1.0 mm 4-layer stack-up, keep feeds short, stitch GND vias along both sides\n"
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
