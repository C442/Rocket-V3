"""Part database: every placed part carries Manufacturer, MPN, Datasheet, LCSC, Description, Footprint."""

TI = "https://www.ti.com/lit/ds/symlink/%s.pdf"
YAGEO_DS = "https://yageogroup.com/content/datasheet/asset/file/PYU-RC_GROUP_51_ROHS_L"
MURATA_DS = "https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/%s-01A-EN_PDF_CERAMICCAPACITORSMD"
BOURNS_MSMF = "https://www.bourns.com/docs/Product-Datasheets/mf-msmf.pdf"
JST_GH = "https://www.jst-mfg.com/product/pdf/eng/eGH.pdf"
LITTELFUSE_SMF = "https://www.littelfuse.com/media?resourcetype=datasheets&itemid=7EB8A5B6-BDD0-4561-8F19-0C3CC6F9B2AF&filename=TVS-SMF-1103"

# MPN -> LCSC number, verified on lcsc.com 2026-12-06 (blank = not stocked by LCSC)
LCSC = {
    "5019": "C238131",
    "BM15B-GHS-TBT": "C5305069",       # 2026-12-07: C20089180 not for sale; C5305069 = BM15B-GHS-TBT(LF)(SN), in stock
    "BM02B-GHS-TBT": "C161690",
    "BM03B-GHS-TBT": "C161691",
    "BM04B-GHS-TBT": "C161692",
    "BM06B-GHS-TBT": "C189892",
    "BM14B-GHS-TBT": "C265384",
    "XT30UPB-M": "C428721",
    "SM02B-GHS-TB": "C189893",
    "SM03B-GHS-TB": "C514175",
    "SM04B-GHS-TB": "C20584968",
    "SM06B-GHS-TB": "C133065",
    "SM14B-GHS-TB": "C265343",
    "ESD2CAN24DBZRQ1": "C5736151",
    "INA228AIDGSR": "C2887910",
    # 2026-12-09 parts order (Ben): substitutes for parts out of stock / not at LCSC, same pads and pinout
    "ESD2CANFD24DBZRQ1": "C20345392",
    "INA237AIDGSR": "C2864837",
    "CRCW0402255KFKED": "C4308344",
    "LTST-C193TGKT-5A": "C12065",
    "KT-0603R": "C2286",
    "LTST-C193TBKT-5A": "C125103",
    "LTST-C193KSKT-5A": "C160477",
    "SN74LVC2G08DCUR": "C91875",
    "SN74LVC1G123DCUR": "C352969",
    "TCAN1044AVDRQ1": "C3234993",
    "TLV75533PDBVR": "C404027",
    "TPD1E10B06DPYR": "C48260",
    "TPD4E05U06DQAR": "C138714",
    "TPS259470ARPWR": "C3662799",
    "TPS62130RGTR": "C43590",
    "TPS62163DSGR": "C97534",
    "GRM155R71H102KA01D": "C77018",
    "GRM155R71H104KE14D": "C77020",
    "GRM155R71H222KA01D": "C77022",
    "GRM155R71H332KA01D": "C85963",
    "GRM155R71H472KA01D": "C77024",
    "GRM188R61E105KA12D": "C77046",
    "GRM21BR61C226ME44L": "C86817",
    "GRM21BR61E106KA73L": "C84416",
    "MF-MSMF110/24X-2": "C210835",
    # 2026-12-07 JLC stock check (Ben: BOM must be assemblable at JLC)
    "MF-MSMF110/16-2": "C210834",
    "MF-MSMF050-2": "C17313",
    "150060VS75000": "C6848499",
    "AC0402FR-071M5L": "C226871",
    "AC0402FR-07536KL": "C144748",
    "CL21A226MAQNNNE": "C45783", "CL05B104KO5NNNC": "C1525", "0402B102K500NT": "C1523", "CL10A105KB8NNNC": "C15849",
    "RC0402FR-07100KL": "C60491",
    "RC0402FR-07100RL": "C106232",
    "RC0402FR-07102KL": "C188254",
    "RC0402FR-071K1L": "C138041",
    "RC0402FR-071K65L": "C185453",
    "RC0402FR-071KL": "C106235",
    "RC0402FR-07220RL": "C112291",
    "RC0402FR-0722K1L": "C163478",
    "RC0402FR-072K7L": "C138017",
    "RC0402FR-0710KL": "C60490",
    "RC0402FR-07432KL": "C137982",
    "RC0402FR-07470KL": "C137976",
    "RC0402FR-0749K9L": "C137969",
    "RC0402FR-074K7L": "C105871",
    "RC0402FR-07536KL": "C327337",
    "RC0402FR-07604RL": "C273693",
    "RC0402FR-0760R4L": "C137954",
    "RC0402FR-0778K7L": "C163454",
    "SMF15A": "C151294",
    "SMF15CA": "C1851361",
    "RC0402FR-071ML": "C138033",
    "RC0402FR-071M5L": "C138034",
    "RC0402FR-07255KL": "C327361",
    "RC0402FR-07160KL": "C273334",
    "RC0402FR-0782K5L": "C185391",
    "RC0402FR-07169KL": "C327367",
    "RC0402FR-07107KL": "C138070",
    "SMF9.0A": "C1973343",
    "SMF5.0A": "C151296",
    "WSLP1206R0100FEA": "C844910",
    "XFL4020-222MEC": "C122469",
    "XAL4020-222MEC": "C3151182",
    "XT30PW-M": "C431092",
    # core board (power/UI agent + lookups 2026-12-06)
    "TPS2116DRLR": "C3235557",
    "TPS7A2033PDBVR": "C2862740",
    "AO3400A": "C20917",
    "1N4148W-7-F": "C83528",
    "150060RS75000": "C3030991",
    "MF-PSMF020X-2": "C89657",
    "MLT-8530": "C94599",
    "W25N01GVZEIG": "C907680",
    "TCA9535PWR": "C130204",
    "BM08B-GHS-TBT": "C133062",
    "RC0402FR-0730KL": "C138008",
    "RC0402FR-0722RL": "C114765",
    "RC1206FR-0710RL": "C108080",
    "ADXL375BCCZ": "C579466",
    "315-43-124-41-001000": "C5498048",
    "350-10-124-00-006000": "C5893001",
}


