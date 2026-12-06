"""RocketX Avionics Core board, rev A - schematic generator.
Run: python core_build.py [sheet ...]   (no args = all sheets). Writes avionics/core/*.kicad_sch."""
import os
import sys
import sch
import symgen
import fpgen
from sch import Sheet, Flow
import parts as P
from libdefs import custom_symbols
from stack_pinout import J601, J602, RF_J603, RF_J604

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "core"))
PROJECT = "core"
sch.PROJECT = PROJECT
ROOT_UUID = str(sch.uid("root"))
sch.ROOT_UUID = ROOT_UUID
sch.POWER = {
    "GND": "power:GND",
    "+5V_LOGIC": "RocketX:+5V_LOGIC",
    "TEENSY_VIN": "RocketX:TEENSY_VIN",
    "VUSB": "RocketX:VUSB",
    "+3V3_MCU": "RocketX:+3V3_MCU",
    "+3V3_SENS": "RocketX:+3V3_SENS",
    "+3V3_RF": "RocketX:+3V3_RF",
}
DATE = "2026-12-06"
BOARD = "RocketX Avionics – Core board, rev A, 2026-12-06"

# ------------------------------------------------------------------ Teensy pin map (single source of truth)
# Teensy pin -> (net, function). Checked against PJRC Teensy 4.1 pinout card rev4 (card11a_rev4_web.pdf).
PINMAP = {
    0: ("GNSS_RX", "Serial1 RX1 <- GNSS TXD"),
    1: ("GNSS_TX", "Serial1 TX1 -> GNSS RXD"),
    2: ("PWM1", "servo CH1, FlexPWM4.2"),
    3: ("PWM2", "servo CH2, FlexPWM4.2"),
    4: ("PWM3", "servo CH3, FlexPWM2.0"),
    5: ("PWM4", "servo CH4, FlexPWM2.1"),
    6: ("PWM5", "servo CH5, FlexPWM2.2"),
    7: ("UART_RX", "Serial2 RX2, expansion / umbilical UART"),
    8: ("UART_TX", "Serial2 TX2, expansion / umbilical UART"),
    9: ("PWM6", "servo CH6, FlexPWM2.2"),
    10: ("RADIO_CS", "SPI0 CS radio"),
    11: ("SPI0_MOSI", "SPI0 MOSI (radio + expansion)"),
    12: ("SPI0_MISO", "SPI0 MISO (radio + expansion)"),
    13: ("SPI0_SCK", "SPI0 SCK (on-module LED blinks with SCK)"),
    14: ("DBG_TX", "Serial3 TX3, debug UART"),
    15: ("DBG_RX", "Serial3 RX3, debug UART"),
    16: ("BMI_ACC_INT", "BMI088 accel INT1 (data ready)"),
    17: ("RADIO_TXEN", "radio PA enable TX_EN; RX_EN = NOR(TXEN, RFOFF) on RF board"),
    18: ("I2C_SDA", "Wire SDA (INA228, IO expander, RF-board mag)"),
    19: ("I2C_SCL", "Wire SCL"),
    20: ("BMP581_CS", "SPI1 CS BMP581"),
    21: ("MS5607_CS", "SPI1 CS MS5607"),
    22: ("GNSS_PPS", "GNSS PPS, FreqMeasure capture pin (FlexPWM4.0)"),
    23: ("RADIO_IRQ", "radio IRQ (DIO1)"),
    24: ("RADIO_BUSY", "radio BUSY"),
    25: ("IOX_INT", "TCA9535 INT (open drain, active low)"),
    26: ("SPI1_MOSI", "SPI1 MOSI1 (sensors)"),
    27: ("SPI1_SCK", "SPI1 SCK1 (sensors)"),
    28: ("PWM7", "servo CH7, FlexPWM3.1"),
    29: ("PWM8", "servo CH8, FlexPWM3.1"),
    30: ("CAN_RX", "CAN3 CRX3"),
    31: ("CAN_TX", "CAN3 CTX3"),
    32: ("LOOP_TIME", "loop-time test output"),
    33: ("ICM_INT1", "ICM-45686 INT1 (data ready)"),
    34: ("BMI_ACC_CS", "SPI1 CS BMI088 accel"),
    35: ("BMI_GYR_CS", "SPI1 CS BMI088 gyro"),
    36: ("EXP_SPI_CS", "SPI0 CS expansion port"),
    37: ("BUZZER_PWM", "buzzer 2.7 kHz, FlexPWM2.3"),
    38: ("ICM_CS", "SPI1 CS ICM-45686"),
    39: ("SPI1_MISO", "SPI1 MISO1 (alt pin 39)"),
    40: ("ADXL_CS", "SPI1 CS ADXL375 (DNP)"),
    41: ("VBAT_SENSE", "A17 ADC, VBAT/5.52 from power board"),
}
# TCA9535 port -> (net, direction, note)
IOX = {
    "P00": ("SERVO_EN_A", "out", "servo rail A enable (power board 100k pull-down)"),
    "P01": ("SERVO_EN_B", "out", "servo rail B enable (power board 100k pull-down)"),
    "P02": ("RADIO_RST", "out", "radio NRESET (10k pull-up)"),
    "P03": ("LED_LOG_N", "out", "logging LED, active low"),
    "P04": ("PG_SERVO", "in", "servo rails power good"),
    "P05": ("ARM_STATUS", "in", "hardware arming loop state"),
    "P06": ("INA_ALERT", "in", "INA228 alert"),
    "P07": ("EXP_INT", "in", "expansion port interrupt"),
    "P10": ("BMP581_INT", "in", "BMP581 interrupt"),
    "P11": ("ADXL_INT1", "in", "ADXL375 INT1 (DNP)"),
    "P12": ("PWR_SRC_ST", "in", "TPS2116 ST: low = running from VUSB"),
    "P13": ("BMI_GYR_INT", "in", "BMI088 gyro INT3 (data ready)"),
    "P14": ("RADIO_RFOFF", "out", "radio PA+LNA off (RF-board pull-up: off at boot)"),
}


