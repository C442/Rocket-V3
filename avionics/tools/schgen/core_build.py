"""RocketX Avionics Core board, rev B - schematic generator.
Run: python core_build.py [sheet ...]   (no args = all sheets). Writes avionics/core/*.kicad_sch."""
import os
import sys
import sch
import symgen
import fpgen
from sch import Sheet, Flow, snap
from wired import W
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
BOARD = "RocketX Avionics – Core board, rev B, 2026-12-11"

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
    18: ("I2C_SDA", "Wire SDA (INA237, IO expander, RF-board mag)"),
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
    32: ("SERVO_HB", "servo watchdog heartbeat: toggle once per main loop (U104); loop-time TP"),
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
    "P00": ("SERVO_REQ_A", "out", "servo rail A request (AND watchdog -> SERVO_EN_A), 100k pull-down"),
    "P01": ("SERVO_REQ_B", "out", "servo rail B request (AND watchdog -> SERVO_EN_B), 100k pull-down"),
    "P02": ("RADIO_RST", "out", "radio NRESET (10k pull-up)"),
    "P03": ("LED_LOG_N", "out", "logging LED, active low"),
    "P04": ("PG_SERVO", "in", "servo rails power good"),
    "P05": ("ARM_STATUS", "in", "hardware arming loop state"),
    "P06": ("INA_ALERT", "in", "INA237 alert"),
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
    conns.update({pads["VIN"][0]: "~TEENSY_VIN"})
    for p in pads["3.3V"]:
        conns[p] = "~+3V3_MCU"
    for p in pads["GND"]:
        conns[p] = "GND"
    f.place("U101", P.TEENSY41(), conns)
    e = dict(s.ends)
    w0 = W(s)
    for pin, net, d in ((pads["VIN"][0], "TEENSY_VIN", -10.16), (pads["3.3V"][0], "+3V3_MCU", 10.16)):
        x, y = e[pin]
        w0.path((x, y), (x, y - 5.08), (x + d, y - 5.08))
        w0.pwr(net, x + d, y - 5.08)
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
    w = W(s)
    XU, YU = 137.16, snap(f.y + 45.72)
    io = {"1": "~^IOX_INT", "2": "~GND", "3": "~GND", "21": "~GND", "12": "GND", "24": "~+3V3_MCU",
          "22": "~^I2C_SCL", "23": "~^I2C_SDA"}
    pinno = {"P%d%d" % (a, b): str((4 + b) if a == 0 else (13 + b)) for a in (0, 1) for b in range(8)}
    for port, num in pinno.items():
        io[num] = ("^" + IOX[port][0]) if port in IOX else "NC"
    io["4"], io["5"] = "~SERVO_REQ_A", "~SERVO_REQ_B"           # P00/P01 -> watchdog AND (drawn after the move)
    u = w.part("U103", P.TCA9535(), XU, YU, io)
    req_ends = (u["4"], u["5"])
    # VCC up to the rail, 100n right at the pin
    w.rail_cap("C101", P.C("100n"), u["24"], "+3V3_MCU", up=20.32)
    # address pins A2..A0 to GND (0x20)
    xa = u["3"][0] - 5.08
    for p in ("3", "2", "21"):
        w.path(u[p], (xa, u[p][1]))
    w.path((xa, u["3"][1]), (xa, u["21"][1] + 2.54))
    w.gnd(xa, u["21"][1] + 2.54)
    # SDA / SCL / INT pull-ups, staggered so no pull-up crosses another line
    xn = u["23"][0] - 10.16
    for p, name, ref, rv in (("23", "I2C_SDA", "R102", "4.7k"), ("22", "I2C_SCL", "R103", "4.7k"),
                             ("1", "IOX_INT", "R101", "10k")):
        x, y = u[p]
        w.path((x, y), (xn, y), (xn - 5.08, y))
        w.pullup(ref, P.R(rv), xn, y, "+3V3_MCU", "~^" + name)
        w.hlabel(name, xn - 5.08, y, "bidirectional", right=False)
        xn -= 27.94
    f.rows.append((f.y, YU + 40.64, XU + 60))
    f.y = YU + 40.64
    f.x = f.x0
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
        "- TCA9535 P00/P01 = SERVO_REQ_A/B (100k pull-downs R105/R106: low until firmware sets the ports as outputs).\n"
        "  The servo rails need SERVO_REQ_x AND the watchdog one-shot U104 AND the hardware ARM loop (power board).\n"
        "- Servo watchdog (U104 SN74LVC1G123 + U105 74LVC2G08): every rising edge on SERVO_HB (pin 32) retriggers the one-shot;\n"
        "  Q stays high for t_w = R104 x C102 = 255k x 1 uF ~ 255 ms (TI: t_w ~ K x Rext x Cext, K ~ 1; X5R bias -> ~230 ms),\n"
        "  long enough for SD-card write stalls; still tick SERVO_HB inside any wait loop longer than ~150 ms.\n"
        "  Firmware toggles SERVO_HB once per main-loop pass (never from a timer ISR or a PWM peripheral, which keep running\n"
        "  when the main loop hangs). Hang, reset, brown-out or a stuck I2C bus (firmware stops toggling) -> Q low within\n"
        "  ~250 ms -> SERVO_EN_A/B low -> both servo rails off and they STAY off (no pulsing) until the heartbeat restarts.\n"
        "  Deliberate fast kill: stop toggling. U104 has a glitch-free power-up reset (Q low at boot); A tied low, B =\n"
        "  rising-edge trigger (Schmitt input), CLR tied high. SERVO_HB 100k pull-down R107: Teensy pin Hi-Z = no edges.\n"
        "  The loop-time scope point (TP508) stays on SERVO_HB: its period = 2 x loop time.\n"
        "- I2C pull-ups 4.7k here (power board pull-ups DNP).",
        page_w=594, page_h=420)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES", "TEENSY 4.1 PIN MAP", "22: ", "TCA9535 PORT MAP"))
    s.move((20, 158, 200, 250, 167.64, -129.54), (10, 140, 220, 157, 5.08, 5.08), (15, 250, 330, 330, 0, -71.12))
    s.box(15.24, 15.24, 180.34, 134.62, "Teensy 4.1 (SparkFun DEV-16771) on 2x Mill-Max low-profile socket strips")
    s.box(185.42, 15.24, 365.76, 134.62, "I2C GPIO expander TCA9535 (0x20) + I2C pull-ups")
    s.box(15.24, 139.7, 365.76, 170.18, "BOM-only items (no footprint of their own) + clamp-strap holes")
    s.box(15.24, 175.26, 365.76, 246.38, "Pin maps: Teensy 4.1 and TCA9535")
    s.notes_box(370.84, 15.24, 576.58, 134.62, "Design notes")
    # ---------------- TCA9535 P00/P01: 100k pull-downs + labels into the watchdog AND (drawn in final coordinates)
    dx, dy = 167.64, -129.54                         # the TCA block moved with the region above
    (xa, ya), (xb, yb) = [(x + dx, y + dy) for x, y in req_ends]
    xpb, xpa = xa + 22.86, xa + 33.02                # pull-downs right of the hlabel column, P01 first (no crossings)
    w.path((xb, yb), (xpb, yb))
    w.v("R106", P.RB("100k"), xpb, yb, "~SERVO_REQ_B", "GND")
    w.label("SERVO_REQ_B", xb + 1.27, yb)
    w.path((xa, ya), (xpa, ya))
    w.v("R105", P.RB("100k"), xpa, ya, "~SERVO_REQ_A", "GND")
    w.label("SERVO_REQ_A", xa + 1.27, ya)
    # ---------------- servo watchdog: SERVO_HB -> retriggerable one-shot U104 -> AND with SERVO_REQ_x (U105)
    XW, YW = 431.8, 195.58
    e = w.part("U104", P.LVC1G123(), XW, YW, {"7": "~WDOG_RC", "6": "~WDOG_C", "1": "~GND", "2": "~SERVO_HB",
                                               "3": "~+3V3_MCU", "5": "~WDOG_OK"})
    x0 = e["7"][0]
    y7, y6 = e["7"][1], e["6"][1]
    yn = y6 - 15.24
    w.path(e["7"], (x0 - 2.54, y7), (x0 - 2.54, yn))                       # Rext/Cext node up to R104
    w.pullup("R104", P.R("255k"), x0 - 2.54, yn, "+3V3_MCU", "~WDOG_RC")
    w.v("C102", P.C("1u25b"), x0 - 7.62, yn, "~WDOG_RC", "~WDOG_C", label_side="left")
    w.path((x0 - 7.62, yn), (x0 - 2.54, yn))
    w.path(e["6"], (x0 - 7.62, y6))
    a = e["1"]                                                               # A (active-low trigger) tied low
    w.path(a, (x0 - 10.16, a[1]), (x0 - 10.16, a[1] + 5.08))
    w.gnd(x0 - 10.16, a[1] + 5.08, text=False)
    b = e["2"]                                                               # B = SERVO_HB, rising edge
    yh = b[1] + 10.16
    w.path(b, (x0 - 2.54, b[1]), (x0 - 2.54, yh), (x0 - 25.4, yh))
    w.v("R107", P.RB("100k"), x0 - 17.78, yh, "~SERVO_HB", "GND")
    w.hlabel("SERVO_HB", x0 - 25.4, yh, "input", right=False)
    c = e["3"]                                                               # CLR tied high
    w.path(c, (c[0] + 10.16, c[1]))
    w.pwr("+3V3_MCU", c[0] + 10.16, c[1])
    q = e["5"]
    xq = q[0] + 5.08
    XG = 495.3
    for k, (X, pr, pq, po, yy) in enumerate((("A", "1", "2", "7", YW - 5.08), ("B", "5", "6", "3", YW + 15.24))):
        g = w.part("U105", P.LVC2G08(), XG, yy, {pr: "=SERVO_REQ_" + X, pq: "~WDOG_OK", po: "^SERVO_EN_%s:out" % X},
                   unit=k + 1)
        w.path((xq, g[pq][1]), g[pq])
        if k == 0:
            w.path(q, (xq, q[1]), (xq, g[pq][1]))
        else:
            w.path((xq, ylast), (xq, g[pq][1]))
        ylast = g[pq][1]
        s.move_field("U105", "Reference", XG - 5.08, yy - 7.62, "left", unit=k + 1)
        s.move_field("U105", "Value", XG - 5.08, yy + 8.89, "left", unit=k + 1, hide=(k == 0))
    for ref, part, unit, xx, yy, vcc, cref in (("U105", P.LVC2G08(), 3, 520.7, 167.64, "8", "C104"),
                                               ("U104", P.LVC1G123(), 2, 548.64, 170.18, "8", "C103")):
        p = w.part(ref, part, xx, yy, {vcc: "~+3V3_MCU", "4": "GND"}, unit=unit)
        w.rail_cap(cref, P.C("100n"), p[vcc], "+3V3_MCU", up=5.08)
        s.move_field(ref, "Reference", xx - 6.35, yy, "right", unit=unit)
        s.move_field(ref, "Value", xx - 6.35, yy + 2.54, "right", unit=unit, hide=True)
    s.box(370.84, 139.7, 576.58, 246.38, "Servo watchdog + hardware kill: SERVO_EN_x = SERVO_REQ_x AND one-shot(SERVO_HB)")
    return s