def P(lib_id, value, footprint, datasheet, description, manufacturer, mpn):
    return {"lib_id": lib_id, "value": value, "footprint": footprint, "datasheet": datasheet,
            "description": description, "manufacturer": manufacturer, "mpn": mpn}


def _fin(p, in_bom=True):
    p["lcsc"] = LCSC.get(p["mpn"], "")
    p["in_bom"] = in_bom
    return p


# ---------------- passives ----------------
_RCODE = {}


def _yageo_code(val):
    # '100' -> 100RL, '4.7k' -> 4K7L, '22.1k' -> 22K1L, '60.4' -> 60R4L, '536k' -> 536KL, '1M' -> 1ML
    v = val.replace("Ω", "")
    mult = ""
    if v[-1] in "kKM":
        mult = v[-1].upper()
        v = v[:-1]
    else:
        mult = "R"
    if "." in v:
        a, b = v.split(".")
        return a + mult + b + "L"
    return v + mult + "L"


# values whose RC0402FR listing is pre-order only at LCSC (2026-12-07): same Yageo thick film, AC = automotive grade
R_AC = {"1.5M", "536k"}


# 2026-12-09 parts order (Ben): plain values bought as UNI-ROYAL JLC Basic (RB), 255k as Vishay (Yageo backordered)
R_VISHAY = {"255k": "CRCW0402255KFKED"}
# extra UNI-ROYAL 1 % values bought at LCSC (rev B add-on: 3.3k = rail B eFuse I_LIM, JLC Basic)
R_UNIROYAL = {"3.3k": ("0402WGF3301TCE", "C25890")}


def R(val, size="0402", note=""):
    if size == "0402" and val in RB_LCSC:
        p = RB(val)
        if note:
            p["description"] = p["description"].replace(" (JLC Basic)", ", %s (JLC Basic)" % note)
        return p
    if size == "0402" and val in R_VISHAY:
        return _fin(P("Device:R", val, "Resistor_SMD:R_0402_1005Metric", "https://www.vishay.com/docs/20035/dcrcwe3.pdf",
                      "Resistor %s 1%% 1/16 W 0402 thick film%s" % (val, (", " + note) if note else ""), "Vishay Dale", R_VISHAY[val]))
    if size == "0402" and val in R_UNIROYAL:
        mpn, LCSC[mpn] = R_UNIROYAL[val]
        return _fin(P("Device:R", val, "Resistor_SMD:R_0402_1005Metric", UNIROYAL_DS,
                      "Resistor %s 1%% 1/16 W 0402 thick film%s" % (val, (", " + note) if note else ""), "UNI-ROYAL", mpn))
    code = _yageo_code(val)
    mpn = ("AC%sFR-07%s" if (size == "0402" and val in R_AC) else "RC%sFR-07%s") % (size, code)
    fp = {"0402": "Resistor_SMD:R_0402_1005Metric", "0603": "Resistor_SMD:R_0603_1608Metric",
          "1206": "Resistor_SMD:R_1206_3216Metric"}[size]
    pw = {"0402": "1/16 W", "0603": "1/10 W", "1206": "1/4 W"}[size]
    return _fin(P("Device:R", val, fp, YAGEO_DS,
                  "Resistor %s 1%% %s %s thick film%s" % (val, pw, size, (", " + note) if note else ""), "Yageo", mpn))


# JLC Basic thick-film resistors (UNI-ROYAL 0402WGF, 1 %, 1/16 W; no type fee under Economic PCBA). Ben approved
# UniOhm for generic resistors; precision ones (eFuse dividers / ILM, buck feedback, VBAT_SENSE divider, shunt,
# CAN termination) stay Yageo via R(). Checked on jlcpcb.com 2026-12-07.
RB_LCSC = {"100": ("0402WGF1000TCE", "C25076"), "220": ("0402WGF2200TCE", "C25091"), "1k": ("0402WGF1001TCE", "C11702"),
           "10k": ("0402WGF1002TCE", "C25744"), "100k": ("0402WGF1003TCE", "C25741")}
