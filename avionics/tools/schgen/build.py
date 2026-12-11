"""RocketX Avionics Power/IO board, rev B - schematic generator.
Run: python build.py [sheet ...]   (no args = all sheets). Writes avionics/power_io/*.kicad_sch."""
import os
import sys
import sch
import symgen
import fpgen
from sch import Sheet, Flow
from wired import W
import parts as P

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "power_io"))
PROJECT = "power_io"
sch.PROJECT = PROJECT
ROOT_UUID = str(sch.uid("root"))
sch.ROOT_UUID = ROOT_UUID
DATE = "2026-12-06"
BOARD = "RocketX Avionics - Power/IO board, rev B, 2026-12-11"


from libdefs import custom_symbols


# ------------------------------------------------------------------ sheet 1
def efuse(w, R, x0, ins, refs, vin, out_x_extra, rails):
    """TPS25947 eFuse block on a horizontal input rail at y=R, wired: input caps/TVS hang from the rail,
    UVLO/OVLO divider as a vertical stack to the left of the IC, DVDT/ITIMER/ILM parts below their pins.
    ins: list of (ref, part, kw) hanging from the rail between x0 and the divider (10.16 mm pitch).
    refs: dict u, rtop, rmid, rbot, rilm, citmr, cdvdt. Returns (U OUT stub end, last x)."""
    x = x0
    for ref, part, kw in ins:
        w.v(ref, part, x, R, vin, "GND", **kw)
        x += 12.7
    xd = x + 5.08                                   # divider column
    XU = xd + 33.02
    xin = XU - 19.05
    three = refs.get("rbot") is not None            # 3-resistor UV/OV divider, else 2-resistor UV + OVLO to GND
    w.v(refs["rtop"][0], refs["rtop"][1], xd, R, vin, refs["en"], label_side="left")
    w.v(refs["rmid"][0], refs["rmid"][1], xd, R + 15.24, refs["en"], refs["ov"] if three else "GND",
        label_side="left")
    if three:
        w.v(refs["rbot"][0], refs["rbot"][1], xd, R + 30.48, refs["ov"], "GND", label_side="left")
    w.part(refs["u"], refs["upart"], XU, R + 7.62,
           {"5": vin, "6": refs["out"], "1": refs["en"], "2": refs["ov"] if three else "~GND", "4": "NC", "3": "NC",
            "7": refs["dvdt"], "10": refs["itmr"], "9": refs["ilm"], "8": "GND"})
    w.path((xd, R + 15.24), (xd + 5.08, R + 15.24), (xd + 5.08, R + 5.08), (xin, R + 5.08))     # EN/UVLO
    if three:
        w.path((xd, R + 30.48), (xd + 7.62, R + 30.48), (xd + 7.62, R + 7.62), (xin, R + 7.62))  # OVLO
    else:
        w.path((xin, R + 7.62), (xin - 2.54, R + 7.62), (xin - 2.54, R + 12.7))                  # OVLO = GND (on)
        w.gnd(xin - 2.54, R + 12.7, text=False)
    J = R + 31.75                                   # jog row under the IC
    yb = R + 24.13                                  # bottom pin stub ends
    w.path((XU - 7.62, yb), (XU - 7.62, J), (XU - 15.24, J))                                    # DVDT
    w.v(refs["cdvdt"][0], refs["cdvdt"][1], XU - 15.24, J, refs["dvdt"], "GND")
    w.path((XU - 2.54, yb), (XU - 2.54, J))                                                     # ITIMER
    w.v(refs["citmr"][0], refs["citmr"][1], XU - 2.54, J, refs["itmr"], "GND")
    w.path((XU + 2.54, yb), (XU + 2.54, J), (XU + 15.24, J))                                    # ILM
    w.v(refs["rilm"][0], refs["rilm"][1], XU + 15.24, J, refs["ilm"], "GND")
    return (XU + 19.05, R), xin