# ------------------------------------------------------------------ sheet 2
def core_power():
    s = Sheet("core_power", "Core power: VUSB / +5V_LOGIC mux (TPS2116), +3V3_SENS, +3V3_RF", page=3,
              comments=(BOARD, "Sheet 2/6: core_power"))
    f = Flow(s, 20, 25, 400)
    w = W(s)
    s.text("Teensy VIN power mux: +5V_LOGIC (priority, VIN1) / VUSB (VIN2) -> TEENSY_VIN", 20.32, 25.4, 2.0, True)
    XU, YU = 101.6, 60.96
    u = w.part("U201", P.TPS2116(), XU, YU, {"3": "~+5V_LOGIC", "6": "~VUSB", "2": "~TEENSY_VIN", "7": "~TEENSY_VIN",
                                             "4": "~MUX_PR1", "5": "~+5V_LOGIC", "8": "~^PWR_SRC_ST", "1": "GND"})
    v1, pr, md, v2 = u["3"], u["4"], u["5"], u["6"]
    xv = v1[0] - 12.7
    w.pwr("+5V_LOGIC", xv, v1[1] - 25.4)
    w.path((xv, v1[1] - 25.4), (xv, v1[1]), v1)
    w.hcap_gnd("C202", P.C("1u25"), xv, v1[1] - 25.4, "~+5V_LOGIC")
    # MODE tied to VIN1 (priority mode); crosses the PR1 line without a junction
    w.path(md, (md[0] - 5.08, md[1]), (md[0] - 5.08, v1[1]))
    # PR1 divider 30k / 10k from +5V_LOGIC
    xd = xv - 10.16
    w.path(pr, (xd, pr[1]))
    w.pullup("R201", P.R("30k"), xd, pr[1], "+5V_LOGIC", "~MUX_PR1", label_side="left")
    w.v("R202", P.R("10k"), xd, pr[1], "~MUX_PR1", "GND", label_side="left")
    # VIN2 from the VUSB pad, 1u at the pin
    yl = v2[1] + 15.24
    xw = v2[0] - 7.62
    w.path(v2, (xw, v2[1]), (xw, yl), (xd - 27.94, yl))
    w.v("C201", P.C("1u25"), xd - 12.7, yl, "~VUSB", "GND")
    w.pwr("VUSB", xd - 27.94, yl)
    pd = w.part("PAD201", P.SOLDER_PAD(), xd - 20.32, yl - 7.62, {"1": "~VUSB"}, value="VUSB wire")
    w.path(pd["1"], (pd["1"][0], yl))
    # output
    o = u.get("2") or u["7"]
    w.path(o, (o[0] + 55.88, o[1]))
    w.pwr("TEENSY_VIN", o[0] + 55.88, o[1])
    w.caps(o[0] + 35.56, o[1], (("C203", P.C("10u25")), ("C204", P.C("100n"))), "TEENSY_VIN")
    # ST: open drain status; pull-up R203 to +3V3_MCU, then down to the hierarchical label
    st = u["8"]
    n = (st[0] + 5.08, st[1] + 10.16)
    w.path(st, (n[0], st[1]), n, (n[0], n[1] + 7.62), (n[0] + 5.08, n[1] + 7.62))
    w.hlabel("PWR_SRC_ST", n[0] + 5.08, n[1] + 7.62, "output")
    l, r = w.h("R203", P.R("10k"), n[0], n[1], "~^PWR_SRC_ST", "~+3V3_MCU", fields="above", rot=270)
    w.path(r, (r[0] + 5.08, r[1]))
    w.pwr("+3V3_MCU", r[0] + 5.08, r[1])

    def ldo(yb, title, ref, part, cin, couts, rail, out_pin, nc_pin):
        s.text(title, 20.32, yb, 2.0, True)
        Y = yb + 22.86
        XL = 101.6
        e = w.part(ref, part, XL, Y, {"1": "~TEENSY_VIN", "3": "~TEENSY_VIN", out_pin: "~" + rail, nc_pin: "NC",
                                      "2": "GND"})
        i, en, o = e["1"], e["3"], e[out_pin]
        w.pwr("TEENSY_VIN", i[0] - 25.4, i[1])
        w.path((i[0] - 25.4, i[1]), i)
        w.path(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, i[1]))
        w.caps(i[0] - 15.24, i[1], (cin,), "TEENSY_VIN")
        x = o[0] + 10.16
        w.path(o, (x + 10.16 * len(couts) + 5.08, o[1]))
        w.caps(x, o[1], couts, rail)
        w.pwr(rail, x + 10.16 * len(couts) + 5.08, o[1])
        return Y + 30.48

    yb = ldo(106.68, "+3V3_SENS 300 mA low-noise LDO (TPS7A2033) - sensors and GNSS", "U202", P.TPS7A2033(),
             ("C205", P.C("1u25")), (("C206", P.C("1u25")), ("C207", P.C("100n"))), "+3V3_SENS", "5", "4")
    yb = ldo(yb, "+3V3_RF 500 mA LDO (TLV75533) - radio (~140 mA TX peaks)", "U203", P.TLV75533(),
             ("C208", P.C("1u25")), (("C209", P.C("1u25")), ("C210", P.C("10u25"))), "+3V3_RF", "5", "4")
    f.y = yb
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
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((15, 20, 200, 104, 0, 12.7), (15, 105, 200, 155, 0, 15.24), (15, 158, 200, 205, 0, 22.86),
           (15, 205, 145, 235, 195.58, -114.3))
    s.box(15.24, 15.24, 200.66, 121.92, "Teensy VIN power mux: +5V_LOGIC (priority) / VUSB -> TEENSY_VIN")
    s.box(15.24, 124.46, 200.66, 180.34, "+3V3_SENS 300 mA low-noise LDO for sensors and GNSS")
    s.box(15.24, 182.88, 200.66, 238.76, "+3V3_RF 500 mA LDO for the radio (~140 mA TX peaks)")
    s.notes_box(205.74, 15.24, 403.86, 121.92, "Design notes + Power flags")
    return s


