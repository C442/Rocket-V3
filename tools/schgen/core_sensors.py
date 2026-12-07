"""Core board sensor sheets (imu, baro). SPI1 = SCK1 27 / MOSI1 26 / MISO1 39, every device its own CS."""
from sch import Sheet, Flow
from wired import W
import parts as P

BOARD = "RocketX Avionics – Core board, rev A, 2026-12-06"
SPI = {"sck": "^SPI1_SCK", "mosi": "^SPI1_MOSI", "miso": "^SPI1_MISO"}


def _supply2(w, e, p1, p2, net, c1, c2, dnp=False):
    """VDD (left) + VDDIO (right) top pins joined at the rail, one symbol, one cap per pin on its own side."""
    (x1, y), (x2, _) = e[p1], e[p2]
    xm = (x1 + x2) / 2
    yr = y - 25.4
    w.path((x1, y), (x1, yr), (xm, yr), (x2, yr), (x2, y))
    w.pwr(net, xm, yr)
    for (ref, val, value), x, right in ((c1, x1, False), (c2, x2, True)):
        w.hcap_gnd(ref, P.C(val), x, yr, "~" + net, right=right, dnp=dnp, value=value)


def _fields(s, ref, x, y):
    s.move_field(ref, "Reference", x, y, "left")
    s.move_field(ref, "Value", x, y + 2.54, "left")


def _cs_pullup(w, e, pin, name, rref, rail, dx=20.32, rv="10k"):
    """Chip select: line left past the other labels, 10k pull-up up to the rail, hierarchical label at the end."""
    x, y = e[pin]
    xn = x - dx
    w.path((x, y), (xn - 5.08, y))
    w.pullup(rref, P.R(rv), xn, y, rail, "~^" + name)
    w.hlabel(name, xn - 5.08, y, "input", right=False)