def power_input():
    s = Sheet("power_input", "Power input: battery + pad eFuses, ORing, INA237, VBAT_SENSE", page=2,
              comments=(BOARD, "Sheet 1/6: power_input"))
    w = W(s)
    f = Flow(s, 20, 25, 400)
    # ---------------- battery: XT30 -> TVS -> caps -> eFuse U101 -> shunt R101 -> VBAT_PROT, INA237 on the shunt
    f.heading("Battery input (XT30) - TVS - eFuse U101 (I_LIM 5.5 A) - shunt R101 - VBAT_PROT, INA237 monitor (0x40)")
    R = 83.82
    j = w.part("J101", P.XT30(), 30.48, R + 2.54, {"1": "~GND", "2": "VBAT_IN"}, rot=180)
    w.path(j["1"], (40.64, R + 2.54), (40.64, R + 5.08))
    w.gnd(40.64, R + 5.08)
    w.path(j["2"], (45.72, R))
    out, xin = efuse(w, R, 45.72,
                     [("D101", P.TVS("SMF15CA"), {"rot": 270}), ("C101", P.C("1u25"), {}), ("C102", P.C("1u25"), {})],
                     {"u": "U101", "upart": P.TPS25947(), "rtop": ("R102", P.R("1.5M")), "rmid": ("R103", P.R("255k")),
                      "rbot": ("R104", P.R("160k")), "rilm": ("R105", P.R("604")), "citmr": ("C103", P.C("2n2")),
                      "cdvdt": ("C104", P.C("1nb")), "en": "BAT_EN", "ov": "BAT_OV", "dvdt": "BAT_DVDT",
                      "itmr": "BAT_ITMR", "ilm": "BAT_ILM", "out": "VBAT_EFUSE"}, "VBAT_IN", 0, None)
    w.path((45.72, R), (xin, R))
    w.label("VBAT_IN", 46.99, R)
    xa, xs0 = out[0] + 15.24, out[0] + 17.78          # Kelvin node (eFuse side), shunt left end
    rl, rr = w.h("R101", P.SHUNT(), xs0, R, "VBAT_EFUSE", "~VBAT_PROT")
    xb = rr[0] + 3.81                                 # Kelvin node (VBAT_PROT side)
    w.path(out, rl)
    w.label("VBAT_EFUSE", out[0] + 1.27, R)
    # bulk caps on VBAT_PROT, rail symbol (up) at the right end
    xc1, xc2, xp = xb + 7.62, xb + 17.78, xb + 35.56
    w.path(rr, (xp, R))
    w.v("C108", P.C("10u25"), xc1, R, "~VBAT_PROT", "GND")
    w.v("C109", P.C("10u25"), xc2, R, "~VBAT_PROT", "GND")
    w.pwr("VBAT_PROT", xp, R)
    # INA237 above the rail: Vbus/Vin+ from the eFuse-side node, Vin- from the VBAT_PROT-side node
    XI = xb + 25.4
    YI = R - 25.4
    e = w.part("U103", P.INA228(), XI, YI, {"10": "VBAT_EFUSE", "9": "~VBAT_PROT", "8": "VBAT_EFUSE", "6": "~+3V3_EXP",
                                             "7": "GND", "1": "~GND", "2": "~GND", "4": "^I2C_SDA", "5": "^I2C_SCL",
                                             "3": "~^INA_ALERT"})
    w.path((xa, R), (xa, e["8"][1]), e["8"])
    w.path((xa, e["10"][1]), e["10"])
    w.path((xb, R), (xb, e["9"][1]), e["9"])
    s.move_field("U103", "Reference", XI - 8.13, YI - 11.18, "left")
    s.move_field("U103", "Value", XI + 2.54, YI + 13.97, "left")
    # VS: rail up, decoupling cap upright beside the pin, GND down
    vs = e["6"]
    yr = vs[1] - 11.43
    w.path(vs, (vs[0], yr), (vs[0] + 6.35, yr))
    w.pwr("+3V3_EXP", vs[0], yr)
    c = w.part("C111", P.C("100nb"), vs[0] + 6.35, yr + 6.35, {"1": "~+3V3_EXP", "2": "~GND"}, stub=1.27)
    w.gnd(*c["2"], text=False)
    s.move_field("C111", "Reference", vs[0] + 8.89, yr + 5.08, "left")
    s.move_field("C111", "Value", vs[0] + 8.89, yr + 7.62, "left")
    # A1/A0 to GND (address 0x40)
    a1, a0 = e["1"], e["2"]
    w.path(a1, (a1[0] + 2.54, a1[1]), (a0[0] + 2.54, a0[1]), a0)
    w.gnd(a0[0] + 2.54, a0[1], text=False)
    # ALERT: pull-up to +3V3_EXP, then to the stack
    al = e["3"]
    xn = al[0] + 17.78
    w.path(al, (xn, al[1]), (xn + 2.54, al[1]))
    w.pullup("R115", P.RB("10k"), xn, al[1], "+3V3_EXP", "~^INA_ALERT")
    w.hlabel("INA_ALERT", xn + 2.54, al[1])
    # ---------------- VBAT_SENSE divider + RC filter (to the right of the INA237)
    xv, yv = XI + 60.96, YI - 22.86
    s.text("VBAT_SENSE (VBAT_PROT / 5.52, 3.08 V at 17 V) + RC filter", xv - 7.62, yv - 12.7, 1.524, True)
    w.v("R112", P.R("100k"), xv, yv, "VBAT_PROT", "VSNS_DIV")
    w.v("R113", P.R("22.1k"), xv, yv + 15.24, "VSNS_DIV", "GND")
    rl2, rr2 = w.h("R114", P.RB("1k"), xv + 2.54, yv + 15.24, "VSNS_DIV", "~^VBAT_SENSE")
    w.path((xv, yv + 15.24), rl2)
    w.path(rr2, (rr2[0] + 7.62, yv + 15.24))
    w.v("C110", P.C("100nb"), rr2[0] + 2.54, yv + 15.24, "~^VBAT_SENSE", "GND")
    w.hlabel("VBAT_SENSE", rr2[0] + 7.62, yv + 15.24, "passive")
    # ---------------- pad / umbilical input
    y0 = R + 60.96
    s.text("Pad / umbilical input (JST GH 6p) - TVS - eFuse U102 (I_LIM 2.0 A) - VBAT_PROT; UART with ESD + 100R",
           20, y0, 2.0, True)
    R2 = y0 + 17.78
    jp = w.part("J102", P.CONN("BM06B-GHS-TBT", 6), 30.48, R2 + 5.08,
                {"1": "PAD_V_IN", "2": "PAD_V_IN", "3": "~GND", "4": "~GND", "5": "UMB_TX_C", "6": "UMB_RX_C"},
                mirror="y")
    s.move_field("J102", "Reference", 33.02, R2 - 3.81, "right")
    s.move_field("J102", "Value", 33.02, R2 + 16.51, "right")
    w.path(jp["2"], jp["1"], (55.88, R2))
    w.path(jp["4"], jp["3"], (40.64, jp["3"][1]))
    w.gnd(40.64, jp["3"][1], text=False)
    out2, xin2 = efuse(w, R2, 58.42,
                       [("D102", P.TVS("SMF15CA"), {"rot": 270}), ("C105", P.C("1u25"), {})],
                       {"u": "U102", "upart": P.TPS25947(), "rtop": ("R106", P.R("1.5M")), "rmid": ("R107", P.R("255k")),
                        "rbot": ("R108", P.R("160k")), "rilm": ("R109", P.R("1.65k")), "citmr": ("C106", P.C("2n2")),
                        "cdvdt": ("C107", P.C("1nb")), "en": "PAD_EN", "ov": "PAD_OV", "dvdt": "PAD_DVDT",
                        "itmr": "PAD_ITMR", "ilm": "PAD_ILM", "out": "~VBAT_PROT"}, "PAD_V_IN", 0, None)
    w.path((55.88, R2), (xin2, R2))
    w.label("PAD_V_IN", 44.45, R2)
    w.path(out2, (out2[0] + 5.08, R2))
    w.pwr("VBAT_PROT", out2[0] + 5.08, R2)
    # UART: lanes drop below the eFuse block into the ESD array (connector side), 100R series to the stack
    yT = R2 + 71.12
    yR, YU, XE = yT + 5.08, yT + 2.54, 78.74
    w.path(jp["5"], (48.26, jp["5"][1]), (48.26, yT))
    w.path(jp["6"], (45.72, jp["6"][1]), (45.72, yR))
    ue = w.part("U104", P.TPD4E05U06(), XE, YU,
                {"1": "UMB_TX_C", "2": "UMB_RX_C", "4": "NC", "5": "NC", "3": "~GND", "8": "~GND",
                 "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
    s.move_field("U104", "Reference", XE + 15.24, YU + 12.7, "left")
    s.move_field("U104", "Value", XE + 15.24, YU + 15.24, "left")
    w.path((48.26, yT), ue["1"])
    w.path((45.72, yR), ue["2"])
    w.gnd(*ue["3"])
    yt2, yr2 = YU - 17.78, YU + 24.13
    t1, t2 = w.h("R110", P.RB("100"), XE + 2.54, yt2, "UMB_TX_C", "~^UART_TX", rot=270)
    r1, r2 = w.h("R111", P.RB("100"), XE + 5.08, yr2, "UMB_RX_C", "~^UART_RX")
    w.path((53.34, yT), (53.34, yt2), t1)
    w.path((50.8, yR), (50.8, yr2), r1)
    w.hlabel("UART_TX", t2[0], yt2)
    w.hlabel("UART_RX", r2[0], yr2)
    # ---------------- PWR_FLAGs
    yf = 241.3
    s.text("Power flags", 180.34, yf - 7.62, 1.27)
    for i, n in enumerate(("VBAT_IN", "VBAT_EFUSE", "VBAT_PROT", "GND", "PAD_V_IN")):
        s.pwr_flag(n, 190.5 + 30.48 * i, yf, gap=12.7)
    f.rows += [(25, R + 53, 300), (y0, yR + 40, 170), (yf - 10, yf + 5, 320)]
    f.y = yR + 42
    f.notes(
        "DESIGN NOTES\n"
        "- U101/U102 = TPS259470ARPWR (auto-retry 110 ms, adjustable OVLO, active current limit, FLT/AUXOFF).\n"
        "  Active ORing per TPS25947 datasheet Fig. 8-7: OUT pins tied to VBAT_PROT, each device blocks reverse current\n"
        "  (FET off at VIN-VOUT = -29 mV). The higher input supplies the board; equal inputs share.\n"
        "- I_LIM: R_ILM = 3334 / I_LIM -> 604R = 5.52 A (battery), 1.65k = 2.02 A (pad). Fast trip 2x I_LIM.\n"
        "- UVLO/OVLO divider (U101: R102/R103/R104, U102: R106/R107/R108) = 1.50M / 255k / 160k (1915k), top at the eFuse IN node.\n"
        "  TPS25947 thresholds min/typ/max: V_UVLO(R) 1.183/1.20/1.223 V, V_UVLO(F) 1.076/1.09/1.116 V (hysteresis ~110 mV);\n"
        "  V_OV(R) 1.183/1.20/1.223 V, V_OV(F) 1.076/1.09/1.116 V.\n"
        "  Turn-on   V_IN = V_UVLO(R) x 1915/415 = 5.46/5.54/5.64 V    turn-off  V_IN = V_UVLO(F) x 1915/415 = 4.97/5.03/5.15 V\n"
        "  OV off    V_IN = V_OV(R) x 1915/160   = 14.16/14.36/14.64 V  OV back on V_IN = V_OV(F) x 1915/160 = 12.88/13.05/13.36 V\n"
        "  (+-1 % resistors add ~+-1 %; pin leakage +-0.1 uA x 325k = +-33 mV at the pin, ~+-2.7 %).\n"
        "  Divider current 6.6 uA at 12.6 V (> 20x the 0.1 uA pin leakage); it sits before the eFuse, so it is always on.\n"
        "  2S min 6.0 V ... 3S max 12.6 V operate; a 4S pack (16.8 V) is locked out. Downstream bucks 17 V rec. / 20 V abs max.\n"
        "  The UVLO only qualifies the supply; deep-discharge protection of the pack is a firmware job (INA237 bus voltage).\n"
        "- REVERSE BATTERY (-12.6 V at the XT30): D101/D102 SMF15CA bidirectional (Vrwm 15 V) do not conduct in reverse.\n"
        "  TPS25947 IN rated down to max(-15 V, V_OUT - 21 V): OK on its own. If the pad supply holds VBAT_PROT at ~12 V the\n"
        "  limit is ~-9 V, so a reversed battery WITH the pad supply connected exceeds the rating (never do both).\n"
        "  EN/UVLO + OVLO: datasheet asks < 10 uA pin current in reverse polarity: (12.6 - 0.6 V)/1.50M - 0.6 V/160k = ~4 uA -> OK\n"
        "  (top resistor >= 350k as recommended). INA237 sits after U101 (IN+ and VBUS on VBAT_EFUSE, IN- on VBAT_PROT), so it\n"
        "  never sees the reversed input (abs max -0.3 V on IN+/IN-/VBUS).\n"
        "- ITIMER 2.2 nF -> ~1.8 ms overcurrent blanking. DVDT 1 nF -> 2 V/ms output slew (~120 mA inrush into ~60 uF).\n"
        "- FLT and AUXOFF open-drain outputs unused (no stack pins left) -> no connect.\n"
        "- Shunt R101 after the battery eFuse, before the OR node (U101 OUT -> R101 -> VBAT_PROT): INA237 measures battery-only\n"
        "  current/charge; VBUS = VBAT_EFUSE (battery minus eFuse drop; reads 0 V while U101 is off). Reverse-current blocking is\n"
        "  unaffected: each TPS25947 compares its own IN and OUT pins; the 10 mOhm adds only 55 mV at 5.5 A, so the battery must be\n"
        "  ~55 mV above the pad supply to take the full load. Route IN+/IN- as a Kelvin pair from the shunt pads.\n"
        "  Shunt 10 mOhm: 0.30 W at 5.5 A (WSLP1206 rated 1 W).\n"
        "- UMB UART shares the stack UART_TX/UART_RX with the expansion port (no free stack pins);\n"
        "  expansion RX series resistor R505 is DNP by default (see can_expansion).\n"
        "- XT30UPB-M (vertical THT, faces aft from the bottom side): KiCad footprint marks pad 1 '-' / pad 2 '+' -> verify on part.")
    # ---------------- Ben's block layout
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((255, 30, 300, 70, 53.34, 24.13),          # VBAT_SENSE
           (185, 236, 330, 250, 73.66, -2.54))        # power flags into the notes box
    s.box(15.24, 15.24, 246.38, 139.7, "Protected Battery Input with current / voltage measurement")
    s.box(251.46, 15.24, 403.86, 139.7, "Additional independent voltage measurement")
    s.box(15.24, 142.24, 246.38, 281.94, "External Power + UART")
    s.notes_box(251.46, 142.24, 403.86, 248.92, "Design notes + Power flags")
    return s


# ------------------------------------------------------------------ sheet 2
def logic_power():
    s = Sheet("logic_power", "Power distribution: +5V_LOGIC, +3V3_EXP, servo rail eFuses",
              page=3,
              comments=(BOARD, "Sheet 2/6: logic_power"))
    w = W(s)
    f = Flow(s, 20, 25, 400)
    f.heading("+5V_LOGIC 1 A buck (TPS62163, fixed 5.0 V, 2.5 MHz)")
    R = 50.8
    XU = 81.28                                       # U201: VIN pin on the rail y = R
    YU = R + 7.62
    e = w.part("U201", P.TPS62163(), XU, YU, {"2": "VBAT_PROT", "3": "VBAT_PROT", "1": "~GND", "4": "~GND", "9": "~GND",
                                               "5": "~GND", "6": "+5V_LOGIC", "7": "SW_5V", "8": "NC"})
    w.pwr("VBAT_PROT", 30.48, R)
    w.path((30.48, R), e["2"])
    w.path(e["3"], (e["3"][0] - 2.54, e["3"][1]), (e["3"][0] - 2.54, R))           # EN tied to VIN
    w.caps(43.18, R, [("C201", P.C("10u25")), ("C202", P.C("100n"))], "VBAT_PROT")
    yb = e["1"][1]
    w.path(e["9"], e["4"])                                                          # PAD/PGND/AGND -> one GND
    w.gnd(*e["1"])
    fb = e["5"]
    w.path(fb, (fb[0] + 2.54, fb[1]), (fb[0] + 2.54, fb[1] + 5.08))                 # FB to GND (fixed version)
    w.gnd(fb[0] + 2.54, fb[1] + 5.08)
    l1, l2 = w.h("L201", P.INDUCTOR("5V"), e["7"][0] + 2.54, R, "SW_5V", "+5V_LOGIC", fields="above")
    w.path(e["7"], l1)
    xo = l2[0] + 5.08
    w.path(l2, (xo + 25.4, R))
    w.path(e["6"], (xo, e["6"][1]), (xo, R))                                        # VOS sensed at the output
    w.caps(xo + 7.62, R, [("C203", P.C("22u25b")), ("C204", P.C("22u25b"))], "+5V_LOGIC")
    w.pwr("+5V_LOGIC", xo + 25.4, R)
    s.pwr_flag("+5V_LOGIC", xo + 40.64, R, gap=12.7)
    # ---------------- LDO
    y0 = R + 45.72
    s.text("+3V3_EXP 500 mA LDO (TLV75533) - expansion port 3V3 and local 3.3 V logic", 20, y0, 2.0, True)
    R2 = y0 + 22.86
    XL = 71.12
    e = w.part("U202", P.TLV75533(), XL, R2 + 2.54, {"1": "+5V_LOGIC", "3": "+5V_LOGIC", "2": "GND", "4": "NC",
                                                     "5": "+3V3_EXP"})
    w.pwr("+5V_LOGIC", 30.48, R2)
    w.path((30.48, R2), e["1"])
    w.path(e["3"], (e["3"][0] - 2.54, e["3"][1]), (e["3"][0] - 2.54, R2))
    w.caps(43.18, R2, [("C205", P.C("1u25b"))], "+5V_LOGIC")
    xo = e["5"][0]
    w.path(e["5"], (xo + 30.48, R2))
    w.caps(xo + 7.62, R2, [("C206", P.C("1u25b")), ("C207", P.C("100nb"))], "+3V3_EXP")
    w.pwr("+3V3_EXP", xo + 30.48, R2)
    f.rows += [(25, R2 + 25, 200)]
    f.y = R2 + 30
    f.notes(
        "DESIGN NOTES\n"
        "- TPS62163: fixed 5.0 V; FB tied to AGND (datasheet recommendation for fixed versions), VOS sensed at C203.\n"
        "  EN tied to VIN (EN rated to VIN). PG unused -> no connect (allowed floating per datasheet).\n"
        "  L201 2.2 uH XFL4020-222MEC (Isat 3.1 A @10% drop >= 1.5 A requirement), COUT 2x 22 uF 16 V (datasheet: 2.2 uH / 22 uF).\n"
        "  Exposed pad (pin 9) to AGND/GND plane.\n"
        "- TLV75533: VIN 1.45-5.5 V, CIN >= 1 uF, COUT 1 uF (>= 0.47 uF effective). +3V3_EXP also powers on-board 3.3 V\n"
        "  logic (INA237, 74LVC2G08, TCAN1044 VIO, pull-ups, arming loop). Expansion port gets it through PTC F504.\n"
        "- Budget: +5V_LOGIC 1 A = core stack (2 pins) + CAN 5 V (0.5 A PTC) + EXP 5 V (0.5 A PTC) + LDO.\n"
        "- Servo rail eFuses U203 (rail A) / U204 (rail B), TPS259470ARPWR, auto-retry: VBAT_PROT -> VBAT_SERVO_A / _B, each\n"
        "  feeds only its own TPS62130. Logic (+5V_LOGIC buck, expansion VBAT) stays on VBAT_PROT, so a servo stall or a\n"
        "  servo-side short trips only that rail's eFuse, never the battery eFuse U101: the flight computer and the other\n"
        "  servo rail keep running, the tripped rail retries after 110 ms (fins on rail A cannot take down the ejector on B).\n"
        "  I_LIM rail A (4 fins): R203 1.65k -> 3334/1650 = 2.02 A. Rail B (ejector, 1 SG90): R206 3.3k -> 1.01 A (fast trip 2x).\n"
        "  Budget, worst case (TI I_LIM tolerance 10 percent: rail A max 2.20 A, rail B max 1.15 A, battery eFuse min ~5.0 A) on 3S:\n"
        "  2.20 + 1.15 + logic ~0.5 + expansion VBAT PTC 0.5 A hold (F502) = 4.35 A < ~5.0 A (nominal 2.02 + 1.01 + 1.2 from 2S\n"
        "  + 0.5 = 4.73 A < 5.52 A). The eFuses regulate at I_LIM (active current limit), so a rail limits before the battery.\n"
        "  4x SG90 stalled = ~1.7 A from 3S (2S: up to 2.5 A, the rail then limits and retries). Servo flights on 3S only.\n"
        "  EN/UVLO 100k / 22.1k: on at V_IN = 1.20 x 122.1/22.1 = 6.63 V, off at 1.09 x 5.525 = 6.02 V (the servos drop out\n"
        "  before the 5.03 V logic cut-off on a flat 2S pack). EN pin max 6.5 V: 14.4 V in -> 2.6 V. OVLO tied to GND (the\n"
        "  upstream eFuses already lock out over-voltage). ITIMER 2.2 nF ~1.8 ms, DVDT 1 nF -> 2 V/ms into ~20 uF.\n"
        "  On pad power alone the 2 A pad eFuse U102 (weakest link) still feeds both domains: bench servo tests on the battery.")
    # ---------------- Ben's block layout
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((150, 45, 175, 56, 74.93, 170.18),         # +5V_LOGIC power flag into the notes box
           (15, 20, 149.9, 140, 63.5, 0))             # both converters
    # ---------------- servo rail eFuses U203 / U204: VBAT_PROT -> VBAT_SERVO_A / _B (final coordinates, right column)
    for X, R, u, rs, cs in (("A", 30.48, "U203", ("R201", "R202", "R203"), ("C208", "C209", "C210")),
                            ("B", 101.6, "U204", ("R204", "R205", "R206"), ("C211", "C212", "C213"))):
        w.pwr("VBAT_PROT", 228.6, R)
        out, xin = efuse(w, R, 233.68, [(cs[0], P.C("1u25"), {})],
                         {"u": u, "upart": P.TPS25947(), "rtop": (rs[0], P.R("100k")), "rmid": (rs[1], P.R("22.1k")),
                          "rbot": None, "rilm": (rs[2], P.R("1.65k" if X == "A" else "3.3k")), "citmr": (cs[1], P.C("2n2")),
                          "cdvdt": (cs[2], P.C("1nb")), "en": "SRV%s_EN" % X, "ov": None, "dvdt": "SRV%s_DVDT" % X,
                          "itmr": "SRV%s_ITMR" % X, "ilm": "SRV%s_ILM" % X, "out": "~VBAT_SERVO_" + X},
                         "~VBAT_PROT", 0, None)
        w.path((228.6, R), (xin, R))
        w.path(out, (out[0] + 15.24, R))
        w.pwr("VBAT_SERVO_" + X, out[0] + 15.24, R)
    s.pwr_flag("VBAT_SERVO_A", 269.24, 220.98, gap=12.7)
    s.pwr_flag("VBAT_SERVO_B", 309.88, 220.98, gap=12.7)
    s.box(78.74, 15.24, 210.82, 81.28, "5V Buck Converter for logic")
    s.box(78.74, 86.36, 210.82, 152.4, "3V3 LDO for local logic and expansion port")
    s.box(220.98, 15.24, 353.06, 81.28, "Servo rail A eFuse (2 A): VBAT_PROT -> VBAT_SERVO_A")
    s.box(220.98, 86.36, 353.06, 152.4, "Servo rail B eFuse (2 A): VBAT_PROT -> VBAT_SERVO_B")
    s.notes_box(78.74, 157.48, 353.06, 228.6, "Design notes + Power flags", body_dy=7.62)
    return s


# ------------------------------------------------------------------ sheet 3
def efuse_bottom(w, XU, R, parts, nets):
    """DVDT / ITIMER / ILM parts below a TPS25947 whose IN pin sits on y = R. parts: (cdvdt, citmr, rilm) as
    (ref, part, kw), nets: (dvdt, itmr, ilm)."""
    J, yb = R + 31.75, R + 24.13
    (cd, ci, ri) = parts
    w.path((XU - 7.62, yb), (XU - 7.62, J), (XU - 15.24, J))
    w.v(cd[0], cd[1], XU - 15.24, J, nets[0], "GND", **cd[2])
    w.path((XU - 2.54, yb), (XU - 2.54, J))
    w.v(ci[0], ci[1], XU - 2.54, J, nets[1], "GND", **ci[2])
    w.path((XU + 2.54, yb), (XU + 2.54, J), (XU + 15.24, J))
    w.v(ri[0], ri[1], XU + 15.24, J, nets[2], "GND", **ri[2])


def servo_power():
    s = Sheet("servo_power", "Servo power: SERVO_A / SERVO_B (2x TPS62130) with hardware arming", page=4,
              comments=(BOARD, "Sheet 3/6: servo_power"))
    w = W(s)
    f = Flow(s, 20, 25, 400)
    for i, X in enumerate(("A", "B")):
        n = 300 + 10 * i
        y0 = 25 + 78.74 * i
        s.text("SERVO_%s 3 A buck (TPS62130, 6.0 V)" % X, 20, y0, 2.0, True)
        XU, YU = 88.9, y0 + 45.72
        e = w.part("U%d" % (301 + i), P.TPS62130(), XU, YU,
                   {"10": "~VBAT_SERVO_" + X, "11": "~VBAT_SERVO_" + X, "12": "~VBAT_SERVO_" + X, "13": "EN_" + X, "9": "SS_" + X,
                    "8": "~GND", "7": "~GND", "6": "GND", "15": "GND", "16": "GND", "17": "GND",
                    "1": "SW_" + X, "2": "SW_" + X, "3": "SW_" + X, "14": "SERVO_" + X, "4": "^PG_SERVO", "5": "FB_" + X})
        # input: VIN on top, rail to the upper left with the input caps, VBAT_SERVO_x symbol up
        yr = YU - 30.48
        vin = e["10"]
        w.path(vin, (vin[0], yr), (XU - 40.64, yr))
        w.pwr("VBAT_SERVO_" + X, XU - 40.64, yr)
        w.caps(XU - 33.02, yr, [("C%d" % (n + 1), P.C("10u25")), ("C%d" % (n + 2), P.C("10u25")),
                                ("C%d" % (n + 3), P.C("100n"))], "VBAT_SERVO_" + X)
        # left pins: EN label, SS cap, DEF + FSW to GND
        en = e["13"]
        w.path(en, (en[0] - 12.7, en[1]))
        w.label("EN_" + X, en[0] - 12.7, en[1], right=False)
        ss = e["9"]
        w.path(ss, (ss[0] - 7.62, ss[1]))
        w.v("C%d" % (n + 4), P.C("3n3"), ss[0] - 7.62, ss[1], "SS_" + X, "GND", label_side="left")
        w.path(e["8"], (e["8"][0] - 2.54, e["8"][1]), (e["7"][0] - 2.54, e["7"][1]), e["7"])
        w.gnd(e["7"][0] - 2.54, e["7"][1], text=False)
        # output: SW -> L -> SERVO rail with output caps, VOS sensed at the output, FB divider
        sw = e["1"]
        l1, l2 = w.h("L%d" % (301 + i), P.INDUCTOR("SERVO"), sw[0] + 2.54, sw[1], "SW_" + X, "SERVO_" + X,
                     fields="above")
        w.path(sw, l1)
        xo = l2[0] + 5.08
        y_out = sw[1]
        w.path(e["14"], (xo, e["14"][1]), (xo, y_out))
        xf = xo + 7.62
        xe = xf + 45.72
        w.path(l2, (xe, y_out))
        yfb = y_out + 15.24
        w.v("R%d" % (n + 5), P.R("536k"), xf, y_out, "SERVO_" + X, "FB_" + X)
        w.v("R%d" % (n + 6), P.R("82.5k"), xf, yfb, "FB_" + X, "GND")
        fb = e["5"]
        w.path(fb, (fb[0] + 5.08, fb[1]), (fb[0] + 5.08, yfb), (xf, yfb))
        w.caps(xf + 20.32, y_out, [("C%d" % (n + k), P.C("22u25b")) for k in (5, 6, 7)], "SERVO_" + X)
        w.pwr("SERVO_" + X, xe, y_out)
        s.pwr_flag("SERVO_" + X, xe + 12.7, y_out, gap=12.7)
    # ---------------- enable logic (right column)
    x0r = 205.74
    y0 = 25
    s.text("Enable logic: EN_x = SERVO_EN_x (MCU) AND ARM (hardware arming loop)", x0r, y0, 2.0, True)
    XG = 269.24
    for k, (X, pa, pb, po, rr, yy) in enumerate((("A", "1", "2", "7", "R321", y0 + 17.78),
                                                 ("B", "5", "6", "3", "R322", y0 + 40.64))):
        e = w.part("U303", P.LVC2G08(), XG, yy, {pa: "~^SERVO_EN_" + X, pb: "~^ARM_STATUS", po: "EN_" + X}, unit=k + 1)
        a, b, o = e[pa], e[pb], e[po]
        w.path(a, (a[0] - 33.02, a[1]))
        w.v(rr, P.RB("100k"), a[0] - 27.94, a[1], "~^SERVO_EN_" + X, "GND", label_side="left")
        w.hlabel("SERVO_EN_" + X, a[0] - 33.02, a[1], "input", right=False)
        w.path(b, (b[0] - 5.08, b[1]))
        w.hlabel("ARM_STATUS", b[0] - 5.08, b[1], "input", right=False)
        w.path(o, (o[0] + 5.08, o[1]))
        w.label("EN_" + X, o[0] + 5.08, o[1])
    e = w.part("U303", P.LVC2G08(), XG + 50.8, y0 + 30.48, {"8": "~+3V3_EXP", "4": "GND"}, unit=3)
    w.rail_cap("C321", P.C("100nb"), e["8"], "+3V3_EXP", up=5.08)
    # PG_SERVO pull-up (open-drain PG of U301 + U302)
    xp = XG + 76.2
    w.path((xp, y0 + 30.48), (xp + 5.08, y0 + 30.48))
    w.pullup("R323", P.RB("100k"), xp, y0 + 30.48, "+3V3_EXP", "~^PG_SERVO")
    w.hlabel("PG_SERVO", xp + 5.08, y0 + 30.48, "input")
    # ---------------- arming connector (RBF shorting plug: inserted = SAFE, pulled = ARMED)
    y0 = 93.98
    ya = y0 + 25.4
    xj = x0r + 7.62
    j = w.part("J301", P.CONN("BM02B-GHS-TBT", 2), xj + 2.54, ya - 5.08, {"1": "GND", "2": "~ARM_SENSE"}, rot=90)
    s.move_field("J301", "Reference", xj - 3.81, ya - 7.62, "right")
    s.move_field("J301", "Value", xj - 3.81, ya - 5.08, "right")
    sen = j["2"]
    yl = sen[1] + 5.08
    xr = sen[0] + 7.62
    w.path(sen, (sen[0], yl), (xr + 22.86, yl))
    # ESD on the sense line (connector side), series 1k, 10k pull-up to +3V3_EXP on the board side
    d = w.part("D302", P.TPD1E10B06(), xr + 11.43, yl + 17.78, {"1": "ARM_SENSE", "2": "GND"})
    w.path((xr, yl), d["1"])
    r1, r2 = w.h("R324", P.RB("1k"), xr + 22.86, yl, "ARM_SENSE", "~^ARM_STATUS")
    w.path(r2, (r2[0] + 12.7, yl))
    w.pullup("R325", P.RB("10k"), r2[0] + 5.08, yl, "+3V3_EXP", "~^ARM_STATUS")
    w.hlabel("ARM_STATUS", r2[0] + 12.7, yl, "output")
    f.rows += [(25, 270, 410)]
    f.y = 187.96
    f.notes(
        "DESIGN NOTES\n"
        "- TPS62130: V_FB = 0.8 V, VOUT = 0.8 x (1 + R_top/R_bot) = 0.8 x (1 + 536k/82.5k) = 6.00 V (TPS62130 max VOUT 6.0 V).\n"
        "  FSW = GND (2.5 MHz), DEF = GND (no +5 %). SS 3.3 nF -> ~1.65 ms.\n"
        "  AVIN (pin 10) needs its own 100 nF to AGND close to the pin (C303/C313). CIN 2x 10 uF 25 V.\n"
        "  L301/L302 2.2 uH (datasheet standard 2.2 uH + 22 uF; Isat >= 4 A required). COUT 3x 22 uF 16 V per rail (~8 uF each at 6 V).\n"
        "- 2S headroom: at 3 A the buck drops ~0.35 V (high-side FET + DCR), so 6.0 V holds down to ~6.4 V in; below that it runs at\n"
        "  100 % duty and the servos get VBAT - 0.35 V. 3S always gives a clean 6.0 V.\n"
        "- Each buck has its own eFuse (U203 -> VBAT_SERVO_A, U204 -> VBAT_SERVO_B, I_LIM 2.02 A / 1.01 A, logic_power sheet):\n"
        "  a servo stall or a fault on one rail trips only that rail's eFuse (auto-retry), never the 5.52 A battery\n"
        "  eFuse, so +5V_LOGIC, the flight computer and the other servo rail keep running.\n"
        "- Budget: 6 V x 3 A = 18 W per rail. 3S: ~1.6 A battery current per rail. 2S at 6.5 V: ~3.1 A per rail, so both rails at\n"
        "  full load exceed the rail eFuse (it limits, then retries). 4x SG90 stalled ~2.8 A at 6 V = ~1.7 A from 3S (rail A\n"
        "  2.02 A). Rail B (ejector, 1 SG90 ~0.7 A stalled) is limited to 1.01 A. Servo flights on 3S only.\n"
        "- PG of both bucks wired-AND on PG_SERVO (open drain, 100k to +3V3_EXP): high only when both rails in regulation.\n"
        "  (Stack connectors have no room for separate PG_A/PG_B.)\n"
        "- ARM logic: J301 pin 1 = GND, pin 2 = ARM_SENSE -> 1k R324 -> ARM_STATUS with 10k R325 pull-up to +3V3_EXP.\n"
        "  RBF shorting plug inserted = ARM_STATUS low (0.3 V) = SAFE; plug pulled = high = ARMED (74LVC2G08 / TCA9535 P05).\n"
        "  Harness unplugged also reads ARMED: the servo rails still need SERVO_EN_A/B from the MCU.\n"
        "  SERVO_EN_A/B have 100k pull-downs: MCU in reset or harness unplugged = rails off. 74LVC2G08 inputs are 5.5 V tolerant.\n"
        "  On the core board SERVO_EN_x = TCA9535 request AND a watchdog one-shot kicked by Teensy pin 32 (SERVO_HB):\n"
        "  a hung MCU or stuck I2C bus drops both rails within ~250 ms, independent of I2C.")
    # ---------------- Ben's block layout
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((25, 28, 182, 100, -11.43, -1.27),          # buck A
           (25, 100.1, 182, 182, -11.43, 22.86),       # buck B
           (185, 60, 210, 70, -25.4, 186.69),          # SERVO_A power flag
           (185, 140, 210, 150, 1.27, 107.95),         # SERVO_B power flag
           (205, 30, 340, 85, 22.86, 8.89),            # enable logic
           (340.1, 25, 360, 60, -124.46, 204.47),      # PG_SERVO pull-up
           (205, 100, 300, 160, 49.53, 44.45))         # arming connector
    s.box(15.24, 15.24, 182.88, 116.84, "6V Servo A rail (3A)")
    s.box(15.24, 119.38, 182.88, 220.98, "6V Servo B rail (3A)")
    s.box(190.5, 15.24, 403.86, 116.84, "Arming logic")
    s.box(190.5, 119.38, 403.86, 220.98, "Physical Arming Connector: RBF plug inserted = SAFE, pulled = ARMED")
    s.notes_box(15.24, 228.6, 294.64, 279.4, "Design notes + Power flags + Pullup")
    return s


# ------------------------------------------------------------------ sheet 4
def servo_outputs():
    s = Sheet("servo_outputs", "Servo outputs CH1-CH8 (JST GH 3p: SIG, V+, GND)", page=5,
              comments=(BOARD, "Sheet 4/6: servo_outputs"))
    w = W(s)
    for g, (rail, D, U, x0) in enumerate((("SERVO_A", "D401", "U401", 25.4), ("SERVO_B", "D402", "U402", 215.9))):
        s.text("CH%d-CH%d on %s (rail TVS at the bottom of the bus)" % (4 * g + 1, 4 * g + 4, rail), x0 - 5.08, 27.94, 2.0, True)
        xb = x0
        w.pwr(rail, xb, 38.1)
        for i in range(4):
            ch = 4 * g + i + 1
            yc = 50.8 + 20.32 * i
            xh = xb + 25.4                    # PWM hlabel point / R left end
            w.hlabel("PWM%d" % ch, xh, yc - 7.62, "input", right=False)
            l, r = w.h("R%d" % (400 + ch), P.RB("220"), xh, yc - 7.62, "~^PWM%d" % ch, "~SIG%d" % ch)
            xj = xb + 83.82                   # connector pin stub ends
            xd = xj - 5.08                    # SIG jog down to pin 1
            w.path(r, (xd, yc - 7.62), (xd, yc - 2.54), (xj, yc - 2.54))
            w.label("SIG%d" % ch, xd, yc - 7.62)
            # V+: bus tap -> PTC -> pin 2
            fl, fr = w.h("F%d" % (400 + ch), P.PTC("110/16"), xb + 50.8, yc, "~" + rail, "~VS%d" % ch, fields="below")
            s.move_field("F%d" % (400 + ch), "Reference", xb + 57.15, yc + 3.81)
            s.move_field("F%d" % (400 + ch), "Value", xb + 57.15, yc + 6.35)
            w.path((xb, yc), fl)
            w.path(fr, (xj, yc))
            j = w.part("J%d" % (400 + ch), P.CONN("BM03B-GHS-TBT", 3), xj + 7.62, yc,
                       {"1": "~SIG%d" % ch, "2": "~VS%d" % ch, "3": "~GND"})
            w.gnd(xj, yc + 2.54, text=False)
            s.move_field("J%d" % (400 + ch), "Reference", xj + 10.16, yc - 1.27, "left")
            s.move_field("J%d" % (400 + ch), "Value", xj + 10.16, yc + 1.27, "left")
        ybot = 50.8 + 20.32 * 3 + 7.62
        w.path((xb, 38.1), (xb, ybot))
        w.v(D, P.TVS("SMF9.0A"), xb, ybot, "~" + rail, "GND", rot=270)
        # signal ESD array for this group, joined to the SIG lines by label
        XU = x0 + 45.72
        YU = 160.02
        e = w.part(U, P.TPD4E05U06(), XU, YU, {"1": "~SIG%d" % (4 * g + 1), "2": "~SIG%d" % (4 * g + 2),
                                              "4": "~SIG%d" % (4 * g + 3), "5": "~SIG%d" % (4 * g + 4),
                                              "3": "GND", "8": "~GND", "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
        s.move_field(U, "Value", XU + 3.81, YU + 13.97, "left")
        w.label("SIG%d" % (4 * g + 1), *e["1"], right=False)
        w.label("SIG%d" % (4 * g + 2), *e["2"], right=False)
        w.label("SIG%d" % (4 * g + 3), *e["4"])
        w.label("SIG%d" % (4 * g + 4), *e["5"])
        s.text("Signal ESD %s (IEC 61000-4-2 +-12 kV) for CH%d-CH%d" % (U, 4 * g + 1, 4 * g + 4), x0 - 5.08, 142.24, 1.5, True)
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 180, 410)]
    f.y = 190.5
    f.notes(
        "DESIGN NOTES\n"
        "- Each V+ pin through Bourns MF-MSMF110/16-2 (1.1 A hold, 2.2 A trip, 16 V; plain MF-MSMF110 is only 6 V).\n"
        "- 220R series on every PWM signal; TPD4E05U06 (IEC 61000-4-2 +-12 kV contact) on every SIG pin.\n"
        "- V+ pins: protected by the rail TVS SMF9.0A (Vrwm 9 V, OK for the 6.0 V rails) behind the low-ohm PTC.\n"
        "  GND pins are the reference (no TVS). Place D401/D402 at the connector row.\n"
        "- Teensy 4.1 PWM outputs are 3.3 V; most servos accept 3.3 V logic.")
    # ---------------- Ben's block layout
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((20, 30, 130, 136, 25.4, -5.08),            # CH1-CH4
           (205, 30, 320, 136, 33.02, -5.08),          # CH5-CH8
           (20, 140, 140, 190, 26.67, 43.18),          # ESD CH1-CH4
           (205, 140, 330, 190, 38.1, 2.54))           # ESD CH5-CH8
    s.box(15.24, 15.24, 182.88, 139.7, "CH1-CH4 on SERVO_A (rail TVS at the bottom of the bus)")
    s.box(193.04, 15.24, 403.86, 139.7, "CH5-CH8 on SERVO_B (rail TVS at the bottom of the bus)")
    s.box(15.24, 142.24, 182.88, 266.7, "ESD Protection CH1 - CH4")
    s.box(193.04, 142.24, 403.86, 190.5, "ESD Protection CH5 - CH8")
    s.notes_box(193.04, 193.04, 403.86, 248.92, "Design Notes", body_dy=17.78)
    return s


# ------------------------------------------------------------------ sheet 5
def can_expansion():
    s = Sheet("can_expansion", "CAN bus port and mission-board expansion port", page=6,
              comments=(BOARD, "Sheet 5/6: can_expansion"))
    w = W(s)
    # ================= CAN transceiver, termination, ESD, connector (left half)
    s.text("CAN FD: TCAN1044AV (VCC 5 V, VIO 3.3 V), split termination, ESD, JST GH 4p", 15.24, 25.4, 2.0, True)
    XU, YU = 63.5, 63.5
    u = w.part("U501", P.TCAN1044AV(), XU, YU, {"1": "~^CAN_TX", "4": "~^CAN_RX", "8": "~CAN_STB", "7": "~CANH",
                                                "6": "~CANL", "3": "~+5V_LOGIC", "5": "~+3V3_EXP", "2": "GND"})
    for pin, net, right, ref in (("3", "+5V_LOGIC", False, "C501"), ("5", "+3V3_EXP", True, "C502")):
        x, y = u[pin]
        if right:                                    # VIO: jog right so the two rail names do not touch
            w.path((x, y), (x, y - 10.16), (x + 10.16, y - 10.16))
            w.rail_cap(ref, P.C("100nb"), (x + 10.16, y - 10.16), net, right=True, up=10.16)
        else:
            w.rail_cap(ref, P.C("100nb"), (x, y), net, right=False, up=20.32)
    s.move_field("U501", "Reference", XU + 5.08, YU + 12.7, "left")
    s.move_field("U501", "Value", XU + 5.08, YU + 15.24, "left")
    for pin, name, shape in (("1", "CAN_TX", "input"), ("4", "CAN_RX", "output")):
        x, y = u[pin]
        w.path((x, y), (x - 7.62, y))
        w.hlabel(name, x - 7.62, y, shape, right=False)
    x, y = u["8"]
    w.path((x, y), (x - 5.08, y))
    w.v("R501", P.RB("10k"), x - 5.08, y, "~CAN_STB", "GND", label_side="left")
    hx, hy = u["7"]
    lx, ly = u["6"]
    # termination column hanging from CANH down to the CANL run
    xt = hx + 12.7
    t = (xt, hy)
    for ref, part, top, bot, kw in (("JP501", P.SJ(), "~CANH", "~TERM_H", {"rot": 270}),
                                    ("R502", P.R("60.4"), "~TERM_H", "~TERM_MID", {}),
                                    ("R503", P.R("60.4"), "~TERM_MID", "~TERM_L", {}),
                                    ("JP502", P.SJ(), "~TERM_L", "~CANL", {"rot": 270})):
        a, t = w.v(ref, part, xt, t[1], top, bot, **kw)
        if ref == "R502":
            ymid = t[1]
    w.hcap_gnd("C503", P.C("4n7"), xt, ymid, "~TERM_MID", dx=12.7)
    yl = t[1]
    xc = lx + 5.08
    w.path((lx, ly), (xc, ly), (xc, yl))
    # ESD between the two runs
    xa, xb = xt + 25.4, xt + 27.94
    e = w.part("U502", P.ESD2CAN24(), xb + 16.51, ymid - 1.27, {"1": "~CANH", "2": "~CANL", "3": "GND"})
    w.path((xa, hy), (xa, e["1"][1]), e["1"])
    w.path((xb, yl), (xb, e["2"][1]), e["2"])
    # connector, pins down: CANH shallowest, CANL, GND, +5V deepest
    xj1 = xb + 33.02
    j = w.part("J501", P.CONN("BM04B-GHS-TBT", 4), xj1 + 2.54, hy - 12.7, {"1": "~CANH", "2": "~CANL", "3": "GND",
                                                                        "4": "~CAN_5V_F"}, rot=90)
    s.move_field("J501", "Reference", xj1 - 3.81, hy - 15.24, "right")
    s.move_field("J501", "Value", xj1 - 3.81, hy - 12.7, "right")
    w.path((hx, hy), (j["1"][0], hy), j["1"])
    w.path((xc, yl), (j["2"][0], yl), j["2"])
    y5 = yl + 12.7
    w.path(j["4"], (j["4"][0], y5))
    xf = xc
    w.pwr("+5V_LOGIC", xf, y5)
    fl, fr = w.h("F501", P.PTC("050"), xf, y5, "~+5V_LOGIC", "~CAN_5V_F", fields="below")
    xd = fr[0] + 7.62
    w.path(fr, (j["4"][0], y5))
    w.v("D501", P.TVS("SMF5.0A"), xd, y5, "~CAN_5V_F", "GND", rot=270)
    # ================= expansion port (right half): one row per pin, fanned out from the connector
    s.text("Expansion port (JST GH 14p) - platform standard for mission boards", 195.58, 25.4, 2.0, True)
    Y1, P_ = 35.56, 12.7
    XS = 375.92                                     # connector pin stub ends
    jn = {"1": "~EXP_VBAT_F", "2": "~EXP_5V_F", "3": "~EXP_3V3_F", "4": "~GND", "5": "~^I2C_SDA", "6": "~^I2C_SCL",
          "7": "~EXP_TX_C", "8": "~EXP_RX_C", "9": "~EXP_INT_C", "10": "~GND", "11": "~EXP_SCK_C",
          "12": "~EXP_MOSI_C", "13": "~EXP_MISO_C", "14": "~EXP_CS_C"}
    j = w.part("J502", P.CONN("BM14B-GHS-TBT", 14), XS + 7.62, Y1 + 15.24, jn)
    s.move_field("J502", "Reference", XS + 10.16, Y1 - 3.81, "left")
    s.move_field("J502", "Value", XS + 10.16, Y1 - 1.27, "left")

    def Y(k):
        return Y1 + P_ * (k - 1)

    def fan(k, x0):
        """Row k: from x0 at its row height to connector pin k (staircase fan, no crossings)."""
        px, py = j[str(k)]
        if k == 1:
            w.path((x0, Y(1)), (px, py))
        else:
            xk = XS - 2.54 * (16 - k)
            w.path((x0, Y(k)), (xk, Y(k)), (xk, py), (px, py))

    # power pins: rail symbol -> PTC -> TVS/ESD to GND -> pin (staircase so nothing hangs across a lower row)
    for k, ref, ptc, rail, dref, dpart, x0 in ((1, "F502", "L050/30", "VBAT_PROT", "D502", P.TVS("SMF15A"), 205.74),
                                               (2, "F503", "050", "+5V_LOGIC", "D503", P.TVS("SMF5.0A"), 241.3),
                                               (3, "F504", "050", "+3V3_EXP", "D504", None, 276.86)):
        net = jn[str(k)]
        w.pwr(rail, x0 - 10.16, Y(k))
        w.path((x0 - 10.16, Y(k)), (x0, Y(k)))
        fl, fr = w.h(ref, P.PTC(ptc), x0, Y(k), "~" + rail, net, fields="above")
        xd = fr[0] + 5.08
        if dpart:
            w.v(dref, dpart, xd, Y(k), net, "GND", rot=270, label_side="left")
        else:
            e = w.part(dref, P.TPD1E10B06(), xd + 16.51, Y(k) + 10.16, {"1": net, "2": "GND"})
            w.path((xd, Y(k)), (xd, e["1"][1]), e["1"])
            s.move_field(dref, "Reference", xd - 2.54, Y(k) + 5.08, "right")
            s.move_field(dref, "Value", xd - 2.54, Y(k) + 7.62, "right")
        fan(k, fr[0])
    for k in (4, 10):
        xk = XS - 2.54 * (16 - k)
        px, py = j[str(k)]
        w.path((px, py), (xk, py), (xk, Y(k)))
        w.gnd(xk, Y(k), text=False)
    # I2C: direct, optional pull-ups (DNP)
    for k, name, rref, xh in ((6, "I2C_SCL", "R513", 289.56), (5, "I2C_SDA", "R512", 325.12)):
        w.hlabel(name, xh, Y(k), "bidirectional", right=False)
        w.pullup(rref, P.R("4.7k"), xh + 5.08, Y(k), "+3V3_EXP", "~^" + name, dnp=True)
        fan(k, xh)
    # INT: pull-up on the MCU side, then 100R
    xh = 289.56
    w.hlabel("EXP_INT", xh, Y(9), "bidirectional", right=False)
    w.pullup("R511", P.RB("10k"), xh + 5.08, Y(9), "+3V3_EXP", "~^EXP_INT")
    l, r = w.h("R506", P.RB("100"), xh + 10.16, Y(9), "~^EXP_INT", "~EXP_INT_C", rot=270)
    w.path((xh, Y(9)), l)
    w.label("EXP_INT_C", *r)
    fan(9, r[0])
    # UART / SPI: hierarchical label -> 100R -> pin
    for k, name, ref, shape, pin1_left, xh, dnp in ((7, "UART_TX", "R504", "input", True, 289.56, False),
                                                    (8, "UART_RX", "R505", "output", False, 312.42, True),
                                                    (11, "EXP_SPI_SCK", "R507", "input", True, 289.56, False),
                                                    (12, "EXP_SPI_MOSI", "R508", "input", True, 289.56, False),
                                                    (13, "EXP_SPI_MISO", "R509", "output", False, 289.56, False),
                                                    (14, "EXP_SPI_CS", "R510", "input", True, 289.56, False)):
        cnet = jn[str(k)]
        w.hlabel(name, xh, Y(k), shape, right=False)
        l, r = w.h(ref, P.RB("100"), xh, Y(k), "~^" + name, cnet, rot=None if pin1_left else 270, dnp=dnp)
        w.label(cnet[1:], *r)
        fan(k, r[0])
    # ESD arrays on the connector-side nets (joined by label: 4 lanes per package)
    s.text("Expansion signal ESD (TPD4E05U06, +-12 kV contact)", 15.24, 165.1, 1.5, True)
    for U, xu, nets in (("U503", 45.72, ("^I2C_SDA", "^I2C_SCL", "EXP_TX_C", "EXP_RX_C")),
                        ("U504", 109.22, ("EXP_INT_C", "EXP_SCK_C", "EXP_MOSI_C", "EXP_MISO_C"))):
        c = {p: ("~" + n if not n.startswith("^") else n) for p, n in zip(("1", "2", "4", "5"), nets)}
        c.update({"3": "GND", "8": "~GND", "6": "NC", "7": "NC", "9": "NC", "10": "NC"})
        e = w.part(U, P.TPD4E05U06(), xu, 182.88, c)
        s.move_field(U, "Value", xu + 3.81, 196.85, "left")
        for p, n, right in zip(("1", "2", "4", "5"), nets, (False, False, True, True)):
            if not n.startswith("^"):
                w.label(n, *e[p], right=right)
    e = w.part("D505", P.TPD1E10B06(), 165.1, 182.88, {"1": "~EXP_CS_C", "2": "GND"})
    w.label("EXP_CS_C", *e["1"], right=False)
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 205, 410)]
    f.y = 205.74
    f.notes(
        "DESIGN NOTES\n"
        "- TCAN1044AVDRQ1: the only SOIC-8 variant with VIO is the -Q1 (automotive) part; no industrial SOIC TCAN1044AV exists.\n"
        "  STB pulled low (10k) = normal mode. TXD/STB have internal pull-ups (recessive / standby when floating).\n"
        "- Split termination 2x 60.4R + 4.7 nF, normally-open solder jumpers: bridge BOTH JP501 and JP502 to enable the 120 Ohm termination (board at a bus end).\n"
        "- ESD2CANFD24DBZRQ1 (+-24 V working) on CANH/CANL. CAN +5V through 0.5 A PTC + SMF5.0A.\n"
        "- Expansion connector: BM14B-GHS-TBT (14 pins) instead of 12: the required list is 14 signals\n"
        "  (VBAT, +5V, +3V3, 2x GND, SDA, SCL, TX, RX, SCK, MOSI, MISO, CS, INT).\n"
        "- EXP VBAT via Littelfuse 1812L050/30PR (0.5 A hold / 1.0 A trip, 30 V >= 17 V VBAT rating rule). Rev B review:\n"
        "  lowered from 1.1 A so the worst-case servo + logic + expansion load stays under the battery eFuse minimum.\n"
        "  Its I_max is 20 A; the battery eFuse limits fault current to ~5.5 A (fast trip 11 A).\n"
        "- 100R series on UART/SPI/INT, I2C direct. I2C pull-ups R512/R513 DNP (core board provides them).\n"
        "- UART_TX/UART_RX are shared with the pad umbilical (power_input). R505 (expansion RX) DNP by default to avoid two\n"
        "  drivers on UART_RX; fit R505 and remove R111 to give the UART to a mission board.\n"
        "- EXP_INT: open-drain / active-low recommended for mission boards, 10k pull-up R511.")
    # ---------------- Ben's block layout
    s.drop_texts(keep=("DESIGN NOTES",))
    s.move((190, 28, 405, 205, 1.27, 0),               # expansion port
           (15, 160, 185, 210, 2.54, 38.1))            # expansion ESD
    s.box(15.24, 15.24, 182.88, 157.48, "CAN FD with optional termination")
    s.box(190.5, 15.24, 403.86, 208.28, "Expansion port")
    s.box(15.24, 162.56, 182.88, 279.4, "ESD Protection")
    s.notes_box(190.5, 213.36, 403.86, 248.92, "Design Notes", body_dy=5.08)
    return s