# ------------------------------------------------------------------ sheet 1
def teensy_mcu():
    s = Sheet("teensy_mcu", "MCU: Teensy 4.1 in sockets, QSPI NAND, I2C GPIO expander, pin map", page=2,
              comments=(BOARD, "Sheet 1/6: teensy_mcu"))
    f = Flow(s, 20, 25, 400)
    f.heading("Teensy 4.1 (SparkFun DEV-16771) on 2x Mill-Max 315-43-124-41-001000 low-profile socket strips")
    pads = __import__("libdefs").teensy_pads()
    conns = {}
    for n, (net, _) in PINMAP.items():
        conns[pads[str(n)][0]] = "^" + net
    conns.update({pads["VIN"][0]: "TEENSY_VIN"})
    for p in pads["3.3V"]:
        conns[p] = "+3V3_MCU"
    for p in pads["GND"]:
        conns[p] = "GND"
    f.place("U101", P.TEENSY41(), conns)
    f.newline()
    f.heading("BOM-only items (no footprint of their own) and clamp-strap holes")
    f.place("J101", P.MM_SOCKET(), {})
    f.place("J102", P.MM_SOCKET(), {})
    f.place("J103", P.MM_HEADER(), {})
    f.place("J104", P.MM_HEADER(), {})
    f.place("U102", P.W25N02(), {})
    f.place("H101", P.STRAP_HOLE(), {})
    f.place("H102", P.STRAP_HOLE(), {})
    f.newline()
    f.heading("I2C GPIO expander (TCA9535, address 0x20) and I2C pull-ups")
    io = {"1": "^IOX_INT", "2": "GND", "3": "GND", "21": "GND", "12": "GND", "24": "+3V3_MCU",
          "22": "^I2C_SCL", "23": "^I2C_SDA"}
    pinno = {"P%d%d" % (a, b): str((4 + b) if a == 0 else (13 + b)) for a in (0, 1) for b in range(8)}
    for port, num in pinno.items():
        io[num] = ("^" + IOX[port][0]) if port in IOX else "NC"
    f.place("U103", P.TCA9535(), io)
    f.place("C101", P.C("100n"), {"1": "+3V3_MCU", "2": "GND"})
    f.place("R101", P.R("10k"), {"1": "+3V3_MCU", "2": "^IOX_INT"})
    f.place("R102", P.R("4.7k"), {"1": "+3V3_MCU", "2": "^I2C_SDA"})
    f.place("R103", P.R("4.7k"), {"1": "+3V3_MCU", "2": "^I2C_SCL"})
    f.newline()
    rows = ["TEENSY 4.1 PIN MAP (pin: net - function)"]
    for n in range(42):
        net, fn = PINMAP[n]
        rows.append("%2d: %-12s %s" % (n, net, fn))
    rows += ["VIN: TEENSY_VIN (TPS2116 output)   3.3V: +3V3_MCU (Teensy LDO, 250 mA max)",
             "Not used: SD card pins 42-47, QSPI pads 48-54 (W25N02KV NAND on the large pads), USB host header"]
    f.text("\n".join(rows[:23]), width=82)
    f.text("\n".join(rows[23:]), width=82)
    iox = ["TCA9535 PORT MAP (0x20, all pins inputs after power-up)"]
    for port in sorted(pinno):
        net = IOX.get(port, ("spare", "", "unused -> configure as output low"))
        iox.append("%s: %-11s %-3s %s" % (port, net[0], net[1], net[2]))
    f.text("\n".join(iox), width=75)
    f.newline()
    f.notes(
        "DESIGN NOTES\n"
        "- Teensy 4.1 pins are 3.3 V only (not 5 V tolerant). All 42 edge pins are used; slow signals moved to the TCA9535.\n"
        "- Socket: Mill-Max 315-43-124-41-001000 (low profile, accepts 0.38-0.64 mm ROUND leads). Standard 0.64 mm square\n"
        "  Teensy headers do not fit: solder 2x Mill-Max 350-10-124-00-006000 round-pin headers (0.46 mm pin) to the Teensy.\n"
        "- VUSB/VIN: cut the trace between the two pads on the Teensy bottom ('Cut to separate VIN from VUSB') and wire the\n"
        "  Teensy bottom VUSB pad to PAD201 (core_power). VIN is then fed only by the TPS2116 mux.\n"
        "- W25N02KVZEIR (2 Gbit NAND, WSON-8 8x6; replaces EOL W25N01GVZEIG, LittleFS ID EF AA 22) is soldered to the Teensy's large bottom QSPI pads (LittleFS_QPINAND).\n"
        "  It is BOM-only here (on_board = no). Leave the carrier area under the Teensy free of tall parts.\n"
        "- Clamp strap holes H101/H102 (3.2 mm) either side of the Teensy for a strap or cable tie across the module.\n"
        "- SPI1 MISO uses alternate pin 39 (default MISO1 = pin 1 is Serial1 TX). All chip selects are plain GPIOs.\n"
        "- Pin 17 = RADIO_TXEN (E28 PA enable). BMI088 gyro INT3 moved to TCA9535 P13 to free it; the BMI088 is the\n"
        "  secondary IMU and its gyro can be read on the accel data-ready (pin 16). ICM-45686 keeps its own direct INT1.\n"
        "- Pin 13 (SPI0 SCK) drives the on-module LED through a buffer; the LED flickers with SPI0 traffic.\n"
        "- GNSS PPS on pin 22 = PJRC FreqMeasure input for Teensy 4.x (pin 23 then has no analogWrite; it is a GPIO here).\n"
        "- Servo PWM pins: 2,3 (FlexPWM4.2), 4 (2.0), 5 (2.1), 6,9 (2.2), 28,29 (3.1); buzzer on 37 (FlexPWM2.3, own submodule).\n"
        "- TCA9535: SERVO_EN_A/B stay low (power-board pull-downs) until firmware sets the ports as outputs;\n"
        "  the hardware ARM loop still gates both rails. I2C pull-ups 4.7k here (power board pull-ups DNP).",
        page_w=594, page_h=420)
    return s