UNIROYAL_DS = "https://www.lcsc.com/datasheet/lcsc_datasheet_2206010216_UNI-ROYAL-Uniroyal-Elec-0402WGF1001TCE_C11702.pdf"


def RB(val):
    mpn, lcsc = RB_LCSC[val]
    LCSC[mpn] = lcsc
    return _fin(P("Device:R", val, "Resistor_SMD:R_0402_1005Metric", UNIROYAL_DS,
                  "Resistor %s 1%% 1/16 W 0402 thick film (JLC Basic)" % val, "UNI-ROYAL", mpn))


_CAPS = {
    # key: (value, mpn, footprint, desc)
    "100n": ("100n", "GRM155R71H104KE14D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 100 nF 50 V X7R 0402"),
    "47p": ("47p", "GRM1555C1H470JA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 47 pF 50 V C0G 0402"),
    "10n": ("10n", "GRM155R71H103KA88D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 10 nF 50 V X7R 0402"),
    "4n7": ("4.7n", "GRM155R71H472KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 4.7 nF 50 V X7R 0402"),
    "3n3": ("3.3n", "GRM155R71H332KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 3.3 nF 50 V X7R 0402"),
    "2n2": ("2.2n", "GRM155R71H222KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 2.2 nF 50 V X7R 0402"),
    "1n": ("1n", "GRM155R71H102KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 1 nF 50 V X7R 0402"),
    # 2026-12-09 parts order: 1u 0603 and 22u 0805 bought as Samsung JLC Basic only (same or higher rating)
    "1u25": ("1u", "CL10A105KB8NNNC", "Capacitor_SMD:C_0603_1608Metric", "MLCC 1 uF 25 V X5R 0603 (JLC Basic)"),
    "10u25": ("10u", "GRM21BR61E106KA73L", "Capacitor_SMD:C_0805_2012Metric", "MLCC 10 uF 25 V X5R 0805"),
    "22u16": ("22u", "CL21A226MAQNNNE", "Capacitor_SMD:C_0805_2012Metric", "MLCC 22 uF 25 V X5R 0805 (JLC Basic)"),
    # JLC Basic part for low-voltage rails (5 V / servo); battery-voltage caps stay Murata >= 25 V (Ben's rule)
    # JLC Basic, low-voltage nets only (<= 6 V or small-signal nodes; never VBAT)
    "100nb": ("100n", "CL05B104KO5NNNC", "Capacitor_SMD:C_0402_1005Metric", "MLCC 100 nF 16 V X7R 0402 (JLC Basic)"),
    "1nb": ("1n", "0402B102K500NT", "Capacitor_SMD:C_0402_1005Metric", "MLCC 1 nF 50 V X7R 0402 (JLC Basic)"),
    "1u25b": ("1u", "CL10A105KB8NNNC", "Capacitor_SMD:C_0603_1608Metric", "MLCC 1 uF 25 V X5R 0603 (JLC Basic)"),
    "22u25b": ("22u", "CL21A226MAQNNNE", "Capacitor_SMD:C_0805_2012Metric", "MLCC 22 uF 25 V X5R 0805 (JLC Basic)"),
}
SAMSUNG_DS = "https://product.samsungsem.com/mlcc/%s.do"
FH_DS = "https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_FH--Guangdong-Fenghua-Advanced-Tech-0402B102K500NT_C1523.pdf"


def C(key):
    v, mpn, fp, d = _CAPS[key]
    if mpn.startswith("0402B"):
        return _fin(P("Device:C", v, fp, FH_DS, d, "FH (Guangdong Fenghua)", mpn))
    if mpn.startswith("CL"):
        return _fin(P("Device:C", v, fp, SAMSUNG_DS % mpn, d, "Samsung Electro-Mechanics", mpn))
    url = MURATA_DS % mpn[:-1]
    if mpn == "GRM188R61E105KA12D":
        url = url.replace("-01A-", "-01-")
    return _fin(P("Device:C", v, fp, url, d, "Murata", mpn))


def INDUCTOR(kind="5V"):
    if kind == "5V":
        return _fin(P("Device:L", "2.2u", "Inductor_SMD:L_Coilcraft_XxL4020", "https://www.coilcraft.com/pdfs/xfl4020.pdf",
                      "Power inductor 2.2 uH 20%, shielded 4x4x2.1 mm, DCR 23.5 mOhm max, Isat 3.1 A (10% drop), Irms 6 A",
                      "Coilcraft", "XFL4020-222MEC"))
    return _fin(P("Device:L", "2.2u", SERVO_L["fp"], SERVO_L["ds"], SERVO_L["desc"], "Coilcraft", SERVO_L["mpn"]))


SERVO_L = {"mpn": "XAL4020-222MEC", "fp": "Inductor_SMD:L_Coilcraft_XAL4020-XXX",
           "ds": "https://www.coilcraft.com/en-us/files/datasheet/XAL40xx",
           "desc": "Power inductor 2.2 uH 20%, shielded 4x4x2.1 mm, DCR 38.7 mOhm max, Isat 5.6 A (30% drop), Irms 4.0 A"}