# ------------------------------------------------------------------ sheet 3, 4: sensors (filled by sensors.py)
from core_sensors import imu, baro  # noqa: E402


# ------------------------------------------------------------------ sheet 5
def ui_debug():
    s = Sheet("ui_debug", "UI and debug: status LEDs, buzzer, debug UART, test points", page=6,
              comments=(BOARD, "Sheet 5/6: ui_debug"))
    w = W(s)
    s.text("Status LEDs: POWER (green), ARMED (red), GNSS FIX / PPS (blue), LOGGING (yellow)", 20.32, 25.4, 2.0, True)

    def led(x, rail, rref, rv, dref, color, value, anet, knet):
        t, m = w.v(rref, P.R(rv), x, 40.64, rail, "~" + anet)
        t, k = w.v(dref, P.LED(color), x, m[1], "~" + anet, "~" + knet, rot=90, value=value)
        return k

    def lowside(x, ky, qref, knet, gnet, rs, rsv, rpd, hl):
        """N-MOSFET under the LED/load column at x: drain up, source GND, gate network to the left."""
        XQ, YQ = x - 2.54, ky + 8.89
        q = w.part(qref, P.AO3400A(), XQ, YQ, {"3": "~" + knet, "2": "GND", "1": "~" + gnet})
        s.move_field(qref, "Reference", x + 2.54, YQ - 1.27, "left")
        s.move_field(qref, "Value", x + 2.54, YQ + 1.27, "left")
        gx, gy = q["1"]
        xg = gx - 5.08
        w.path((gx, gy), (xg, gy))
        w.v(rpd, P.R("100k"), xg, gy, "~" + gnet, "GND", label_side="left")
        l, r = w.h(rs, P.R(rsv), xg - 17.78, gy, "~^" + hl, "~" + gnet)
        w.path(r, (xg, gy))
        w.hlabel(hl, l[0], gy, "input", right=False)

    led(30.48, "TEENSY_VIN", "R501", "2.7k", "D501", "green", "PWR green", "LED_PWR_A", "GND")
    w.gnd(30.48, 71.12)
    s_fix = {}
    k = led(106.68, "TEENSY_VIN", "R502", "1k", "D502", "red", "ARMED red", "LED_ARM_A", "LED_ARM_K")
    lowside(106.68, k[1], "Q501", "LED_ARM_K", "ARM_G", "R503", "100", "R504", "ARM_STATUS")
    k = led(182.88, "TEENSY_VIN", "R505", "1k", "D503", "blue", "GNSS blue", "LED_GNSS_A", "LED_GNSS_K")
    lowside(182.88, k[1], "Q502", "LED_GNSS_K", "PPS_G", "R506", "1k", "R507", "GNSS_PPS")
    k = led(228.6, "+3V3_MCU", "R508", "1k", "D504", "yellow", "LOG yellow", "LED_LOG_A", "^LED_LOG_N")
    w.path(k, (k[0], k[1] + 5.08), (k[0] + 5.08, k[1] + 5.08))
    w.hlabel("LED_LOG_N", k[0] + 5.08, k[1] + 5.08, "input")
    # ---------------- buzzer
    s.text("Buzzer: MLT-8530 magnetic transducer, 2.7 kHz PWM, low-side N-MOSFET + flyback diode", 20.32, 119.38, 2.0, True)
    x = 76.2
    t, p = w.v("R509", P.R("10", "1206"), x, 132.08, "TEENSY_VIN", "~BZ_P")
    t, n = w.v("D505", P.D1N4148W(), x, p[1], "~BZ_P", "~BZ_N", rot=270, label_side="left")
    yb = (p[1] + n[1]) / 2
    w.part("BZ501", P.BUZZER(), x + 15.24, yb, {"1": "~BZ_P", "2": "~BZ_N"})
    w.path(p, (x + 5.08, p[1]), (x + 5.08, yb - 2.54), (x + 10.16, yb - 2.54))
    w.path(n, (x + 7.62, n[1]), (x + 7.62, yb + 2.54), (x + 10.16, yb + 2.54))
    lowside(x, n[1], "Q503", "BZ_N", "BZ_G", "R510", "100", "R511", "BUZZER_PWM")
    # ---------------- debug UART
    s.text("Debug UART (JST GH 4p side-entry: 3V3, TX, RX, GND) - Serial3", 215.9, 119.38, 2.0, True)
    XS, Y1, Pr = 345.44, 134.62, 10.16
    jn = {"1": "~DBG_3V3_F", "2": "~DBG_TX_C", "3": "~DBG_RX_C", "4": "GND"}
    j = w.part("J501", P.CONN("SM04B-GHS-TB", 4), XS + 7.62, Y1 + 2.54, {"1": "~DBG_3V3_F", "2": "~DBG_TX_C",
                                                                       "3": "~DBG_RX_C", "4": "~GND"})
    s.move_field("J501", "Reference", XS + 10.16, Y1 - 3.81, "left")
    s.move_field("J501", "Value", XS + 10.16, Y1 - 1.27, "left")
    w.gnd(*j["4"], text=False)

    def fan(k, x0):
        px, py = j[str(k)]
        if k == 1:
            w.path((x0, Y1), (px, py))
        else:
            xk = XS - 2.54 * (6 - k)
            w.path((x0, Y1 + Pr * (k - 1)), (xk, Y1 + Pr * (k - 1)), (xk, py), (px, py))

    w.pwr("+3V3_MCU", 266.7, Y1)
    w.path((266.7, Y1), (276.86, Y1))
    l, r = w.h("F501", P.PTC0805(), 276.86, Y1, "~+3V3_MCU", "~DBG_3V3_F", fields="above")
    w.label("DBG_3V3_F", *r)
    fan(1, r[0])
    for k, name, ref, shape, rot in ((2, "DBG_TX", "R512", "input", None), (3, "DBG_RX", "R513", "output", 270)):
        y = Y1 + Pr * (k - 1)
        w.hlabel(name, 276.86, y, shape, right=False)
        l, r = w.h(ref, P.R("100"), 276.86, y, "~^" + name, jn[str(k)], rot=rot)
        w.label(jn[str(k)][1:], *r)
        fan(k, r[0])
    e = w.part("U501", P.TPD4E05U06(), 309.88, 180.34, {"1": "~DBG_TX_C", "2": "~DBG_RX_C", "4": "~DBG_3V3_F",
                                                        "5": "NC", "3": "GND", "8": "~GND", "6": "NC", "7": "NC",
                                                        "9": "NC", "10": "NC"})
    s.move_field("U501", "Value", 309.88 + 3.81, 180.34 + 13.97, "left")
    w.label("DBG_TX_C", *e["1"], right=False)
    w.label("DBG_RX_C", *e["2"], right=False)
    w.label("DBG_3V3_F", *e["4"])
    # ---------------- test points
    s.text("Test points: rails + loop time (Keystone 5019), buses (1 mm copper pads)", 20.32, 200.66, 2.0, True)
    n = 501
    x = 25.4
    for net in ("TEENSY_VIN", "+5V_LOGIC", "+3V3_MCU", "+3V3_SENS", "+3V3_RF"):
        w.part("TP%d" % n, P.TP(), x, 218.44, {"1": net}, rot=180, value=net)
        s.move_field("TP%d" % n, "Reference", x + 2.54, 220.98, "left")
        s.move_field("TP%d" % n, "Value", x + 2.54, 223.52, "left")
        n += 1
        x += 22.86
    for net in ("GND", "GND", "SERVO_HB"):
        e = w.part("TP%d" % n, P.TP(), x, 218.44, {"1": "GND" if net == "GND" else "~^" + net}, value=net)
        s.move_field("TP%d" % n, "Reference", x + 2.54, 215.9, "left")
        s.move_field("TP%d" % n, "Value", x + 2.54, 218.44, "left")
        if net != "GND":
            ex, ey = e["1"]
            w.path((ex, ey), (ex, ey + 2.54), (ex + 5.08, ey + 2.54))
            w.hlabel(net, ex + 5.08, ey + 2.54, "input")
        n += 1
        x += 15.24
    x, y = 25.4, 238.76
    for i, net in enumerate(("I2C_SDA", "I2C_SCL", "SPI1_SCK", "SPI1_MOSI", "SPI1_MISO", "SPI0_SCK", "SPI0_MOSI",
                             "SPI0_MISO", "CAN_TX", "CAN_RX", "UART_TX", "UART_RX", "GNSS_TX", "GNSS_RX", "GNSS_PPS",
                             "DBG_TX", "DBG_RX")):
        if i == 9:
            x, y = 25.4, 259.08
        e = w.part("TP%d" % n, P.TP_PAD(), x, y, {"1": "~^" + net}, value=net)
        s.move_field("TP%d" % n, "Reference", x + 2.54, y - 2.54, "left")
        s.move_field("TP%d" % n, "Value", x + 2.54, y, "left")
        ex, ey = e["1"]
        w.path((ex, ey), (ex, ey + 2.54), (ex + 5.08, ey + 2.54))
        w.hlabel(net, ex + 5.08, ey + 2.54, "passive")
        n += 1
        x += 27.94
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 110, 262), (115, 270, 410)]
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
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((250, 115, 400, 205, -38.1, -7.62), (15, 203, 280, 275, 0, 2.54))
    s.box(15.24, 15.24, 254, 101.6, "Status LEDs: POWER (green), ARMED (red), GNSS FIX / PPS (blue), LOGGING (yellow)")
    s.notes_box(259.08, 15.24, 403.86, 101.6, "Design notes")
    s.box(15.24, 106.68, 170.18, 195.58, "Buzzer: MLT-8530, 2.7 kHz PWM, low-side N-MOSFET + flyback diode")
    s.box(175.26, 106.68, 403.86, 195.58, "Debug UART (JST GH 4p side-entry: 3V3, TX, RX, GND), Serial3")
    s.box(15.24, 200.66, 289.56, 279.4, "Test points: rails + loop time (Keystone 5019), buses (1 mm copper pads)")
    return s