# ------------------------------------------------------------------ sheet 2
def core_power():
    s = Sheet("core_power", "Core power: VUSB / +5V_LOGIC mux (TPS2116), +3V3_SENS, +3V3_RF", page=3,
              comments=(BOARD, "Sheet 2/6: core_power"))
    f = Flow(s, 20, 25, 400)
    f.heading("Teensy VIN power mux: +5V_LOGIC (priority, VIN1) / VUSB (VIN2) -> TEENSY_VIN")
    f.place("PAD201", P.SOLDER_PAD(), {"1": "VUSB"}, value="VUSB wire")
    f.place("C201", P.C("1u25"), {"1": "VUSB", "2": "GND"})
    f.place("C202", P.C("1u25"), {"1": "+5V_LOGIC", "2": "GND"})
    f.place("U201", P.TPS2116(), {"3": "+5V_LOGIC", "6": "VUSB", "2": "TEENSY_VIN", "7": "TEENSY_VIN",
                                   "4": "MUX_PR1", "5": "+5V_LOGIC", "8": "^PWR_SRC_ST", "1": "GND"})
    f.place("R201", P.R("30k"), {"1": "+5V_LOGIC", "2": "MUX_PR1"})
    f.place("R202", P.R("10k"), {"1": "MUX_PR1", "2": "GND"})
    f.place("R203", P.R("10k"), {"1": "+3V3_MCU", "2": "^PWR_SRC_ST"})
    f.place("C203", P.C("10u25"), {"1": "TEENSY_VIN", "2": "GND"})
    f.place("C204", P.C("100n"), {"1": "TEENSY_VIN", "2": "GND"})
    f.newline()
    f.heading("+3V3_SENS 300 mA low-noise LDO (TPS7A2033) - sensors and GNSS")
    f.place("C205", P.C("1u25"), {"1": "TEENSY_VIN", "2": "GND"})
    f.place("U202", P.TPS7A2033(), {"1": "TEENSY_VIN", "3": "TEENSY_VIN", "5": "+3V3_SENS", "4": "NC", "2": "GND"})
    f.place("C206", P.C("1u25"), {"1": "+3V3_SENS", "2": "GND"})
    f.place("C207", P.C("100n"), {"1": "+3V3_SENS", "2": "GND"})
    f.newline()
    f.heading("+3V3_RF 500 mA LDO (TLV75533) - radio (~140 mA TX peaks)")
    f.place("C208", P.C("1u25"), {"1": "TEENSY_VIN", "2": "GND"})
    f.place("U203", P.TLV75533(), {"1": "TEENSY_VIN", "3": "TEENSY_VIN", "2": "GND", "4": "NC", "5": "+3V3_RF"})
    f.place("C209", P.C("1u25"), {"1": "+3V3_RF", "2": "GND"})
    f.place("C210", P.C("10u25"), {"1": "+3V3_RF", "2": "GND"})
    f.newline()
    s.pwr_flag("+5V_LOGIC", 30, f.y + 5, gap=12.7)
    s.pwr_flag("VUSB", 75, f.y + 5, gap=12.7)
    s.pwr_flag("GND", 120, f.y + 5, gap=12.7)
    f.rows.append((f.y, f.y + 12, 140))
    f.y += 15
    f.notes(
        "DESIGN NOTES\n"
        "- TPS2116 priority mode: MODE tied to VIN1. PR1 = VIN1 x 10k / 40k; VIN1 (+5V_LOGIC) is selected while\n"
        "  PR1 > V_REF 1.0 V, i.e. +5V_LOGIC > 4.0 V. Below that the output switches to VIN2 (VUSB).\n"
        "  Bench: USB alone powers the core (Teensy, sensors, radio) - the power board is not back-fed.\n"
        "- ST (open drain) high = VIN1 in use, low = VIN2 (VUSB); read through TCA9535 P12.\n"
        "- PJRC: VIN and VUSB are joined on the Teensy by a pad pair on the bottom labelled 'Cut to separate VIN from VUSB'.\n"
        "  This trace MUST be cut, otherwise +5V_LOGIC back-feeds the USB host and the mux is bypassed.\n"
        "  VUSB is then only reachable at the Teensy bottom VUSB pad (micro-USB end): wire it to PAD201.\n"
        "- Teensy VIN range 3.6-5.5 V; TPS2116 R_on ~ 40 mOhm. Teensy 3.3 V output (+3V3_MCU) max 250 mA: only\n"
        "  the IO expander, pull-ups, debug port and LOG LED use it.\n"
        "- TPS7A2033: CIN/COUT 1 uF (datasheet minimum 1 uF / 0.47 uF effective), EN tied to IN (EN has internal pull-down).\n"
        "- TLV75533: CIN 1 uF, COUT 1 uF + 10 uF for the radio TX current steps (stable 0.47-200 uF).\n"
        "- Both LDOs run from TEENSY_VIN (5 V): worst-case dissipation TLV75533 1.7 V x 0.14 A = 0.24 W (SOT-23-5 ok).",
        page_w=420, page_h=297)
    return s