def SHUNT():
    return _fin(P("Device:R", "10m", "Resistor_SMD:R_1206_3216Metric", "https://www.vishay.com/doc?30122",
                  "Current shunt 10 mOhm 1% 1 W 1206 power metal strip (Kelvin-route sense lines)", "Vishay Dale", "WSLP1206R0100FEA"))


LITTELFUSE_1812L = "https://www.littelfuse.com/products/polyswitch-resettable-ptcs/surface-mount/1812l/1812l050_30.aspx"


def PTC(kind):
    if kind == "L050/30":   # rev B review 2026-12-11: expansion VBAT limited to 0.5 A hold (battery eFuse budget)
        LCSC["1812L050/30PR"] = "C151168"
        return _fin(P("Device:Polyfuse", "1812L050/30", "Fuse:Fuse_1812_4532Metric", LITTELFUSE_1812L,
                      "PTC resettable fuse 0.5 A hold / 1.0 A trip, 30 V, 1812", "Littelfuse", "1812L050/30PR"))
    d = {
        "110/16X": ("MF-MSMF110/16X-2", "PTC resettable fuse 1.1 A hold / 2.2 A trip, 16 V, 1812"),
        "110/24X": ("MF-MSMF110/24X-2", "PTC resettable fuse 1.1 A hold / 2.2 A trip, 24 V (Imax 20 A), 1812"),
        "050/16X": ("MF-MSMF050/16X-2", "PTC resettable fuse 0.5 A hold / 1.0 A trip, 16 V, 1812"),
        # in stock at JLC (the X versions are not): same hold / trip, style-1 outline, fits the 1812 land
        "110/16": ("MF-MSMF110/16-2", "PTC resettable fuse 1.1 A hold / 2.2 A trip, 16 V, 1812"),
        "050": ("MF-MSMF050-2", "PTC resettable fuse 0.5 A hold / 1.0 A trip, 15 V, 1812 (5 V / 3.3 V rails only)"),
        "020/33X": ("MF-MSMF020/33X-2", "PTC resettable fuse 0.2 A hold / 0.4 A trip, 33 V, 1812"),
    }[kind]
    return _fin(P("Device:Polyfuse", "MF-MSMF" + kind, "Fuse:Fuse_1812_4532Metric", BOURNS_MSMF, d[1], "Bourns", d[0]))


_TVSD = {"SMF15A": "Vrwm 15 V, Vbr 16.7 V min, Vc 24.4 V @ 8.2 A",
         "SMF15CA": "Vrwm 15 V, Vbr 16.7 V min, Vc 24.4 V @ 8.2 A",
         "SMF9.0A": "Vrwm 9.0 V, Vbr 10.0 V min, Vc 15.4 V @ 13 A",
         "SMF5.0A": "Vrwm 5.0 V, Vbr 6.4 V min, Vc 9.2 V @ 21.7 A"}


def TVS(mpn):
    bi = mpn.endswith("CA")   # SMFxxCA = bidirectional (survives a reversed battery without conducting)
    return _fin(P("Device:D_TVS" if bi else "Device:D_Zener", mpn, "Diode_SMD:D_SOD-123F", LITTELFUSE_SMF,
                  "TVS diode %s 200 W SOD-123FL, %s, IEC 61000-4-2 30 kV contact"
                  % ("bidirectional" if bi else "unidirectional", _TVSD[mpn]), "Littelfuse", mpn))


# 2026-12-09 parts order: Wurth LEDs not at LCSC -> Lite-On LTST-C193 series / KENTO red
_LEDS_ALT = {"green": ("LTST-C193TGKT-5A", "LED green 0603", "Lite-On"), "red": ("KT-0603R", "LED red 0603", "Hubei KENTO Elec"),
             "blue": ("LTST-C193TBKT-5A", "LED blue 0603", "Lite-On"), "yellow": ("LTST-C193KSKT-5A", "LED yellow 0603", "Lite-On")}
_LEDS = {"green": ("150060VS75000", "LED green 0603"),
         "red": ("150060RS75000", "LED red 0603 (WL-SMCW)"),
         "blue": ("150060BS75000", "LED blue 0603 (WL-SMCW)"),
         "yellow": ("150060YS75000", "LED yellow 0603 (WL-SMCW)")}


def LED(color="green"):
    if color in _LEDS_ALT:
        mpn, d, mfr = _LEDS_ALT[color]
        return _fin(P("Device:LED", color, "LED_SMD:LED_0603_1608Metric",
                      "https://www.lcsc.com/product-detail/%s.html" % LCSC[mpn], d, mfr, mpn))
    mpn, d = _LEDS[color]
    return _fin(P("Device:LED", color, "LED_SMD:LED_0603_1608Metric",
                  "https://www.we-online.com/components/products/datasheet/%s.pdf" % mpn, d, "Wurth Elektronik", mpn))


