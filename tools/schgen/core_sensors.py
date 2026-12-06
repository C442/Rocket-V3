"""Core board sensor sheets (imu, baro). SPI1 = SCK1 27 / MOSI1 26 / MISO1 39, every device its own CS."""
from sch import Sheet, Flow
import parts as P

BOARD = "RocketX Avionics – Core board, rev A, 2026-12-06"
SPI = {"sck": "^SPI1_SCK", "mosi": "^SPI1_MOSI", "miso": "^SPI1_MISO"}


def imu():
    s = Sheet("imu", "IMUs: ICM-45686 (primary), BMI088, ADXL375 high-g (DNP) on SPI1", page=4,
              comments=(BOARD, "Sheet 3/6: imu"))
    f = Flow(s, 20, 25, 400)
    f.heading("Primary IMU ICM-45686 (SPI1, CS pin 38, INT1 pin 33)")
    f.place("U301", P.ICM45686(), {"14": SPI["mosi"], "13": SPI["sck"], "12": "^ICM_CS", "1": SPI["miso"],
                                    "4": "^ICM_INT1", "9": "NC", "2": "NC", "3": "NC", "7": "NC", "10": "NC", "11": "NC",
                                    "8": "+3V3_SENS", "5": "+3V3_SENS", "6": "GND"})
    f.place("C301", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, value="100n VDD")
    f.place("C302", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, value="100n VDDIO")
    f.place("R301", P.R("10k"), {"1": "+3V3_SENS", "2": "^ICM_CS"})
    f.newline()
    f.heading("Secondary IMU BMI088 (SPI1, accel CS pin 34 / INT1 pin 16, gyro CS pin 35 / INT3 via TCA9535 P13)")
    f.place("U302", P.BMI088(), {"8": SPI["sck"], "9": SPI["mosi"], "15": SPI["miso"], "10": SPI["miso"],
                                  "14": "^BMI_ACC_CS", "5": "^BMI_GYR_CS", "7": "GND", "16": "^BMI_ACC_INT", "1": "NC",
                                  "12": "^BMI_GYR_INT", "13": "NC", "3": "+3V3_SENS", "11": "+3V3_SENS",
                                  "4": "GND", "6": "GND", "2": "GND"})
    f.place("C303", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, value="100n VDD")
    f.place("C304", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, value="100n VDDIO")
    f.place("R302", P.R("10k"), {"1": "+3V3_SENS", "2": "^BMI_ACC_CS"})
    f.place("R303", P.R("10k"), {"1": "+3V3_SENS", "2": "^BMI_GYR_CS"})
    f.newline()
    f.heading("High-g accelerometer ADXL375 - footprint only, DNP (SPI1, CS pin 40, INT1 via TCA9535 P11)")
    f.place("U303", P.ADXL375(), {"14": SPI["sck"], "13": SPI["mosi"], "12": SPI["miso"], "7": "^ADXL_CS",
                                   "8": "^ADXL_INT1", "9": "NC", "3": "NC", "11": "NC", "10": "NC",
                                   "6": "+3V3_SENS", "1": "+3V3_SENS", "2": "GND", "4": "GND", "5": "GND"}, dnp=True)
    f.place("C305", P.C("1u25"), {"1": "+3V3_SENS", "2": "GND"}, dnp=True, value="1u VS")
    f.place("C306", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, dnp=True, value="100n VDDIO")
    f.place("R304", P.R("10k"), {"1": "+3V3_SENS", "2": "^ADXL_CS"})
    f.place("R305", P.R("100k"), {"1": "^ADXL_INT1", "2": "GND"})
    f.newline()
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
    return s


def baro():
    s = Sheet("baro", "Barometers: BMP581 and MS5607 on SPI1", page=5, comments=(BOARD, "Sheet 4/6: baro"))
    f = Flow(s, 20, 25, 400)
    f.heading("BMP581 (SPI1, CS pin 20, INT via TCA9535 P10)")
    f.place("U401", P.BMP581(), {"2": SPI["sck"], "4": SPI["mosi"], "5": SPI["miso"], "6": "^BMP581_CS",
                                  "7": "^BMP581_INT", "10": "+3V3_SENS", "1": "+3V3_SENS", "3": "GND", "8": "GND", "9": "GND"})
    f.place("C401", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, value="100n VDD")
    f.place("C402", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"}, value="100n VDDIO")
    f.place("R401", P.R("10k"), {"1": "+3V3_SENS", "2": "^BMP581_CS"})
    f.newline()
    f.heading("MS5607 (MS560702BA03-50, SPI1, CS pin 21)")
    f.place("U402", P.MS5607(), {"1": "+3V3_SENS", "2": "GND", "3": "GND", "4": "^MS5607_CS", "5": "^MS5607_CS",
                                  "6": SPI["miso"], "7": SPI["mosi"], "8": SPI["sck"]})
    f.place("C403", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"})
    f.place("R402", P.R("10k"), {"1": "+3V3_SENS", "2": "^MS5607_CS"})
    f.newline()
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
    return s