# ------------------------------------------------------------------ sheet 3, 4: sensors (filled by sensors.py)
from core_sensors import imu, baro  # noqa: E402


# ------------------------------------------------------------------ sheet 5
def ui_debug():
    s = Sheet("ui_debug", "UI and debug: status LEDs, buzzer, debug UART, test points", page=6,
              comments=(BOARD, "Sheet 5/6: ui_debug"))
    f = Flow(s, 20, 25, 400)
    f.heading("Status LEDs: POWER (green), ARMED (red), GNSS FIX / PPS (blue), LOGGING (yellow)")
    f.place("R501", P.R("2.7k"), {"1": "TEENSY_VIN", "2": "LED_PWR_A"})
    f.place("D501", P.LED("green"), {"2": "LED_PWR_A", "1": "GND"}, value="PWR green")
    f.skip(6)
    f.place("R502", P.R("1k"), {"1": "TEENSY_VIN", "2": "LED_ARM_A"})
    f.place("D502", P.LED("red"), {"2": "LED_ARM_A", "1": "LED_ARM_K"}, value="ARMED red")
    f.place("Q501", P.AO3400A(), {"3": "LED_ARM_K", "2": "GND", "1": "ARM_G"})
    f.place("R503", P.R("100"), {"1": "^ARM_STATUS", "2": "ARM_G"})
    f.place("R504", P.R("100k"), {"1": "ARM_G", "2": "GND"})
    f.newline()
    f.place("R505", P.R("1k"), {"1": "TEENSY_VIN", "2": "LED_GNSS_A"})
    f.place("D503", P.LED("blue"), {"2": "LED_GNSS_A", "1": "LED_GNSS_K"}, value="GNSS blue")
    f.place("Q502", P.AO3400A(), {"3": "LED_GNSS_K", "2": "GND", "1": "PPS_G"})
    f.place("R506", P.R("1k"), {"1": "^GNSS_PPS", "2": "PPS_G"})
    f.place("R507", P.R("100k"), {"1": "PPS_G", "2": "GND"})
    f.skip(6)
    f.place("R508", P.R("1k"), {"1": "+3V3_MCU", "2": "LED_LOG_A"})
    f.place("D504", P.LED("yellow"), {"2": "LED_LOG_A", "1": "^LED_LOG_N"}, value="LOG yellow")
    f.newline()
    f.heading("Buzzer: MLT-8530 magnetic transducer, 2.7 kHz PWM, low-side N-MOSFET + flyback diode")
    f.place("R509", P.R("10", "1206"), {"1": "TEENSY_VIN", "2": "BZ_P"})
    f.place("BZ501", P.BUZZER(), {"1": "BZ_P", "2": "BZ_N"})
    f.place("D505", P.D1N4148W(), {"1": "BZ_P", "2": "BZ_N"})
    f.place("Q503", P.AO3400A(), {"3": "BZ_N", "2": "GND", "1": "BZ_G"})
    f.place("R510", P.R("100"), {"1": "^BUZZER_PWM", "2": "BZ_G"})
    f.place("R511", P.R("100k"), {"1": "BZ_G", "2": "GND"})
    f.newline()
    f.heading("Debug UART (JST GH 4p side-entry: 3V3, TX, RX, GND) - Serial3")
    f.place("J501", P.CONN("SM04B-GHS-TB", 4), {"1": "DBG_3V3_F", "2": "DBG_TX_C", "3": "DBG_RX_C", "4": "GND"})
    f.place("F501", P.PTC0805(), {"1": "+3V3_MCU", "2": "DBG_3V3_F"})
    f.place("R512", P.R("100"), {"1": "^DBG_TX", "2": "DBG_TX_C"})
    f.place("R513", P.R("100"), {"1": "DBG_RX_C", "2": "^DBG_RX"})
    f.place("U501", P.TPD4E05U06(), {"1": "DBG_TX_C", "2": "DBG_RX_C", "4": "DBG_3V3_F", "5": "NC", "3": "GND", "8": "GND",
                                      "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
    f.newline()
    f.heading("Test points: rails + loop time (Keystone 5019), buses (1 mm copper pads)")
    n = 501
    for net in ("TEENSY_VIN", "+5V_LOGIC", "+3V3_MCU", "+3V3_SENS", "+3V3_RF", "GND", "GND", "^LOOP_TIME"):
        f.place("TP%d" % n, P.TP(), {"1": net}, value=net.lstrip("^"))
        n += 1
    f.newline()
    for net in ("I2C_SDA", "I2C_SCL", "SPI1_SCK", "SPI1_MOSI", "SPI1_MISO", "SPI0_SCK", "SPI0_MOSI", "SPI0_MISO",
                "CAN_TX", "CAN_RX", "UART_TX", "UART_RX", "GNSS_TX", "GNSS_RX", "GNSS_PPS", "DBG_TX", "DBG_RX"):
        f.place("TP%d" % n, P.TP_PAD(), {"1": "^" + net}, value=net)
        n += 1
    f.newline()
    f.notes(
        "DESIGN NOTES\n"
        "- LED currents: PWR (Vf 3.2 V) (5-3.2)/2.7k = 0.7 mA; ARMED red (5-2.0)/1k = 3 mA;\n"
        "  GNSS blue (5-3.2)/1k = 1.8 mA; LOG yellow (3.3-2.0)/1k = 1.3 mA (TCA9535 sinks, active low).\n"
        "- ARMED LED follows the hardware ARM_STATUS line (no MCU pin); GNSS LED flashes with the GNSS PPS pulse\n"
        "  (PPS is only output with a valid fix on typical GNSS modules -> 'GNSS fix' indication without an MCU pin).\n"
        "  1k gate resistor keeps the MOSFET gate charge off the PPS edge seen by the Teensy.\n"
        "- Buzzer MLT-8530: 16 Ohm coil, rated 3.6 V0-p (2.5-4.5 V). From 5 V through 10 Ohm: 3.1 V across the coil.\n"
        "  R509 1206 (0.25 W): worst case 50 % duty DC 0.19 A -> 0.18 W. Drive 2.7 kHz 50 % square wave (FlexPWM pin 37).\n"
        "- Debug: 100R series, TPD4E05U06 on TX/RX/3V3, 3V3 out through 0.2 A PTC from the Teensy 3.3 V.\n"
        "- Copper test pads (TP5xx with 'N/A' MPN) are PCB features only and excluded from the BOM.",
        page_w=420, page_h=297)
    return s


# ------------------------------------------------------------------ sheet 6
RF_RADIO = RF_J603
RF_GNSS = RF_J604


def stack_interface():
    s = Sheet("stack_interface", "Stack interface to Power/IO board, harness to RF board", page=7,
              comments=(BOARD, "Sheet 6/6: stack_interface"))
    f = Flow(s, 20, 25, 400)
    f.heading("Stack connectors to Power/IO board (2x JST GH 15p top-entry, pin-for-pin with power_io J601/J602)")

    def net(n):
        return n if n in sch.POWER else "^" + n
    f.place("J601", P.CONN("BM15B-GHS-TBT", 15), {str(i + 1): net(n) for i, n in enumerate(J601)})
    f.place("J602", P.CONN("BM15B-GHS-TBT", 15), {str(i + 1): net(n) for i, n in enumerate(J602)})
    tbl = "STACK PINOUT (pin: J601 | J602)\n" + "\n".join("%2d: %-12s | %s" % (i + 1, a, b) for i, (a, b) in enumerate(zip(J601, J602)))
    f.text(tbl, width=62)
    f.newline()
    f.heading("SPI0 branch series resistors (radio harness / expansion via stack)")
    f.place("R601", P.R("22"), {"1": "^SPI0_SCK", "2": "RADIO_SCK"})
    f.place("R602", P.R("22"), {"1": "^SPI0_MOSI", "2": "RADIO_MOSI"})
    f.place("R603", P.R("22"), {"1": "RADIO_MISO", "2": "^SPI0_MISO"})
    f.place("R604", P.R("22"), {"1": "^RADIO_CS", "2": "RADIO_NSS"})
    f.place("R605", P.R("22"), {"1": "^SPI0_SCK", "2": "^EXP_SPI_SCK"})
    f.place("R606", P.R("22"), {"1": "^SPI0_MOSI", "2": "^EXP_SPI_MOSI"})
    f.place("R607", P.R("22"), {"1": "^EXP_SPI_MISO", "2": "^SPI0_MISO"})
    f.place("R608", P.R("10k"), {"1": "+3V3_RF", "2": "^RADIO_RST"})
    f.newline()
    f.heading("RF board harness: J603 radio (JST GH 15p), J604 GNSS + magnetometer I2C (JST GH 8p)")
    rn = {"RADIO_SCK", "RADIO_MOSI", "RADIO_MISO", "RADIO_NSS"}
    f.place("J603", P.CONN("BM15B-GHS-TBT", 15),
            {str(i + 1): (n if n in sch.POWER or n in rn else "^" + n) for i, n in enumerate(RF_RADIO)})
    f.place("J604", P.CONN("BM08B-GHS-TBT", 8), {str(i + 1): net(n) for i, n in enumerate(RF_GNSS)})
    desc = {"RADIO_NSS": "RADIO_NSS (22R)", "RADIO_TXEN": "RADIO_TXEN (pin 17)", "RADIO_RFOFF": "RADIO_RFOFF (TCA9535 P14)", "RADIO_SCK": "RADIO_SCK (22R)", "RADIO_MOSI": "RADIO_MOSI (22R)",
            "RADIO_MISO": "RADIO_MISO (22R)", "GNSS_TX": "GNSS_TX (MCU TX1 -> GNSS RXD)",
            "GNSS_RX": "GNSS_RX (MCU RX1 <- GNSS TXD)", "GNSS_PPS": "GNSS_PPS (GNSS -> MCU pin 22)",
            "RADIO_RST": "RADIO_RST (10k pull-up)", "I2C_SDA": "I2C_SDA (mag)", "I2C_SCL": "I2C_SCL (mag)"}
    tbl = "RF HARNESS PINOUT\nJ603 radio (BM15B-GHS-TBT)\n" + "\n".join("%2d: %s" % (i + 1, desc.get(n, n)) for i, n in enumerate(RF_RADIO))
    tbl += "\nJ604 GNSS / mag (BM08B-GHS-TBT)\n" + "\n".join("%2d: %s" % (i + 1, desc.get(n, n)) for i, n in enumerate(RF_GNSS))
    f.text(tbl, width=48)
    f.newline()
    f.notes(
        "DESIGN NOTES\n"
        "- J601/J602 nets come from the same source list as power_io (tools/schgen/stack_pinout.py): pin n = pin n.\n"
        "- RF harness split into two connectors: one GH-15 cannot carry 15 signals/rails plus enough GND returns.\n"
        "  J603 radio: 2x +3V3_RF (~140 mA TX), 4x GND, SPI with GND around SCK, TXEN + RFOFF for the PA/LNA switch.\n"
        "  J604: GNSS UART + PPS, magnetometer I2C (Wire, shared with INA228 / TCA9535), +3V3_SENS.\n"
        "- SPI0 is shared by the radio (CS pin 10) and the expansion port (CS pin 36); 22R series resistors split the\n"
        "  branches so each cable stub is source-terminated. Expansion lines have a further 100R on the power board.\n"
        "- RADIO_RST driven by TCA9535 P02, 10k pull-up to +3V3_RF keeps the radio out of reset while the port is input.\n"
        "- All harness signals are 3.3 V logic. GNSS and magnetometer are powered from +3V3_SENS, radio from +3V3_RF.",
        page_w=420, page_h=297)
    return s


SHEETS = [teensy_mcu, core_power, imu, baro, ui_debug, stack_interface]


# ------------------------------------------------------------------ root
def root(children):
    r = Sheet("core", BOARD.replace(", 2026-12-06", ""), paper="A3", page=1,
              comments=("Root sheet", "3-board stack (RF / Core / Power-IO), Ø70 mm, 3-inch airframe"))
    r.uuid = sch.Q(ROOT_UUID)
    r.inst_path = "/" + ROOT_UUID
    pos = {"teensy_mcu": (45, 30), "core_power": (165, 30), "imu": (165, 52), "baro": (165, 105),
           "ui_debug": (165, 140), "stack_interface": (290, 30)}
    for c in children:
        x, y = pos[c.name]
        r.sheet_block(c, x, y, 50, [(p, "passive") for p in sorted(c.hlabels)], [], c.page)
    for i in range(4):
        r.place("H%d" % (i + 1), P.HOLE(), 250 + 15 * i, 232, {})
    r.textbox(
        "BOARD NOTES - " + BOARD + "\n"
        "- Outline: round, Ø70 mm, 1.6 mm thick, 4 layers (GND plane on L2)\n"
        "- Mounting: 4x M2.5 holes (H1-H4, NPTH 2.7 mm) on Ø60 mm bolt circle, 90° spacing (same as Power/IO)\n"
        "- MCU: PJRC Teensy 4.1 socketed (2x Mill-Max 315 low profile), clamp strap, W25N02KV NAND on Teensy bottom\n"
        "- Sensors: ICM-45686 + BMI088 IMUs, ADXL375 (DNP), BMP581 + MS5607 baros on SPI1\n"
        "- Links: 2x GH-15 stack to Power/IO, GH-15 + GH-8 harness to RF board\n"
        "\n"
        "RAILS\n"
        "  +5V_LOGIC   5.0 V from Power/IO stack (2 pins per connector)\n"
        "  VUSB        Teensy USB 5 V (bottom pad, wired) - VIN/VUSB trace on the Teensy is cut\n"
        "  TEENSY_VIN  TPS2116 mux output (+5V_LOGIC priority, VUSB fallback) -> Teensy VIN, LDOs, LEDs, buzzer\n"
        "  +3V3_MCU    Teensy on-module 3.3 V (250 mA max) -> IO expander, pull-ups, debug port\n"
        "  +3V3_SENS   TPS7A2033 300 mA low noise -> IMUs, baros, GNSS + magnetometer (RF board)\n"
        "  +3V3_RF     TLV75533 500 mA -> radio (RF board)\n"
        "\n"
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
    children = []
    for fn in SHEETS:
        if only and fn.__name__ not in only:
            continue
        children.append(fn())
    for c in children:
        write(c)
    r = root(children)
    write(r, is_root=True)
    return children, r


if __name__ == "__main__":
    main(sys.argv[1:] or None)