def TP():
    return _fin(P("Connector:TestPoint", "TP", "TestPoint:TestPoint_Keystone_5019_Miniature",
                  "https://www.keyelco.com/userAssets/file/M65p55.pdf", "SMD miniature test point", "Keystone", "5019"))


def SJ():
    return _fin(P("Jumper:SolderJumper_2_Open", "SJ", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", "",
                  "Solder jumper, open (PCB copper, no part)", "N/A (PCB copper)", "N/A"), in_bom=False)


def HOLE():
    return _fin(P("Mechanical:MountingHole", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5", "",
                  "Mounting hole M2.5, NPTH 2.7 mm (PCB feature, no part)", "N/A (PCB feature)", "N/A"), in_bom=False)


def CONN(mpn, n):
    side = "Vertical" if mpn.startswith("BM") else "Horizontal"
    fp = "Connector_JST:JST_GH_%s_1x%02d-1MP_P1.25mm_%s" % (mpn, n, side)
    return _fin(P("Connector_Generic:Conn_01x%02d" % n, mpn, fp, JST_GH,
                  "JST GH 1.25 mm %d-pin %s SMD header" % (n, "top-entry" if side == "Vertical" else "side-entry"), "JST", mpn))


def XT30():
    return _fin(P("Connector_Generic:Conn_01x02", "XT30UPB-M", "Connector_AMASS:AMASS_XT30UPB-M_1x02_P5.0mm_Vertical",
                  "https://www.lcsc.com/datasheet/C428721.pdf",
                  "XT30 male vertical PCB battery connector, THT (pad 1 = -, pad 2 = +)", "Changzhou Amass", "XT30UPB-M"))


# ---------------- ICs ----------------
def TPS25947():
    return _fin(P("RocketX:TPS259470ARPW", "TPS259470ARPWR", "RocketX:TI_RPW0010A_VQFN-HR-10_2x2mm", TI % "tps25947",
                  "eFuse 2.7-23 V 5.5 A 28 mOhm, true reverse current blocking, adj. OVLO, auto-retry",
                  "Texas Instruments", "TPS259470ARPWR"))


def INA228():
    # 2026-12-09: INA228 out of stock everywhere until 2027 -> INA237 (same VSSOP-10 pinout; firmware: INA237 registers)
    return _fin(P("Sensor_Energy:INA228", "INA237AIDGSR", "Package_SO:VSSOP-10_3x3mm_P0.5mm", TI % "ina237",
                  "16-bit power/current monitor, I2C, 85 V (pin-compatible with INA228; no energy/charge registers)",
                  "Texas Instruments", "INA237AIDGSR"))


def TPS62163():
    return _fin(P("Regulator_Switching:TPS62163DSG", "TPS62163DSGR",
                  "RocketX:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_ThermalVias_0.3mm", TI % "tps62163",
                  "Buck converter 3-17 V in, fixed 5.0 V, 1 A, WSON-8", "Texas Instruments", "TPS62163DSGR"))


def TPS62130():
    return _fin(P("Regulator_Switching:TPS62130", "TPS62130RGTR",
                  "RocketX:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias_0.3mm", TI % "tps62130",
                  "Buck converter 3-17 V in, adj. 0.9-6 V, 3 A, VQFN-16", "Texas Instruments", "TPS62130RGTR"))


def TLV75533():
    return _fin(P("Regulator_Linear:TLV75533PDBV", "TLV75533PDBVR", "Package_TO_SOT_SMD:SOT-23-5", TI % "tlv755p",
                  "LDO 3.3 V 500 mA, SOT-23-5", "Texas Instruments", "TLV75533PDBVR"))


def LVC1G123():
    return _fin(P("74xGxx:74LVC1G123", "SN74LVC1G123DCUR", "Package_SO:VSSOP-8_2.3x2mm_P0.5mm", TI % "sn74lvc1g123",
                  "Retriggerable monostable multivibrator, Schmitt inputs, power-up reset, VSSOP-8",
                  "Texas Instruments", "SN74LVC1G123DCUR"))


def LVC2G08():
    return _fin(P("74xGxx:74LVC2G08", "SN74LVC2G08DCUR", "Package_SO:VSSOP-8_2.3x2mm_P0.5mm", TI % "sn74lvc2g08",
                  "Dual 2-input AND gate, 5 V tolerant inputs, VSSOP-8", "Texas Instruments", "SN74LVC2G08DCUR"))


def TCAN1044AV():
    return _fin(P("RocketX:TCAN1044AV_SOIC8", "TCAN1044AVDRQ1", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", TI % "tcan1044a-q1",
                  "CAN FD transceiver 5 V with VIO 1.7-5.5 V, SOIC-8", "Texas Instruments", "TCAN1044AVDRQ1"))


def ESD2CAN24():
    # 2026-12-09: ESD2CAN24 only from LCSC marketplace -> CAN FD version, same SOT-23 pinout
    return _fin(P("RocketX:ESD2CAN24DBZ", "ESD2CANFD24DBZRQ1", "Package_TO_SOT_SMD:SOT-23", TI % "esd2canfd24-q1",
                  "2-ch CAN FD bus ESD protection +-24 V, SOT-23 (pin-compatible with ESD2CAN24)", "Texas Instruments", "ESD2CANFD24DBZRQ1"))