def imu():
    s = Sheet("imu", "IMUs: ICM-45686 (primary), BMI088, ADXL375 high-g (DNP) on SPI1", page=4,
              comments=(BOARD, "Sheet 3/6: imu"))
    w = W(s)
    s.text("Primary IMU ICM-45686 (SPI1, CS pin 38, INT1 pin 33)", 20.32, 25.4, 2.0, True)
    e = w.part("U301", P.ICM45686(), 114.3, 68.58, {"14": SPI["mosi"], "13": SPI["sck"], "12": "~^ICM_CS",
                                                    "1": SPI["miso"], "4": "^ICM_INT1", "9": "NC", "2": "NC", "3": "NC",
                                                    "7": "NC", "10": "NC", "11": "NC", "8": "~+3V3_SENS",
                                                    "5": "~+3V3_SENS", "6": "GND"})
    _supply2(w, e, "8", "5", "+3V3_SENS", ("C301", "100n", "100n VDD"), ("C302", "100n", "100n VDDIO"))
    _fields(s, "U301", 114.3 + 17.78, 68.58 - 13.97)
    _cs_pullup(w, e, "12", "ICM_CS", "R301", "+3V3_SENS")
    s.text("Secondary IMU BMI088 (SPI1, accel CS pin 34 / INT1 pin 16, gyro CS pin 35 / INT3 via TCA9535 P13)",
           20.32, 109.22, 2.0, True)
    e = w.part("U302", P.BMI088(), 114.3, 152.4, {"8": SPI["sck"], "9": SPI["mosi"], "15": SPI["miso"],
                                                  "10": SPI["miso"], "14": "~^BMI_ACC_CS", "5": "~^BMI_GYR_CS",
                                                  "7": "~GND", "16": "^BMI_ACC_INT", "1": "NC",
                                                  "12": "^BMI_GYR_INT", "13": "NC", "3": "~+3V3_SENS",
                                                  "11": "~+3V3_SENS", "4": "GND", "6": "GND", "2": "GND"})
    _supply2(w, e, "3", "11", "+3V3_SENS", ("C303", "100n", "100n VDD"), ("C304", "100n", "100n VDDIO"))
    _fields(s, "U302", 114.3 + 17.78, 152.4 - 13.97)
    _cs_pullup(w, e, "14", "BMI_ACC_CS", "R302", "+3V3_SENS")
    _cs_pullup(w, e, "5", "BMI_GYR_CS", "R303", "+3V3_SENS", dx=45.72)
    x, y = e["7"]
    w.path((x, y), (x - 2.54, y))
    w.gnd(x - 2.54, y)
    s.text("High-g accelerometer ADXL375 - footprint only, DNP (SPI1, CS pin 40, INT1 via TCA9535 P11)",
           215.9, 25.4, 2.0, True)
    e = w.part("U303", P.ADXL375(), 297.18, 68.58, {"14": SPI["sck"], "13": SPI["mosi"], "12": SPI["miso"],
                                                    "7": "~^ADXL_CS", "8": "~^ADXL_INT1", "9": "NC", "3": "NC",
                                                    "11": "NC", "10": "NC", "6": "~+3V3_SENS", "1": "~+3V3_SENS",
                                                    "2": "GND", "4": "~GND", "5": "~GND"}, dnp=True)
    _supply2(w, e, "6", "1", "+3V3_SENS", ("C305", "1u25", "1u VS"), ("C306", "100n", "100n VDDIO"), dnp=True)
    _fields(s, "U303", 297.18 + 17.78, 68.58 - 11.43)
    _cs_pullup(w, e, "7", "ADXL_CS", "R304", "+3V3_SENS")
    x, y = e["8"]
    w.path((x, y), (x + 15.24, y))
    w.v("R305", P.R("100k"), x + 7.62, y, "~^ADXL_INT1", "GND")
    w.hlabel("ADXL_INT1", x + 15.24, y, "output")
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 185, 410)]
    f.y = 190.5
    f.notes(
        "DESIGN NOTES\n"
        "- PLACEMENT: put U301/U302 (and U303) within 10 mm of a mounting standoff (stiffest point, least board flex),\n"
        "  axes aligned with the board outline. No copper, vias or traces under the LGA parts (TDK AN-000393, Bosch).\n"
        "- All sensors on +3V3_SENS (TPS7A2033 low-noise LDO); SPI1 shared, each device has its own CS + 10k pull-up\n"
        "  (all deselected while the Teensy boots).\n"
        "- ICM-45686: 4-wire SPI is the default whenever CS is driven, max 24 MHz, mode 0/3. RESV pins 2,3,7,10,11 open,\n"
        "  INT2 open. 100 nF on VDD and VDDIO.\n"
        "- BMI088: PS = GND -> gyro SPI; SDO1 + SDO2 both on MISO; NC pin 2 to GND. Accel starts in I2C mode: one dummy\n"
        "  read (rising edge on CSB1) switches it to SPI. Unused INT2/INT4 left open (datasheet: do not connect). Max 10 MHz.\n"
        "- ADXL375 (DNP, footprint only): SPI mode 3, max 5 MHz. RESERVED pins open. ADI recommends 1 uF tantalum on VS;\n"
        "  1 uF X5R used (DNP). INT1 to TCA9535 with 100k pull-down so the expander input is defined when not fitted.",
        page_w=420, page_h=297)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((15, 10, 200, 100, 0, 12.7), (15, 100.1, 200, 185, 0, 22.86), (200, 10, 400, 100, 0, 12.7))
    s.box(15.24, 15.24, 200.66, 114.3, "Primary IMU ICM-45686 (SPI1, CS pin 38, INT1 pin 33)")
    s.box(15.24, 116.84, 200.66, 208.28, "Secondary IMU BMI088 (SPI1, accel CS 34 / INT1 16, gyro CS 35 / INT3 via IOX)")
    s.box(205.74, 15.24, 403.86, 114.3, "High-g accelerometer ADXL375, footprint only, DNP (SPI1, CS 40, INT1 via IOX P11)")
    s.notes_box(205.74, 116.84, 403.86, 208.28, "Design notes")
    return s