# ------------------------------------------------------------------ sheet 6
RF_RADIO = RF_J603
RF_GNSS = RF_J604


def stack_interface():
    s = Sheet("stack_interface", "Stack interface to Power/IO board, harness to RF board", page=7,
              comments=(BOARD, "Sheet 6/6: stack_interface"))
    w = W(s)

    def fan_conn(ref, part, pins, XS, Y1, P_, row):
        """Connector with pins on the left; pin k is fanned out to row height Y1 + P_*(k-1) (staircase, no
        crossings). row(k, net, y) draws the row content and returns the x where the row wire starts."""
        N = len(pins)
        c = {}
        for i, n in enumerate(pins):
            c[str(i + 1)] = n if n.startswith("~") else ("~" + n if n in sch.POWER else "~^" + n)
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
                w.path((px, py), (xk, py), (xk, Y1))        # second pin of the same rail: join row 1
            elif k == 1:
                x0 = row(k, n.lstrip("~"), Y1)
                w.path((x0, Y1), (px, py))
            else:
                x0 = row(k, n.lstrip("~"), yk)
                w.path((x0, yk), (xk, yk), (xk, py), (px, py))
        return j

    def simple(xh):
        def row(k, n, y):
            if n in sch.POWER:
                w.pwr(n, xh + 12.7, y)
                return xh + 12.7
            w.hlabel(n.lstrip("~"), xh, y, "passive", right=False)
            return xh
        return row

    s.text("Stack connectors to Power/IO board (2x JST GH 15p top-entry, pin-for-pin with power_io J601/J602)",
           15.24, 25.4, 2.0, True)
    fan_conn("J601", P.CONN("BM15B-GHS-TBT", 15), J601, 106.68, 40.64, 5.08, simple(55.88))
    fan_conn("J602", P.CONN("BM15B-GHS-TBT", 15), J602, 236.22, 40.64, 5.08, simple(185.42))
    tbl = "STACK PINOUT (pin: J601 | J602)\n" + "\n".join("%2d: %-12s | %s" % (i + 1, a, b) for i, (a, b) in enumerate(zip(J601, J602)))
    s.text(tbl, 287.02, 38.1, 1.27)
    # ---- RF harness J603 (radio, SPI0 branch through 22R) and J604 (GNSS + mag)
    s.text("RF board harness: J603 radio (JST GH 15p), J604 GNSS + magnetometer I2C (JST GH 8p)", 15.24, 127.0, 2.0, True)
    XH = 116.84
    series = {"RADIO_SCK": ("R601", "SPI0_SCK", True), "RADIO_MOSI": ("R602", "SPI0_MOSI", True),
              "RADIO_MISO": ("R603", "SPI0_MISO", False), "RADIO_NSS": ("R604", "RADIO_CS", True)}

    def radio_row(k, n, y):
        if n in sch.POWER:
            w.pwr(n, XH + 12.7, y)
            return XH + 12.7
        if n in series:
            ref, hl, pin1_left = series[n]
            w.hlabel(hl, XH, y, "passive", right=False)
            l, r = w.h(ref, P.R("22"), XH, y, "~^" + hl, "~" + n, rot=None if pin1_left else 270)
            return r[0]
        if n == "RADIO_RST":
            xp = XH - 22.86
            w.path((XH, y), (xp - 5.08, y))
            w.pullup("R608", P.R("10k"), xp, y, "+3V3_RF", "~^RADIO_RST")
            w.hlabel(n, xp - 5.08, y, "passive", right=False)
            return XH
        w.hlabel(n, XH, y, "passive", right=False)
        return XH
    rpins = [n if n in sch.POWER or n == "GND" else ("~" + n if n in series else n) for n in RF_RADIO]
    fan_conn("J603", P.CONN("BM15B-GHS-TBT", 15), rpins, 180.34, 139.7, 7.62, radio_row)
    fan_conn("J604", P.CONN("BM08B-GHS-TBT", 8), RF_GNSS, 360.68, 139.7, 7.62, simple(325.12))
    # ---- SPI0 branch to the expansion port (stack J602)
    s.text("SPI0 branch to the expansion port (via stack J602)", 15.24, 139.7, 1.5, True)
    for i, (ref, a, bn, pin1_left) in enumerate((("R605", "SPI0_SCK", "EXP_SPI_SCK", True),
                                                 ("R606", "SPI0_MOSI", "EXP_SPI_MOSI", True),
                                                 ("R607", "SPI0_MISO", "EXP_SPI_MISO", False))):
        y = 152.4 + 10.16 * i
        w.hlabel(a, 35.56, y, "passive", right=False)
        l, r = w.h(ref, P.R("22"), 35.56, y, "~^" + a, "~^" + bn, rot=None if pin1_left else 270)
        w.path(r, (r[0] + 5.08, y))
        w.hlabel(bn, r[0] + 5.08, y, "passive")
    desc = {"RADIO_NSS": "RADIO_NSS (22R)", "RADIO_TXEN": "RADIO_TXEN (pin 17)", "RADIO_RFOFF": "RADIO_RFOFF (TCA9535 P14)", "RADIO_SCK": "RADIO_SCK (22R)", "RADIO_MOSI": "RADIO_MOSI (22R)",
            "RADIO_MISO": "RADIO_MISO (22R)", "GNSS_TX": "GNSS_TX (MCU TX1 -> GNSS RXD)",
            "GNSS_RX": "GNSS_RX (MCU RX1 <- GNSS TXD)", "GNSS_PPS": "GNSS_PPS (GNSS -> MCU pin 22)",
            "RADIO_RST": "RADIO_RST (10k pull-up)", "I2C_SDA": "I2C_SDA (mag)", "I2C_SCL": "I2C_SCL (mag)"}
    tbl = "RF HARNESS PINOUT\nJ603 radio (BM15B-GHS-TBT)\n" + "\n".join("%2d: %s" % (i + 1, desc.get(n, n)) for i, n in enumerate(RF_RADIO))
    tbl += "\nJ604 GNSS / mag (BM08B-GHS-TBT)\n" + "\n".join("%2d: %s" % (i + 1, desc.get(n, n)) for i, n in enumerate(RF_GNSS))
    s.text(tbl, 15.24, 190.5, 1.27)
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 195, 410)]
    f.y = 25
    f.notes(
        "DESIGN NOTES\n"
        "- J601/J602 nets come from the same source list as power_io (tools/schgen/stack_pinout.py): pin n = pin n.\n"
        "- RF harness split into two connectors: one GH-15 cannot carry 15 signals/rails plus enough GND returns.\n"
        "  J603 radio: 2x +3V3_RF (~140 mA TX), 4x GND, SPI with GND around SCK, TXEN + RFOFF for the PA/LNA switch.\n"
        "  J604: GNSS UART + PPS, magnetometer I2C (Wire, shared with INA237 / TCA9535), +3V3_SENS.\n"
        "- SPI0 is shared by the radio (CS pin 10) and the expansion port (CS pin 36); 22R series resistors split the\n"
        "  branches so each cable stub is source-terminated. Expansion lines have a further 100R on the power board.\n"
        "- RADIO_RST driven by TCA9535 P02, 10k pull-up to +3V3_RF keeps the radio out of reset while the port is input.\n"
        "- All harness signals are 3.3 V logic. GNSS and magnetometer are powered from +3V3_SENS, radio from +3V3_RF.",
        page_w=420, page_h=297)
    # ---------------- block layout (Ben's box style)
    s.drop_texts(keep=("DESIGN NOTES", "STACK PINOUT", "RF HARNESS PINOUT"))
    s.move((74, 125, 230, 252, 12.7, 0))
    s.set_text("RF HARNESS PINOUT", 17.78, 193.04)
    s.set_text("STACK PINOUT", 279.4, 27.94)
    s.box(15.24, 15.24, 269.24, 116.84, "Stack connectors to Power/IO board (2x JST GH 15p top-entry, = power_io J601/J602)")
    s.box(274.32, 15.24, 403.86, 116.84, "Stack pinout")
    s.box(15.24, 121.92, 78.74, 180.34, "SPI0 branch to EXP port")
    s.box(15.24, 182.88, 78.74, 251.46, "RF harness pinout")
    s.box(83.82, 121.92, 271.78, 251.46, "J603 radio harness to RF board (JST GH 15p)")
    s.box(276.86, 121.92, 403.86, 198.12, "J604 GNSS + magnetometer I2C (JST GH 8p)")
    s.notes_box(276.86, 200.66, 403.86, 248.92, "Design notes")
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