def TPD4E05U06():
    return _fin(P("Power_Protection:TPD4E05U06DQA", "TPD4E05U06DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm", TI % "tpd4e05u06",
                  "4-ch ESD protection 5.5 V, IEC 61000-4-2 +-12 kV contact, USON-10", "Texas Instruments", "TPD4E05U06DQAR"))


def TPD1E10B06():
    return _fin(P("RocketX:TPD1E10B06DPY", "TPD1E10B06DPYR", "Package_SON:Texas_DPY0002A_0.6x1mm_P0.65mm", TI % "tpd1e10b06",
                  "1-ch bidirectional ESD protection 5.5 V, IEC 61000-4-2 +-30 kV contact, 0402", "Texas Instruments", "TPD1E10B06DPYR"))


# ---------------- core board ----------------
def TP_PAD():
    return _fin(P("Connector:TestPoint", "TP", "TestPoint:TestPoint_Pad_D1.0mm", "",
                  "Test pad 1.0 mm (PCB copper, no part)", "N/A (PCB copper)", "N/A"), in_bom=False)


def SOLDER_PAD():
    return _fin(P("Connector:TestPoint", "PAD", "TestPoint:TestPoint_Pad_D2.0mm", "",
                  "Solder pad 2.0 mm for a wire (PCB copper, no part)", "N/A (PCB copper)", "N/A"), in_bom=False)


def STRAP_HOLE():
    p = _fin(P("Mechanical:MountingHole", "STRAP", "MountingHole:MountingHole_3.2mm_M3", "",
                  "Hole 3.2 mm for the Teensy clamp strap / cable tie (PCB feature, no part)", "N/A (PCB feature)", "N/A"),
                in_bom=False)
    # 2026-12-08 (core layout): not on the board. Machined-pin sockets hold the Teensy with > 10x margin at 20 g,
    # and the holes cost the space of a whole functional block on the Ø70 board. The part stays in the
    # schematic so the strap can come back by setting on_board again.
    p["on_board"] = False
    return p


def PTC0805():
    return _fin(P("Device:Polyfuse", "MF-PSMF020X", "Fuse:Fuse_0805_2012Metric", "https://www.bourns.com/docs/Product-Datasheets/mf-psmf.pdf",
                  "PTC resettable fuse 0.2 A hold / 0.4 A trip, 9 V, 0805", "Bourns", "MF-PSMF020X-2"))


def TPS2116():
    return _fin(P("Power_Management:TPS2116DRL", "TPS2116DRLR", "Package_TO_SOT_SMD:SOT-583-8", TI % "tps2116",
                  "Power mux 1.6-5.5 V, 2.5 A, priority / manual switchover, SOT-583-8", "Texas Instruments", "TPS2116DRLR"))


def TPS7A2033():
    return _fin(P("RocketX:TPS7A2033PDBV", "TPS7A2033PDBVR", "Package_TO_SOT_SMD:SOT-23-5", TI % "tps7a20",
                  "LDO 3.3 V 300 mA, ultra-low noise 7 uVrms, SOT-23-5", "Texas Instruments", "TPS7A2033PDBVR"))


def TCA9535():
    return _fin(P("Interface_Expansion:TCA9535PWR", "TCA9535PWR", "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", TI % "tca9535",
                  "16-bit I2C GPIO expander with interrupt, 1.65-5.5 V, TSSOP-24", "Texas Instruments", "TCA9535PWR"))


def AO3400A():
    return _fin(P("Transistor_FET:AO3400A", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "https://www.aosmd.com/res/datasheets/AO3400A.pdf",
                  "N-MOSFET 30 V 5.7 A, Rds(on) < 48 mOhm @ Vgs 2.5 V, SOT-23", "Alpha & Omega Semiconductor", "AO3400A"))


def D1N4148W():
    return _fin(P("Diode:1N4148W", "1N4148W", "Diode_SMD:D_SOD-123", "https://www.diodes.com/assets/Datasheets/ds30086.pdf",
                  "Switching diode 100 V 300 mA, SOD-123", "Diodes Incorporated", "1N4148W-7-F"))


def BUZZER():
    return _fin(P("Device:Buzzer", "MLT-8530", "RocketX:Buzzer_Huawha_MLT-8530_8.5x8.5mm",
                  "https://www.ickey.cn/static-pf/datasheet/d7/71/ec7a/d7/bbdf37929c805ce80b6f8f3895f74d07.pdf",
                  "Magnetic buzzer (transducer) 3.6 V, 16 Ohm coil, 2.7 kHz drive, 85 mA, 8.5x8.5x3 mm SMD",
                  "Jiangsu Huawha (Huaneng)", "MLT-8530"))