def baro():
    s = Sheet("baro", "Barometers: BMP581 and MS5607 on SPI1", page=5, comments=(BOARD, "Sheet 4/6: baro"))
    w = W(s)
    s.text("BMP581 (SPI1, CS pin 20, INT via TCA9535 P10)", 20.32, 25.4, 2.0, True)
    e = w.part("U401", P.BMP581(), 101.6, 63.5, {"2": SPI["sck"], "4": SPI["mosi"], "5": SPI["miso"],
                                                 "6": "~^BMP581_CS", "7": "^BMP581_INT", "10": "~+3V3_SENS",
                                                 "1": "~+3V3_SENS", "3": "GND", "8": "~GND", "9": "~GND"})
    _supply2(w, e, "10", "1", "+3V3_SENS", ("C401", "100n", "100n VDD"), ("C402", "100n", "100n VDDIO"))
    _fields(s, "U401", 101.6 + 17.78, 63.5 - 8.89)
    _cs_pullup(w, e, "6", "BMP581_CS", "R401", "+3V3_SENS")
    s.text("MS5607 (MS560702BA03-50, SPI1, CS pin 21)", 20.32, 104.14, 2.0, True)
    e = w.part("U402", P.MS5607(), 101.6, 142.24, {"1": "~+3V3_SENS", "2": "~GND", "3": "GND",
                                                   "4": "~^MS5607_CS", "5": "~^MS5607_CS",
                                                   "6": SPI["miso"], "7": SPI["mosi"], "8": SPI["sck"]})
    w.rail_cap("C403", P.C("100n"), e["1"], "+3V3_SENS", up=20.32)
    _fields(s, "U402", 101.6 + 10.16, 142.24 - 3.81)
    # CSB: label at the pin, pull-up drawn below (PS = GND is routed around the left side)
    xs, yc = e["4"]
    w.path((xs, yc), (xs - 7.62, yc))
    w.hlabel("MS5607_CS", xs - 7.62, yc, "input", right=False)
    w.path((xs - 2.54, yc), (xs - 2.54, yc + 10.16), (xs - 10.16, yc + 10.16))
    l, r = w.h("R402", P.R("10k"), xs - 22.86, yc + 10.16, "~+3V3_SENS", "~^MS5607_CS", fields="below")
    w.path(l, (l[0] - 5.08, l[1]))
    w.pwr("+3V3_SENS", l[0] - 5.08, l[1])
    px, py = e["2"]
    w.path((px, py), (px - 35.56, py), (px - 35.56, yc + 15.24))
    w.gnd(px - 35.56, yc + 15.24)
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 175, 410)]
    f.y = 180.34
    f.notes(
        "DESIGN NOTES\n"
        "- MECHANICAL: both barometers sit under one 3D-printed cap filled with open-cell foam (blocks light, airflow\n"
        "  transients and ejection-charge pressure spikes). Keep them next to each other, away from the LDOs and Teensy.\n"
        "- BMP581: no protocol pin; it starts in I2C/I3C mode and switches to SPI after CSB low + 16 SCK edges -> one dummy\n"
        "  CHIP_ID read first. SPI mode 0/3, max 12 MHz. INT to TCA9535 (configure push-pull).\n"
        "  LDO ramp is slower than 10 us, so the datasheet's 10 Ohm series supply resistor is not needed.\n"
        "- MS5607: PS = GND selects SPI; CSB pins 4 and 5 both wired to CS (both pads soldered). No interrupt pin.\n"
        "  100 nF directly at VDD (datasheet: 'must'). Keep SPI1 quiet during MS5607 conversions for best noise.\n"
        "- No copper, vias or traces under BMP581 (Bosch 8.2) and none between MS5607 pads (TE).",
        page_w=420, page_h=297)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((15, 10, 200, 90, 0, 12.7), (15, 90.1, 200, 175, 190.5, -60.96))
    s.box(15.24, 15.24, 200.66, 109.22, "Barometer BMP581 (SPI1, CS pin 20, INT via TCA9535 P10)")
    s.box(205.74, 15.24, 403.86, 109.22, "Barometer MS5607 (MS560702BA03-50, SPI1, CS pin 21)")
    s.notes_box(15.24, 114.3, 403.86, 152.4, "Design notes")
    return s
