"""RocketX Avionics Power/IO board, rev A - schematic generator.
Run: python build.py [sheet ...]   (no args = all sheets). Writes avionics/power_io/*.kicad_sch."""
import os
import sys
import sch
import symgen
import fpgen
from sch import Sheet, Flow
import parts as P

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "power_io"))
PROJECT = "power_io"
sch.PROJECT = PROJECT
ROOT_UUID = str(sch.uid("root"))
sch.ROOT_UUID = ROOT_UUID
DATE = "2026-12-06"
BOARD = "RocketX Avionics - Power/IO board, rev A, 2026-12-06"


from libdefs import custom_symbols


# ------------------------------------------------------------------ sheet 1
def power_input():
    s = Sheet("power_input", "Power input: battery + pad eFuses, ORing, INA228, VBAT_SENSE", page=2,
              comments=(BOARD, "Sheet 1/6: power_input"))
    f = Flow(s, 20, 25, 570 if s.paper == "A2" else 400)
    f.heading("Battery input (XT30) - TVS - eFuse U101 (I_LIM 5.5 A) - shunt R101 - VBAT_PROT")
    # visible power chain (real wires): XT30 -> TVS -> C101/C102 -> eFuse IN; eFuse OUT -> shunt -> VBAT_PROT
    R = sch.snap(f.y + 10.16)                       # y of the VBAT rail
    XD, XC1, XC2, XU, XR = 48.26, 63.5, 78.74, 116.84, 157.48
    s.place("J101", P.XT30(), 30.48, R + 2.54, {"1": "~GND", "2": "~VBAT_IN"}, rot=180)
    j = dict(s.ends)
    s.place("D101", P.TVS("SMF15CA"), XD, R + 7.62, {"1": "~VBAT_IN", "2": "GND"}, rot=270)
    s.move_field("D101", "Reference", XD + 2.54, R + 6.35, "left")
    s.move_field("D101", "Value", XD + 2.54, R + 8.89, "left")
    s.place("C101", P.C("1u25"), XC1, R + 7.62, {"1": "~VBAT_IN", "2": "GND"})
    s.place("C102", P.C("1u25"), XC2, R + 7.62, {"1": "~VBAT_IN", "2": "GND"})
    s.place("U101", P.TPS25947(), XU, R + 7.62, {"5": "~VBAT_IN", "6": "~VBAT_EFUSE", "1": "BAT_EN", "2": "BAT_OV",
                                                 "4": "NC", "3": "NC", "7": "BAT_DVDT", "10": "BAT_ITMR",
                                                 "9": "BAT_ILM", "8": "GND"})
    s.place("R101", P.SHUNT(), XR, R, {"1": "~VBAT_EFUSE", "2": "~VBAT_PROT"}, rot=90)
    s.move_field("R101", "Reference", XR, R - 2.54)
    s.move_field("R101", "Value", XR, R + 2.54)
    gx, gy = j["1"]                                  # J101 pin 1 (GND, '-'): short wire down to a GND symbol
    s.wire(gx, gy, gx + 2.54, gy)
    s.wire(gx + 2.54, gy, gx + 2.54, gy + 2.54)
    s.power("GND", gx + 2.54, gy + 2.54, 270)
    xs = [j["2"][0], XD, XC1, XC2, XU - 19.05]       # VBAT_IN: J101 pin 2 (+) -> D101 -> C101 -> C102 -> U101 IN
    for a, b in zip(xs, xs[1:]):
        s.wire(a, R, b, R)
    s.wire(XU + 19.05, R, XR - 6.35, R)              # VBAT_EFUSE: U101 OUT -> shunt
    s.wire(XR + 6.35, R, XR + 8.89, R)               # VBAT_PROT: shunt -> rail symbol
    s.power("VBAT_PROT", XR + 8.89, R, 90)
    for x in (XD, XC1, XC2):
        s.junction(x, R)
    s.label("VBAT_IN", XD + 2.54, R, 0)
    s.label("VBAT_EFUSE", XU + 21.59, R, 0)
    for n in ("VBAT_IN", "VBAT_EFUSE"):
        s.local_nets[n] = s.local_nets.get(n, 0) + 1
    f.rows.append((f.y, R + 36, 180))
    f.y, f.x, f.rowh = R + 38, f.x0, 0
    f.place("R102", P.R("1M"), {"1": "VBAT_IN", "2": "BAT_EN"})
    f.place("R103", P.R("169k"), {"1": "BAT_EN", "2": "BAT_OV"})
    f.place("R104", P.R("107k"), {"1": "BAT_OV", "2": "GND"})
    f.place("R105", P.R("604"), {"1": "BAT_ILM", "2": "GND"})
    f.place("C103", P.C("2n2"), {"1": "BAT_ITMR", "2": "GND"})
    f.place("C104", P.C("1n"), {"1": "BAT_DVDT", "2": "GND"})
    f.newline()
    f.heading("Battery current / voltage monitor (INA228, I2C address 0x40)")
    f.place("U103", P.INA228(), {"10": "VBAT_EFUSE", "9": "~VBAT_PROT", "8": "VBAT_EFUSE", "6": "+3V3_EXP", "7": "GND",
                                  "1": "GND", "2": "GND", "4": "^I2C_SDA", "5": "^I2C_SCL", "3": "^INA_ALERT"})
    px, py = s.ends["9"]                             # IN- -> VBAT_PROT symbol pointing down (keeps the text off the pins)
    s.wire(px, py, px - 2.54, py)
    s.wire(px - 2.54, py, px - 2.54, py + 2.54)
    s.power("VBAT_PROT", px - 2.54, py + 2.54, 270)
    f.place("C111", P.C("100n"), {"1": "+3V3_EXP", "2": "GND"})
    f.place("R115", P.R("10k"), {"1": "+3V3_EXP", "2": "^INA_ALERT"})
    f.skip(10)
    f.heading("VBAT_SENSE (VBAT_PROT / 5.52, 3.08 V at 17 V) + RC filter")
    f.place("R112", P.R("100k"), {"1": "VBAT_PROT", "2": "VSNS_DIV"})
    f.place("R113", P.R("22.1k"), {"1": "VSNS_DIV", "2": "GND"})
    f.place("R114", P.R("1k"), {"1": "VSNS_DIV", "2": "^VBAT_SENSE"})
    f.place("C110", P.C("100n"), {"1": "^VBAT_SENSE", "2": "GND"})
    f.newline()
    f.heading("Pad / umbilical input (JST GH 6p) - eFuse U102 (I_LIM 2.0 A), UART with 100R + ESD")
    f.place("J102", P.CONN("SM06B-GHS-TB", 6), {"1": "PAD_V_IN", "2": "PAD_V_IN", "3": "GND", "4": "GND",
                                                 "5": "UMB_TX_C", "6": "UMB_RX_C"})
    f.place("D102", P.TVS("SMF15CA"), {"1": "PAD_V_IN", "2": "GND"})
    f.place("C105", P.C("1u25"), {"1": "PAD_V_IN", "2": "GND"})
    f.place("U102", P.TPS25947(), {"5": "PAD_V_IN", "6": "VBAT_PROT", "1": "PAD_EN", "2": "PAD_OV", "4": "NC", "3": "NC",
                                    "7": "PAD_DVDT", "10": "PAD_ITMR", "9": "PAD_ILM", "8": "GND"})
    f.place("R106", P.R("1M"), {"1": "PAD_V_IN", "2": "PAD_EN"})
    f.place("R107", P.R("169k"), {"1": "PAD_EN", "2": "PAD_OV"})
    f.place("R108", P.R("107k"), {"1": "PAD_OV", "2": "GND"})
    f.place("R109", P.R("1.65k"), {"1": "PAD_ILM", "2": "GND"})
    f.place("C106", P.C("2n2"), {"1": "PAD_ITMR", "2": "GND"})
    f.place("C107", P.C("1n"), {"1": "PAD_DVDT", "2": "GND"})
    f.newline()
    f.place("R110", P.R("100"), {"1": "^UART_TX", "2": "UMB_TX_C"})
    f.place("R111", P.R("100"), {"1": "UMB_RX_C", "2": "^UART_RX"})
    f.place("U104", P.TPD4E05U06(), {"1": "UMB_TX_C", "2": "UMB_RX_C", "4": "NC", "5": "NC", "3": "GND", "8": "GND",
                                      "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
    f.place("C108", P.C("10u25"), {"1": "VBAT_PROT", "2": "GND"})
    f.place("C109", P.C("10u25"), {"1": "VBAT_PROT", "2": "GND"})
    f.newline()
    s.pwr_flag("VBAT_IN", 30, f.y + 5)
    s.pwr_flag("VBAT_EFUSE", 90, f.y + 5)
    s.pwr_flag("VBAT_PROT", 120, f.y + 5)
    s.pwr_flag("GND", 150, f.y + 5)
    s.pwr_flag("PAD_V_IN", 60, f.y + 5)
    f.rows.append((f.y, f.y + 12, 180))
    f.y += 15
    f.notes(
        "DESIGN NOTES\n"
        "- U101/U102 = TPS259470ARPWR (auto-retry 110 ms, adjustable OVLO, active current limit, FLT/AUXOFF).\n"
        "  Active ORing per TPS25947 datasheet Fig. 8-7: OUT pins tied to VBAT_PROT, each device blocks reverse current\n"
        "  (FET off at VIN-VOUT = -29 mV). The higher input supplies the board; equal inputs share.\n"
        "- I_LIM: R_ILM = 3334 / I_LIM -> 604R = 5.52 A (battery), 1.65k = 2.02 A (pad). Fast trip 2x I_LIM.\n"
        "- UVLO/OVLO divider (U101: R102/R103/R104, U102: R106/R107/R108) = 1.00M / 169k / 107k (1276k), top at the eFuse IN node.\n"
        "  TPS25947 thresholds min/typ/max: V_UVLO(R) 1.183/1.20/1.223 V, V_UVLO(F) 1.076/1.09/1.116 V (hysteresis ~110 mV);\n"
        "  V_OV(R) 1.183/1.20/1.223 V, V_OV(F) 1.076/1.09/1.116 V.\n"
        "  Turn-on   V_IN = V_UVLO(R) x 1276/276 = 5.47/5.55/5.65 V    turn-off  V_IN = V_UVLO(F) x 1276/276 = 4.97/5.04/5.16 V\n"
        "  OV off    V_IN = V_OV(R) x 1276/107   = 14.11/14.31/14.58 V  OV back on V_IN = V_OV(F) x 1276/107 = 12.83/13.00/13.31 V\n"
        "  (+-1 % resistors add ~+-1 %; pin leakage +-0.1 uA x 216k = +-22 mV at the pin, ~+-1.8 %).\n"
        "  2S min 6.0 V ... 3S max 12.6 V operate; a 4S pack (16.8 V) is locked out. Downstream bucks 17 V rec. / 20 V abs max.\n"
        "- REVERSE BATTERY (-12.6 V at the XT30): D101/D102 SMF15CA bidirectional (Vrwm 15 V) do not conduct in reverse.\n"
        "  TPS25947 IN rated down to max(-15 V, V_OUT - 21 V): OK on its own. If the pad supply holds VBAT_PROT at ~12 V the\n"
        "  limit is ~-9 V, so a reversed battery WITH the pad supply connected exceeds the rating (never do both).\n"
        "  EN/UVLO + OVLO: datasheet asks < 10 uA pin current in reverse polarity: (12.6 - 0.6 V)/1.00M - 0.6 V/107k = ~6 uA -> OK\n"
        "  (top resistor >= 350k as recommended). INA228 sits after U101 (IN+ and VBUS on VBAT_EFUSE, IN- on VBAT_PROT), so it\n"
        "  never sees the reversed input (abs max -0.3 V on IN+/IN-/VBUS).\n"
        "- ITIMER 2.2 nF -> ~1.8 ms overcurrent blanking. DVDT 1 nF -> 2 V/ms output slew (~120 mA inrush into ~60 uF).\n"
        "- FLT and AUXOFF open-drain outputs unused (no stack pins left) -> no connect.\n"
        "- Shunt R101 after the battery eFuse, before the OR node (U101 OUT -> R101 -> VBAT_PROT): INA228 measures battery-only\n"
        "  current/charge; VBUS = VBAT_EFUSE (battery minus eFuse drop; reads 0 V while U101 is off). Reverse-current blocking is\n"
        "  unaffected: each TPS25947 compares its own IN and OUT pins; the 10 mOhm adds only 55 mV at 5.5 A, so the battery must be\n"
        "  ~55 mV above the pad supply to take the full load. Route IN+/IN- as a Kelvin pair from the shunt pads.\n"
        "  Shunt 10 mOhm: 0.30 W at 5.5 A (WSLP1206 rated 1 W).\n"
        "- UMB UART shares the stack UART_TX/UART_RX with the expansion port (no free stack pins);\n"
        "  expansion RX series resistor R505 is DNP by default (see can_expansion).\n"
        "- XT30PW-M: KiCad footprint marks pad 1 '-' / pad 2 '+'; Amass drawing has no polarity mark -> verify on part.")
    return s


# ------------------------------------------------------------------ sheet 2
def logic_power():
    s = Sheet("logic_power", "Logic power: +5V_LOGIC (TPS62163) and +3V3_EXP (TLV75533)", page=3,
              comments=(BOARD, "Sheet 2/6: logic_power"))
    f = Flow(s, 20, 25, 570 if s.paper == "A2" else 400)
    f.heading("+5V_LOGIC 1 A buck (TPS62163, fixed 5.0 V, 2.5 MHz)")
    f.place("C201", P.C("10u25"), {"1": "VBAT_PROT", "2": "GND"})
    f.place("C202", P.C("100n"), {"1": "VBAT_PROT", "2": "GND"})
    f.place("U201", P.TPS62163(), {"2": "VBAT_PROT", "3": "VBAT_PROT", "1": "GND", "4": "GND", "9": "GND", "5": "GND",
                                    "6": "+5V_LOGIC", "7": "SW_5V", "8": "NC"})
    f.place("L201", P.INDUCTOR("5V"), {"1": "SW_5V", "2": "+5V_LOGIC"})
    f.place("C203", P.C("22u16"), {"1": "+5V_LOGIC", "2": "GND"})
    f.place("C204", P.C("22u16"), {"1": "+5V_LOGIC", "2": "GND"})
    f.newline()
    f.heading("+3V3_EXP 500 mA LDO (TLV75533) - expansion port 3V3 and local 3.3 V logic")
    f.place("C205", P.C("1u25"), {"1": "+5V_LOGIC", "2": "GND"})
    f.place("U202", P.TLV75533(), {"1": "+5V_LOGIC", "3": "+5V_LOGIC", "2": "GND", "4": "NC", "5": "+3V3_EXP"})
    f.place("C206", P.C("1u25"), {"1": "+3V3_EXP", "2": "GND"})
    f.place("C207", P.C("100n"), {"1": "+3V3_EXP", "2": "GND"})
    f.newline()
    s.pwr_flag("+5V_LOGIC", 30, f.y + 5)
    f.rows.append((f.y, f.y + 12, 180))
    f.y += 15
    f.notes(
        "DESIGN NOTES\n"
        "- TPS62163: fixed 5.0 V; FB tied to AGND (datasheet recommendation for fixed versions), VOS sensed at C203.\n"
        "  EN tied to VIN (EN rated to VIN). PG unused -> no connect (allowed floating per datasheet).\n"
        "  L201 2.2 uH XFL4020-222MEC (Isat 3.1 A @10% drop >= 1.5 A requirement), COUT 2x 22 uF 16 V (datasheet: 2.2 uH / 22 uF).\n"
        "  Exposed pad (pin 9) to AGND/GND plane.\n"
        "- TLV75533: VIN 1.45-5.5 V, CIN >= 1 uF, COUT 1 uF (>= 0.47 uF effective). +3V3_EXP also powers on-board 3.3 V\n"
        "  logic (INA228, 74LVC2G08, TCAN1044 VIO, pull-ups, arming loop). Expansion port gets it through PTC F504.\n"
        "- Budget: +5V_LOGIC 1 A = core stack (2 pins) + CAN 5 V (0.5 A PTC) + EXP 5 V (0.5 A PTC) + LDO.")
    return s


# ------------------------------------------------------------------ sheet 3
def servo_power():
    s = Sheet("servo_power", "Servo power: SERVO_A / SERVO_B (2x TPS62130) with hardware arming", page=4,
              comments=(BOARD, "Sheet 3/6: servo_power"))
    f = Flow(s, 20, 25, 570 if s.paper == "A2" else 400)
    for i, X in enumerate(("A", "B")):
        n = 300 + 10 * i
        f.heading("SERVO_%s 3 A buck (TPS62130, 5.0 V default, 6.0 V with R%d fitted)" % (X, n + 7))
        f.place("C%d" % (n + 1), P.C("10u25"), {"1": "VBAT_PROT", "2": "GND"})
        f.place("C%d" % (n + 2), P.C("10u25"), {"1": "VBAT_PROT", "2": "GND"})
        f.place("C%d" % (n + 3), P.C("100n"), {"1": "VBAT_PROT", "2": "GND"})
        f.place("U%d" % (301 + i), P.TPS62130(), {"10": "VBAT_PROT", "11": "VBAT_PROT", "12": "VBAT_PROT", "13": "EN_" + X,
                                                  "9": "SS_" + X, "8": "GND", "7": "GND", "6": "GND", "15": "GND", "16": "GND",
                                                  "17": "GND", "1": "SW_" + X, "2": "SW_" + X, "3": "SW_" + X,
                                                  "14": "SERVO_" + X, "4": "^PG_SERVO", "5": "FB_" + X})
        f.place("C%d" % (n + 4), P.C("3n3"), {"1": "SS_" + X, "2": "GND"})
        f.place("L%d" % (301 + i), P.INDUCTOR("SERVO"), {"1": "SW_" + X, "2": "SERVO_" + X})
        f.place("R%d" % (n + 5), P.R("536k"), {"1": "SERVO_" + X, "2": "FB_" + X})
        f.place("R%d" % (n + 6), P.R("102k"), {"1": "FB_" + X, "2": "GND"})
        f.place("R%d" % (n + 7), P.R("432k"), {"1": "FB_" + X, "2": "GND"}, dnp=True)
        for k in (5, 6, 7):
            f.place("C%d" % (n + k), P.C("22u16"), {"1": "SERVO_" + X, "2": "GND"})
        f.newline()
    f.heading("Enable logic: EN_x = SERVO_EN_x (MCU) AND ARM (hardware arming loop)")
    f.place("U303", P.LVC2G08(), {"1": "^SERVO_EN_A", "2": "^ARM_STATUS", "7": "EN_A"}, unit=1)
    f.place("U303", P.LVC2G08(), {"5": "^SERVO_EN_B", "6": "^ARM_STATUS", "3": "EN_B"}, unit=2)
    f.place("U303", P.LVC2G08(), {"8": "+3V3_EXP", "4": "GND"}, unit=3)
    f.place("C321", P.C("100n"), {"1": "+3V3_EXP", "2": "GND"})
    f.place("R321", P.R("100k"), {"1": "^SERVO_EN_A", "2": "GND"})
    f.place("R322", P.R("100k"), {"1": "^SERVO_EN_B", "2": "GND"})
    f.place("R323", P.R("100k"), {"1": "+3V3_EXP", "2": "^PG_SERVO"})
    f.newline()
    f.heading("Arming connector (JST GH 2p): loop closed = ARMED, open/unplugged = SAFE")
    f.place("J301", P.CONN("SM02B-GHS-TB", 2), {"1": "ARM_SUP_C", "2": "ARM_RET_C"})
    f.place("F301", P.PTC("020/33X"), {"1": "+3V3_EXP", "2": "ARM_SUP_C"})
    f.place("D301", P.TPD1E10B06(), {"1": "ARM_SUP_C", "2": "GND"})
    f.place("D302", P.TPD1E10B06(), {"1": "ARM_RET_C", "2": "GND"})
    f.place("R324", P.R("1k"), {"1": "ARM_RET_C", "2": "^ARM_STATUS"})
    f.place("R325", P.R("10k"), {"1": "^ARM_STATUS", "2": "GND"})
    f.newline()
    f.heading("DNP option: HV servos - U304 eFuse feeds SERVO_B directly from VBAT_PROT")
    f.place("U304", P.TPS25947(), {"5": "VBAT_PROT", "6": "SERVO_B", "1": "EN_B", "2": "GND", "4": "NC", "3": "NC",
                                    "7": "HV_DVDT", "10": "HV_ITMR", "9": "HV_ILM", "8": "GND"}, dnp=True)
    f.place("R326", P.R("1.1k"), {"1": "HV_ILM", "2": "GND"}, dnp=True)
    f.place("C322", P.C("2n2"), {"1": "HV_ITMR", "2": "GND"}, dnp=True)
    f.place("C323", P.C("1n"), {"1": "HV_DVDT", "2": "GND"}, dnp=True)
    f.newline()
    s.pwr_flag("SERVO_A", 30, f.y + 5)
    s.pwr_flag("SERVO_B", 60, f.y + 5)
    f.rows.append((f.y, f.y + 12, 100))
    f.y += 15
    f.notes(
        "DESIGN NOTES\n"
        "- TPS62130: V_FB = 0.8 V, VOUT = 0.8 x (1 + R_top/R_bot). 536k/102k -> 5.00 V. Fit R307/R317 (432k || 102k = 82.5k)\n"
        "  -> 6.00 V (TPS62130 max VOUT 6.0 V). FSW = GND (2.5 MHz), DEF = GND (no +5 %). SS 3.3 nF -> ~1.65 ms.\n"
        "  AVIN (pin 10) needs its own 100 nF to AGND close to the pin (C303/C313). CIN 2x 10 uF 25 V.\n"
        "  L301/L302 2.2 uH (datasheet standard 2.2 uH + 22 uF; Isat >= 4 A required). COUT 3x 22 uF 16 V per rail.\n"
        "- PG of both bucks wired-AND on PG_SERVO (open drain, 100k to +3V3_EXP): high only when both rails in regulation.\n"
        "  (Stack connectors have no room for separate PG_A/PG_B.)\n"
        "- ARM logic: J301 pin 1 = 3.3 V through 0.2 A PTC, pin 2 returns via 1k into ARM_STATUS (10k pull-down).\n"
        "  Wire the remove-before-flight device so the loop is CLOSED when armed (pin pulled). Broken wire = SAFE.\n"
        "  SERVO_EN_A/B have 100k pull-downs: MCU in reset = rails off. 74LVC2G08 inputs are 5.5 V tolerant.\n"
        "- HV option (all DNP): fit U304, R326 (3.0 A limit), C322, C323; REMOVE L302 so the buck is disconnected;\n"
        "  change D402 (SERVO_B TVS) to SMF15A. U304 EN = EN_B (arming still applies), OVLO grounded (no OV trip),\n"
        "  SERVO_B then = VBAT (6.0-12.6 V). Servo V+ PTCs (16 V) remain within rating up to 12.6 V.")
    return s


# ------------------------------------------------------------------ sheet 4
def servo_outputs():
    s = Sheet("servo_outputs", "Servo outputs CH1-CH8 (JST GH 3p: SIG, V+, GND)", page=5,
              comments=(BOARD, "Sheet 4/6: servo_outputs"))
    f = Flow(s, 20, 25, 570 if s.paper == "A2" else 400)
    for ch in range(1, 9):
        if ch in (1, 5):
            f.heading("CH%d-CH%d on SERVO_%s" % (ch, ch + 3, "A" if ch < 5 else "B"))
        rail = "SERVO_A" if ch <= 4 else "SERVO_B"
        f.place("R%d" % (400 + ch), P.R("220"), {"1": "^PWM%d" % ch, "2": "SIG%d" % ch})
        f.place("F%d" % (400 + ch), P.PTC("110/16X"), {"1": rail, "2": "VS%d" % ch})
        f.place("J%d" % (400 + ch), P.CONN("SM03B-GHS-TB", 3), {"1": "SIG%d" % ch, "2": "VS%d" % ch, "3": "GND"})
        if ch in (4, 8):
            f.newline()
    f.heading("Signal ESD and rail TVS")
    for i, base in enumerate((1, 5)):
        f.place("U%d" % (401 + i), P.TPD4E05U06(), {"1": "SIG%d" % base, "2": "SIG%d" % (base + 1), "4": "SIG%d" % (base + 2),
                                                    "5": "SIG%d" % (base + 3), "3": "GND", "8": "GND",
                                                    "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
    f.place("D401", P.TVS("SMF9.0A"), {"1": "SERVO_A", "2": "GND"})
    f.place("D402", P.TVS("SMF9.0A"), {"1": "SERVO_B", "2": "GND"})
    f.newline()
    f.notes(
        "DESIGN NOTES\n"
        "- Each V+ pin through Bourns MF-MSMF110/16X-2 (1.1 A hold, 2.2 A trip, 16 V; plain MF-MSMF110 is only 6 V).\n"
        "- 220R series on every PWM signal; TPD4E05U06 (IEC 61000-4-2 +-12 kV contact) on every SIG pin.\n"
        "- V+ pins: protected by the rail TVS SMF9.0A (Vrwm 9 V, 6 V rail option OK) behind the low-ohm PTC.\n"
        "  GND pins are the reference (no TVS). Place D401/D402 at the connector row.\n"
        "- With the HV option (VBAT on SERVO_B) replace D402 with SMF15A.\n"
        "- Teensy 4.1 PWM outputs are 3.3 V; most servos accept 3.3 V logic.")
    return s


# ------------------------------------------------------------------ sheet 5
def can_expansion():
    s = Sheet("can_expansion", "CAN bus port and mission-board expansion port", page=6,
              comments=(BOARD, "Sheet 5/6: can_expansion"))
    f = Flow(s, 20, 25, 570 if s.paper == "A2" else 400)
    f.heading("CAN FD transceiver (TCAN1044AV, VCC 5 V, VIO 3.3 V)")
    f.place("U501", P.TCAN1044AV(), {"1": "^CAN_TX", "4": "^CAN_RX", "8": "CAN_STB", "7": "CANH", "6": "CANL",
                                      "3": "+5V_LOGIC", "5": "+3V3_EXP", "2": "GND"})
    f.place("C501", P.C("100n"), {"1": "+5V_LOGIC", "2": "GND"})
    f.place("C502", P.C("100n"), {"1": "+3V3_EXP", "2": "GND"})
    f.place("R501", P.R("10k"), {"1": "CAN_STB", "2": "GND"})
    f.place("JP501", P.SJ(), {"1": "CANH", "2": "TERM_H"})
    f.place("R502", P.R("60.4"), {"1": "TERM_H", "2": "TERM_MID"})
    f.place("R503", P.R("60.4"), {"1": "TERM_MID", "2": "TERM_L"})
    f.place("JP502", P.SJ(), {"1": "TERM_L", "2": "CANL"})
    f.place("C503", P.C("4n7"), {"1": "TERM_MID", "2": "GND"})
    f.newline()
    f.heading("CAN connector (JST GH 4p: CANH, CANL, GND, +5V)")
    f.place("J501", P.CONN("SM04B-GHS-TB", 4), {"1": "CANH", "2": "CANL", "3": "GND", "4": "CAN_5V_F"})
    f.place("U502", P.ESD2CAN24(), {"1": "CANH", "2": "CANL", "3": "GND"})
    f.place("F501", P.PTC("050/16X"), {"1": "+5V_LOGIC", "2": "CAN_5V_F"})
    f.place("D501", P.TVS("SMF5.0A"), {"1": "CAN_5V_F", "2": "GND"})
    f.newline()
    f.heading("Expansion port (JST GH 14p) - platform standard for mission boards")
    f.place("J502", P.CONN("SM14B-GHS-TB", 14), {"1": "EXP_VBAT_F", "2": "EXP_5V_F", "3": "EXP_3V3_F", "4": "GND",
                                                  "5": "^I2C_SDA", "6": "^I2C_SCL", "7": "EXP_TX_C", "8": "EXP_RX_C",
                                                  "9": "EXP_INT_C", "10": "GND", "11": "EXP_SCK_C", "12": "EXP_MOSI_C",
                                                  "13": "EXP_MISO_C", "14": "EXP_CS_C"})
    f.place("F502", P.PTC("110/24X"), {"1": "VBAT_PROT", "2": "EXP_VBAT_F"})
    f.place("D502", P.TVS("SMF15A"), {"1": "EXP_VBAT_F", "2": "GND"})
    f.place("F503", P.PTC("050/16X"), {"1": "+5V_LOGIC", "2": "EXP_5V_F"})
    f.place("D503", P.TVS("SMF5.0A"), {"1": "EXP_5V_F", "2": "GND"})
    f.place("F504", P.PTC("050/16X"), {"1": "+3V3_EXP", "2": "EXP_3V3_F"})
    f.place("D504", P.TPD1E10B06(), {"1": "EXP_3V3_F", "2": "GND"})
    f.newline()
    f.place("R504", P.R("100"), {"1": "^UART_TX", "2": "EXP_TX_C"})
    f.place("R505", P.R("100"), {"1": "EXP_RX_C", "2": "^UART_RX"}, dnp=True)
    f.place("R506", P.R("100"), {"1": "EXP_INT_C", "2": "^EXP_INT"})
    f.place("R507", P.R("100"), {"1": "^EXP_SPI_SCK", "2": "EXP_SCK_C"})
    f.place("R508", P.R("100"), {"1": "^EXP_SPI_MOSI", "2": "EXP_MOSI_C"})
    f.place("R509", P.R("100"), {"1": "EXP_MISO_C", "2": "^EXP_SPI_MISO"})
    f.place("R510", P.R("100"), {"1": "^EXP_SPI_CS", "2": "EXP_CS_C"})
    f.place("R511", P.R("10k"), {"1": "+3V3_EXP", "2": "^EXP_INT"})
    f.place("R512", P.R("4.7k"), {"1": "+3V3_EXP", "2": "^I2C_SDA"}, dnp=True)
    f.place("R513", P.R("4.7k"), {"1": "+3V3_EXP", "2": "^I2C_SCL"}, dnp=True)
    f.newline()
    f.place("U503", P.TPD4E05U06(), {"1": "^I2C_SDA", "2": "^I2C_SCL", "4": "EXP_TX_C", "5": "EXP_RX_C", "3": "GND", "8": "GND",
                                      "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
    f.place("U504", P.TPD4E05U06(), {"1": "EXP_INT_C", "2": "EXP_SCK_C", "4": "EXP_MOSI_C", "5": "EXP_MISO_C", "3": "GND",
                                      "8": "GND", "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
    f.place("D505", P.TPD1E10B06(), {"1": "EXP_CS_C", "2": "GND"})
    f.newline()
    f.notes(
        "DESIGN NOTES\n"
        "- TCAN1044AVDRQ1: the only SOIC-8 variant with VIO is the -Q1 (automotive) part; no industrial SOIC TCAN1044AV exists.\n"
        "  STB pulled low (10k) = normal mode. TXD/STB have internal pull-ups (recessive / standby when floating).\n"
        "- Split termination 2x 60.4R + 4.7 nF, enabled by bridging BOTH JP501 and JP502 (board at bus end only).\n"
        "- ESD2CAN24DBZRQ1 (+-24 V working, +-30 kV contact) on CANH/CANL. CAN +5V through 0.5 A PTC + SMF5.0A.\n"
        "- Expansion connector: SM14B-GHS-TB (14 pins) instead of SM12B: the required list is 14 signals\n"
        "  (VBAT, +5V, +3V3, 2x GND, SDA, SCL, TX, RX, SCK, MOSI, MISO, CS, INT).\n"
        "- EXP VBAT via MF-MSMF110/24X-2 (24 V): MF-MSMF110/16X is only 16 V, below the 17 V VBAT rating rule.\n"
        "  Its I_max is 20 A; the battery eFuse limits fault current to ~5.5 A (fast trip 11 A).\n"
        "- 100R series on UART/SPI/INT, I2C direct. I2C pull-ups R512/R513 DNP (core board provides them).\n"
        "- UART_TX/UART_RX are shared with the pad umbilical (power_input). R505 (expansion RX) DNP by default to avoid two\n"
        "  drivers on UART_RX; fit R505 and remove R111 to give the UART to a mission board.\n"
        "- EXP_INT: open-drain / active-low recommended for mission boards, 10k pull-up R511.")
    return s


# ------------------------------------------------------------------ sheet 6
from stack_pinout import J601, J602


def stack_interface():
    s = Sheet("stack_interface", "Stack interface to core board, test points, rail LEDs", page=7,
              comments=(BOARD, "Sheet 6/6: stack_interface"))
    f = Flow(s, 20, 25, 570 if s.paper == "A2" else 400)
    f.heading("Stack connectors to core board (2x JST GH 15p top-entry)")

    def net(n):
        return n if n in sch.POWER else "^" + n
    f.place("J601", P.CONN("BM15B-GHS-TBT", 15), {str(i + 1): net(n) for i, n in enumerate(J601)})
    f.place("J602", P.CONN("BM15B-GHS-TBT", 15), {str(i + 1): net(n) for i, n in enumerate(J602)})
    tbl = "PINOUT  (pin: J601 | J602)\n" + "\n".join("%2d: %-12s | %s" % (i + 1, a, b) for i, (a, b) in enumerate(zip(J601, J602)))
    f.text(tbl, width=70)
    f.newline()
    f.heading("Test points (every rail + I2C)")
    tps = [("TP601", "VBAT_PROT"), ("TP602", "+5V_LOGIC"), ("TP603", "+3V3_EXP"), ("TP604", "SERVO_A"),
           ("TP605", "SERVO_B"), ("TP606", "GND"), ("TP607", "GND"), ("TP608", "^I2C_SDA"), ("TP609", "^I2C_SCL")]
    for ref, n in tps:
        f.place(ref, P.TP(), {"1": n}, value=n.lstrip("^"))
    f.newline()
    f.heading("Rail indicator LEDs (0603)")
    for ref, rref, rail, rv in (("D601", "R601", "VBAT_PROT", "10k"), ("D602", "R602", "SERVO_A", "2.7k"),
                                ("D603", "R603", "SERVO_B", "2.7k")):
        f.place(rref, P.R(rv), {"1": rail, "2": "LED_" + rail})
        f.place(ref, P.LED(), {"2": "LED_" + rail, "1": "GND"})
    f.newline()
    f.notes(
        "DESIGN NOTES\n"
        "- 30 stack pins for 32 requested signals: GND reduced to 3 pins and PG_A/PG_B merged into PG_SERVO;\n"
        "  umbilical UART shares UART_TX/RX with the expansion port. GND pins separate the SPI group.\n"
        "- All stack signals are 3.3 V logic (Teensy 4.1 is NOT 5 V tolerant). +5V_LOGIC 2 pins (JST GH 1 A/pin).\n"
        "- LED currents: VBAT 10k -> ~1 mA at 12.6 V; servo rails 2.7k -> ~1.1 mA at 5 V.")
    return s


SHEETS = [power_input, logic_power, servo_power, servo_outputs, can_expansion, stack_interface]


# ------------------------------------------------------------------ root
def root(children):
    r = Sheet("power_io", BOARD.replace(", 2026-12-06", ""), paper="A3", page=1,
              comments=("Root sheet", "3-board stack (RF / Core / Power-IO), Ø70 mm, 3-inch airframe"))
    r.uuid = sch.Q(ROOT_UUID)
    r.inst_path = "/" + ROOT_UUID
    y = 30
    for row in (children[:3], children[3:]):
        hmax = 0
        for col, c in enumerate(row):
            pins = sorted(c.hlabels)
            h = r.sheet_block(c, 55 + col * 125, y, 50, [(p, "passive") for p in pins], [], c.page)
            hmax = max(hmax, h)
        y += hmax + 22
    # power flags for global rails driven only through passives
    for i in range(4):
        r.place("H%d" % (i + 1), P.HOLE(), 250 + 20 * i, 235, {})
    r.textbox(
        "BOARD NOTES - RocketX Avionics Power/IO board rev A\n"
        "- Outline: round, Ø70 mm (3-board stack in 3-inch / 76 mm ID non-conductive airframe)\n"
        "- Stack-up: 4 layers, 2 oz copper (outer), GND plane on L2\n"
        "- Mounting: 4x M2.5 holes (H1-H4, NPTH 2.7 mm) on Ø60 mm bolt circle, 90° spacing\n"
        "- Input: 2S-3S LiPo 6.0-12.6 V (XT30) and pad/umbilical supply (JST GH 6p), eFuse ORed\n"
        "\n"
        "RAILS\n"
        "  VBAT_PROT  6.0-12.6 V  eFuse ORed battery (5.5 A) / pad (2 A), UV 5.6 V, OV 14.4 V\n"
        "  +5V_LOGIC  5.0 V 1 A   TPS62163 -> core stack, CAN, expansion\n"
        "  +3V3_EXP   3.3 V 0.5 A TLV75533 -> expansion port + local 3.3 V logic\n"
        "  SERVO_A    5.0 V (6.0 V opt) 3 A TPS62130 -> CH1-4, enable = SERVO_EN_A AND ARM\n"
        "  SERVO_B    5.0 V (6.0 V opt) 3 A TPS62130 -> CH5-8, enable = SERVO_EN_B AND ARM (DNP HV option: VBAT)\n"
        "\n"
        "PROTECTION: every external connector: PTC on power pins (battery/pad: eFuse), TVS/ESD on every\n"
        "non-GND pin (>= +-8 kV contact), series R on signals. Parts on VBAT nets rated >= 17 V.\n"
        "Sheet pins on this page connect by label name; global rails use power symbols.",
        20, 205, 205, 72)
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