def TEENSY41():
    return _fin(P("RocketX:Teensy41", "Teensy 4.1", "RocketX:Teensy41_Socket_2x24_P2.54mm_W15.24mm",
                  "https://www.pjrc.com/store/teensy41.html",
                  "PJRC Teensy 4.1 (i.MX RT1062 600 MHz), no headers; fit 2x Mill-Max 350-10-124-00-006000 round-pin headers",
                  "SparkFun Electronics / PJRC", "DEV-16771"))


def MM_SOCKET():
    p = _fin(P("RocketX:BOM_ITEM", "315-43-124-41-001000", "",
               "https://www.mill-max.com/products/interconnect/machined-pin-socket/315/41-001000/315-43-124-41-001000",
               "Socket strip 1x24 2.54 mm, low-profile machined pin, solder tail, accepts 0.38-0.64 mm round leads "
               "(holes are part of the Teensy footprint)", "Mill-Max", "315-43-124-41-001000"))
    p["on_board"] = False
    return p


def MM_HEADER():
    p = _fin(P("RocketX:BOM_ITEM", "350-10-124-00-006000", "",
               "https://www.mill-max.com/products/interconnect/machined-pin-header/350/00-006000/350-10-124-00-006000",
               "Pin header 1x24 2.54 mm, machined round 0.46 mm pin head, mates with 315 socket; solder to the Teensy",
               "Mill-Max", "350-10-124-00-006000"))
    p["on_board"] = False
    return p


def W25N02():
    p = _fin(P("RocketX:BOM_ITEM", "W25N02KVZEIR", "",
               "https://www.winbond.com/hq/support/documentation/downloadV2022.jsp?__locale=en&xmlPath=/support/resources/.content/item/DA00-W25N02KV.html&level=1",
               "2 Gbit SPI/QSPI SLC NAND flash, 8-bit ECC, WSON-8 8x6 mm; soldered to the Teensy 4.1 bottom large QSPI pads "
               "(not on this PCB), LittleFS_QPINAND", "Winbond", "W25N02KVZEIR"))
    p["on_board"] = False
    return p


# ---------------- core sensors (datasheet facts checked 2026-12-06) ----------------
ICM_DS = ("https://d17t6iyxenbwp1.cloudfront.net/s3fs-public/2026-04/ds-000577-icm-45686-datasheet.pdf"
          "?VersionId=SUabQ6qpCrJXmv12C9zjU5NEUkJD28Tv")
MS5607_DS = ("https://www.te.com/commerce/DocumentDelivery/DDEController?Action=srchrtrv&DocNm=MS5607-02BA03"
             "&DocType=Data%20Sheet&DocLang=English&DocFormat=pdf&PartCntxt=MS560702BA03-50")
LCSC.update({"ICM-45686": "C22459454", "BMI088": "C194919", "BMP581": "C5362283", "MS560702BA03-50": "C97627"})


def ICM45686():
    return _fin(P("RocketX:ICM-45686", "ICM-45686", "RocketX:TDK_LGA-14_3x2.5mm_P0.5mm_ICM-45686", ICM_DS,
                  "6-axis IMU, accel +-32 g, gyro +-4000 dps, SPI 24 MHz, LGA-14 3x2.5 mm", "TDK InvenSense", "ICM-45686"))


def BMI088():
    return _fin(P("RocketX:BMI088", "BMI088", "RocketX:Bosch_LGA-16_3x4.5mm_P0.5mm_BMI088",
                  "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi088-ds001.pdf",
                  "6-axis IMU, accel +-24 g, gyro +-2000 dps, separate accel/gyro SPI, LGA-16 3x4.5 mm",
                  "Bosch Sensortec", "BMI088"))


def ADXL375():
    return _fin(P("RocketX:ADXL375", "ADXL375BCCZ", "RocketX:ADI_LGA-14_3x5mm_P0.8mm_ADXL375",
                  "https://www.analog.com/media/en/technical-documentation/data-sheets/ADXL375.pdf",
                  "3-axis accelerometer +-200 g, SPI 5 MHz, LGA-14 3x5 mm", "Analog Devices", "ADXL375BCCZ"))


def BMP581():
    return _fin(P("RocketX:BMP581", "BMP581", "RocketX:Bosch_LGA-10_2x2mm_P0.5mm_BMP581",
                  "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp581-ds004.pdf",
                  "Barometric pressure sensor 30-125 kPa, +-0.4 Pa noise, SPI 12 MHz, LGA-10 2x2 mm", "Bosch Sensortec", "BMP581"))


def MS5607():
    return _fin(P("Sensor_Pressure:MS5607-02BA", "MS560702BA03-50", "RocketX:TE_MS5607-02BA03_5x3mm_P1.25mm", MS5607_DS,
                  "Barometric pressure sensor 1-120 kPa, 24-bit ADC, SPI 20 MHz, 5x3 mm SMD with steel cap",
                  "TE Connectivity", "MS560702BA03-50"))