# ------------------------------------------------------------------ sheet 6
from stack_pinout import J601, J602


def stack_interface():
    s = Sheet("stack_interface", "Stack interface to core board, test points, rail LEDs", page=7,
              comments=(BOARD, "Sheet 6/6: stack_interface"))
    w = W(s)
    s.text("Stack connectors to core board (2x JST GH 15p top-entry, pin n mates pin n)", 15.24, 25.4, 2.0, True)
    Y1, P_ = 40.64, 5.08
    for ref, pins, XS in (("J601", J601, 106.68), ("J602", J602, 236.22)):
        c = {str(i + 1): ("~" + n if n in sch.POWER else "~^" + n) for i, n in enumerate(pins)}
        j = w.part(ref, P.CONN("BM15B-GHS-TBT", 15), XS + 7.62, Y1 + 17.78, c)
        s.move_field(ref, "Reference", XS + 10.16, Y1 - 3.81, "left")
        s.move_field(ref, "Value", XS + 10.16, Y1 - 1.27, "left")
        xh = XS - 50.8
        for i, n in enumerate(pins):
            k = i + 1
            px, py = j[str(k)]
            xk = XS - 2.54 * (17 - k)
            yk = Y1 + P_ * (k - 1)
            if n == "GND":
                w.path((px, py), (xk, py))
                w.gnd(xk, py, text=False)
            elif k == 1:
                w.path((px, py), (xh + 12.7, py))
                w.pwr(n, xh + 12.7, py)
            else:
                w.path((px, py), (xk, py), (xk, yk), (xh, yk))
                w.hlabel(n, xh, yk, "passive", right=False)
    tbl = "PINOUT  (pin: J601 | J602)\n" + "\n".join("%2d: %-12s | %s" % (i + 1, a, b) for i, (a, b) in enumerate(zip(J601, J602)))
    s.text(tbl, 287.02, 38.1, 1.27)
    # ---- test points: rails with the symbol on top, GND below, I2C to labels
    s.text("Test points (every rail + I2C)", 15.24, 132.08, 2.0, True)
    x = 25.4
    # TP610: second VBAT_PROT probe, the mirror twin of TP601 in the servo B test-point row (a via to the plane)
    for ref, n in (("TP601", "VBAT_PROT"), ("TP610", "VBAT_PROT"), ("TP602", "+5V_LOGIC"), ("TP603", "+3V3_EXP"),
                   ("TP604", "SERVO_A"), ("TP605", "SERVO_B")):
        w.part(ref, P.TP(), x, 147.32, {"1": n}, rot=180, value=n)
        s.move_field(ref, "Reference", x + 2.54, 149.86, "left")
        s.move_field(ref, "Value", x + 2.54, 152.4, "left")
        x += 25.4
    for ref in ("TP606", "TP607"):
        w.part(ref, P.TP(), x, 147.32, {"1": "GND"}, value="GND")
        s.move_field(ref, "Reference", x + 2.54, 144.78, "left")
        s.move_field(ref, "Value", x + 2.54, 147.32, "left")
        x += 15.24
    for ref, n in (("TP608", "I2C_SDA"), ("TP609", "I2C_SCL")):
        e = w.part(ref, P.TP(), x, 147.32, {"1": "~^" + n}, value=n)
        s.move_field(ref, "Reference", x + 2.54, 144.78, "left")
        s.move_field(ref, "Value", x + 2.54, 147.32, "left")
        ex, ey = e["1"]
        w.path((ex, ey), (ex, ey + 2.54), (ex + 5.08, ey + 2.54))
        w.hlabel(n, ex + 5.08, ey + 2.54, "passive")
        x += 22.86
    # ---- rail LEDs: rail -> R -> LED -> GND, one column each
    s.text("Rail indicator LEDs (0603)", 287.02, 132.08, 2.0, True)
    x = 297.18
    for ref, rref, rail, rv in (("D601", "R601", "VBAT_PROT", "10k"), ("D602", "R602", "SERVO_A", "2.7k"),
                                ("D603", "R603", "SERVO_B", "2.7k")):
        a, m = w.v(rref, P.RB(rv) if rv in P.RB_LCSC else P.R(rv), x, 144.78, rail, "~LED_" + rail)
        w.v(ref, P.LED(), x, m[1], "~LED_" + rail, "GND", rot=90)
        x += 30.48
    f = Flow(s, 20, 25, 400)
    f.rows += [(25, 180, 410)]
    f.y = 190.5
    f.notes(
        "DESIGN NOTES\n"
        "- 30 stack pins for 32 requested signals: GND reduced to 3 pins and PG_A/PG_B merged into PG_SERVO;\n"
        "  umbilical UART shares UART_TX/RX with the expansion port. GND pins separate the SPI group.\n"
        "- All stack signals are 3.3 V logic (Teensy 4.1 is NOT 5 V tolerant). +5V_LOGIC 2 pins (JST GH 1 A/pin).\n"
        "- LED currents: VBAT 10k -> ~1 mA at 12.6 V; servo rails 2.7k -> ~1.5 mA at 6 V.")
    # ---------------- Ben's block layout
    s.drop_texts(keep=("DESIGN NOTES", "PINOUT"))
    s.move((20, 138, 265, 160, 17.78, 41.91),          # test points
           (285, 138, 380, 180, 13.97, 2.54))          # rail LEDs
    s.set_text("PINOUT", 325.12, 55.88)
    s.box(15.24, 15.24, 271.78, 129.54, "Stack connectors to core board")
    s.box(279.4, 15.24, 401.32, 129.54, "Pinout")
    s.box(15.24, 132.08, 271.78, 246.38, "Test points (every rail + I2C)")
    s.box(279.4, 132.08, 401.32, 190.5, "Rail indicator LEDs (0603)")
    s.notes_box(279.4, 193.04, 401.32, 246.38, "Design Notes", body_dy=17.78)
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
        "BOARD NOTES - RocketX Avionics Power/IO board rev B\n"
        "- Outline: round, Ø70 mm (3-board stack in 3-inch / 76 mm ID non-conductive airframe)\n"
        "- Stack-up: 4 layers, 2 oz copper (outer), GND plane on L2\n"
        "- Mounting: 4x M2.5 holes (H1-H4, NPTH 2.7 mm) on Ø60 mm bolt circle, 90° spacing\n"
        "- Input: 2S-3S LiPo 6.0-12.6 V (XT30) and pad/umbilical supply (JST GH 6p), eFuse ORed\n"
        "\n"
        "RAILS\n"
        "  VBAT_PROT  6.0-12.6 V  eFuse ORed battery (5.5 A) / pad (2 A), UV on 5.54 V / off 5.03 V, OV 14.36 V\n"
        "  VBAT_SERVO_A/B         per-rail servo eFuses U203/U204 (2.0 A each) from VBAT_PROT -> servo bucks only\n"
        "  +5V_LOGIC  5.0 V 1 A   TPS62163 -> core stack, CAN, expansion\n"
        "  +3V3_EXP   3.3 V 0.5 A TLV75533 -> expansion port + local 3.3 V logic\n"
        "  SERVO_A    6.0 V 3 A     TPS62130 -> CH1-4, enable = SERVO_EN_A AND ARM (SERVO_EN = MCU AND watchdog)\n"
        "  SERVO_B    6.0 V 3 A     TPS62130 -> CH5-8, enable = SERVO_EN_B AND ARM (SERVO_EN = MCU AND watchdog)\n"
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