# ---------------- RF board (datasheet facts checked 2026-12-06) ----------------
LCSC.update({"MAX-M10S-00B": "C4153167", "E28-2G4M20S": "C411311", "MMC5983MA": "C404329",
             "1461530100": "C152350", "ESD101-B1-02ELS E6327": "C535144", "U.FL-R-SMT-1(10)": "C88373",
             "W25N02KVZEIR": "C17626844", "RC0402JR-070RL": "C60485", "LQG15HS27NJ02D": "C12669",
             "SN74LVC1G02DBVR": "C16360", "BLM18PG221SN1D": "C80165", "GRM1555C1H470JA01D": "C76970", "GRM155R71H103KA88D": "C77019"})


def R0(dnp_note=""):
    return _fin(P("Device:R", "0", "Resistor_SMD:R_0402_1005Metric", YAGEO_DS,
                  "Resistor 0 Ohm jumper 0402 (RF path select%s)" % dnp_note, "Yageo", "RC0402JR-070RL"))


def FERRITE():
    return _fin(P("Device:FerriteBead", "220R@100M", "Inductor_SMD:L_0603_1608Metric",
                  "https://www.murata.com/en-us/products/productdata/8796738650142/ENFA0003.pdf",
                  "Ferrite bead 220 Ohm @ 100 MHz, 1.4 A, DCR 0.1 Ohm max, 0603 (GNSS supply filter)",
                  "Murata", "BLM18PG221SN1D"))


def L27N():
    return _fin(P("Device:L", "27n", "Inductor_SMD:L_0402_1005Metric",
                  "https://pim.murata.com/en-global/pim/details/?partNum=LQG15HS27NJ02%23",
                  "RF inductor 27 nH 5% 0402 multilayer (GNSS bias-T, >500 Ohm at L1)", "Murata", "LQG15HS27NJ02D"))


def MAXM10S():
    return _fin(P("RF_GPS:MAX-M10S", "MAX-M10S-00B", "RF_GPS:ublox_MAX",
                  "https://content.u-blox.com/sites/default/files/MAX-M10S_DataSheet_UBX-20035208.pdf",
                  "u-blox M10 GNSS module, 4 constellations concurrent, UART/I2C, LCC-18 9.7x10.1 mm", "u-blox", "MAX-M10S-00B"))


def GNSS_PATCH():
    return _fin(P("RocketX:Antenna_1pin", "CGGBP.18.4.A.02", "RocketX:Antenna_Taoglas_CGGBP.18.4.A.02",
                  "https://www.taoglas.com/datasheets/CGGBP.18.4.A.02.pdf",
                  "Passive ceramic GNSS patch 18x18x4 mm, GPS/GLONASS/Galileo/BeiDou L1, 50 Ohm, pin feed",
                  "Taoglas", "CGGBP.18.4.A.02"))


def UFL():
    return _fin(P("Connector:Conn_Coaxial", "U.FL", "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",
                  "https://www.hirose.com/api/v1/series/U.FL/documents/product_series_catalog/content?lang=EN",
                  "U.FL (MHF1) receptacle 50 Ohm SMT, 6 GHz", "Hirose", "U.FL-R-SMT-1(10)"))


def ESD101():
    return _fin(P("RocketX:ESD_1line", "ESD101-B1", "Diode_SMD:D_0201_0603Metric",
                  "https://www.infineon.com/assets/row/public/documents/24/49/infineon-esd101-b1-datasheet-en.pdf",
                  "RF ESD diode bidirectional 5.5 V, 0.2 pF max, IEC 61000-4-2 +-12 kV contact, 0201",
                  "Infineon", "ESD101-B1-02ELS E6327"))


def E28():
    return _fin(P("RocketX:E28-2G4M20S", "E28-2G4M20S", "RocketX:Ebyte_E28-2G4M20S",
                  "https://www.cdebyte.com/pdf-down.aspx?id=3657",
                  "2.4 GHz SX1281 module with PA/LNA, 20 dBm, SPI, IPEX antenna connector, 26.5x15 mm",
                  "Chengdu Ebyte", "E28-2G4M20S"))


def LVC1G02():
    return _fin(P("74xGxx:74LVC1G02", "SN74LVC1G02DBVR", "Package_TO_SOT_SMD:SOT-23-5", TI % "sn74lvc1g02",
                  "Single 2-input NOR gate, 5 V tolerant inputs, SOT-23-5", "Texas Instruments", "SN74LVC1G02DBVR"))


def ANT24():
    p = _fin(P("RocketX:BOM_ITEM", "1461530100", "", "https://www.molex.com/en-us/products/part-detail/1461530100",
               "2.4/5 GHz flexible PCB antenna, adhesive, 100 mm 1.13 mm coax with MHF1/U.FL plug; mount on the bay wall, "
               "plug into the E28 IPEX connector", "Molex", "1461530100"))
    p["on_board"] = False
    return p


def MMC5983MA():
    return _fin(P("RocketX:MMC5983MA", "MMC5983MA", "RocketX:Memsic_LGA-16_3x3mm_P0.5mm_MMC5983MA",
                  "https://www.memsic.com/Public/Uploads/uploadfile/files/20220119/MMC5983MADatasheetRevA.pdf",
                  "3-axis magnetometer +-8 G, 18-bit, I2C 0x30 / SPI, LGA-16 3x3 mm", "Memsic", "MMC5983MA"))
