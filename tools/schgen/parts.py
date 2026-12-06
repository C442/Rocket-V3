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
    "BM15B-GHS-TBT": "C20089180",
    "SM02B-GHS-TB": "C189893",
    "SM03B-GHS-TB": "C514175",
    "SM04B-GHS-TB": "C20584968",
    "SM06B-GHS-TB": "C133065",
    "SM14B-GHS-TB": "C265343",
    "ESD2CAN24DBZRQ1": "C5736151",
    "INA228AIDGSR": "C2887910",
    "SN74LVC2G08DCUR": "C91875",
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
    "SMF9.0A": "C1973343",
    "SMF5.0A": "C151296",
    "WSLP1206R0100FEA": "C844910",
    "XFL4020-222MEC": "C122469",
    "XAL4020-222MEC": "C3151182",
    "XT30PW-M": "C431092",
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


def R(val, size="0402", note=""):
    code = _yageo_code(val)
    mpn = "RC%sFR-07%s" % (size, code)
    fp = {"0402": "Resistor_SMD:R_0402_1005Metric", "0603": "Resistor_SMD:R_0603_1608Metric"}[size]
    pw = {"0402": "1/16 W", "0603": "1/10 W"}[size]
    return _fin(P("Device:R", val, fp, YAGEO_DS,
                  "Resistor %s 1%% %s %s thick film%s" % (val, pw, size, (", " + note) if note else ""), "Yageo", mpn))


_CAPS = {
    # key: (value, mpn, footprint, desc)
    "100n": ("100n", "GRM155R71H104KE14D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 100 nF 50 V X7R 0402"),
    "10n": ("10n", "GRM155R71H103KA88D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 10 nF 50 V X7R 0402"),
    "4n7": ("4.7n", "GRM155R71H472KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 4.7 nF 50 V X7R 0402"),
    "3n3": ("3.3n", "GRM155R71H332KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 3.3 nF 50 V X7R 0402"),
    "2n2": ("2.2n", "GRM155R71H222KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 2.2 nF 50 V X7R 0402"),
    "1n": ("1n", "GRM155R71H102KA01D", "Capacitor_SMD:C_0402_1005Metric", "MLCC 1 nF 50 V X7R 0402"),
    "1u25": ("1u", "GRM188R61E105KA12D", "Capacitor_SMD:C_0603_1608Metric", "MLCC 1 uF 25 V X5R 0603"),
    "10u25": ("10u", "GRM21BR61E106KA73L", "Capacitor_SMD:C_0805_2012Metric", "MLCC 10 uF 25 V X5R 0805"),
    "22u16": ("22u", "GRM21BR61C226ME44L", "Capacitor_SMD:C_0805_2012Metric", "MLCC 22 uF 16 V X5R 0805"),
}


def C(key):
    v, mpn, fp, d = _CAPS[key]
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


def PTC(kind):
    d = {
        "110/16X": ("MF-MSMF110/16X-2", "PTC resettable fuse 1.1 A hold / 2.2 A trip, 16 V, 1812"),
        "110/24X": ("MF-MSMF110/24X-2", "PTC resettable fuse 1.1 A hold / 2.2 A trip, 24 V (Imax 20 A), 1812"),
        "050/16X": ("MF-MSMF050/16X-2", "PTC resettable fuse 0.5 A hold / 1.0 A trip, 16 V, 1812"),
        "020/33X": ("MF-MSMF020/33X-2", "PTC resettable fuse 0.2 A hold / 0.4 A trip, 33 V, 1812"),
    }[kind]
    return _fin(P("Device:Polyfuse", "MF-MSMF" + kind, "Fuse:Fuse_1812_4532Metric", BOURNS_MSMF, d[1], "Bourns", d[0]))


_TVSD = {"SMF15A": "Vrwm 15 V, Vbr 16.7 V min, Vc 24.4 V @ 8.2 A",
         "SMF9.0A": "Vrwm 9.0 V, Vbr 10.0 V min, Vc 15.4 V @ 13 A",
         "SMF5.0A": "Vrwm 5.0 V, Vbr 6.4 V min, Vc 9.2 V @ 21.7 A"}


def TVS(mpn):
    return _fin(P("Device:D_Zener", mpn, "Diode_SMD:D_SOD-123F", LITTELFUSE_SMF,
                  "TVS diode unidirectional 200 W SOD-123FL, %s, IEC 61000-4-2 30 kV contact" % _TVSD[mpn], "Littelfuse", mpn))


def LED():
    return _fin(P("Device:LED", "green", "LED_SMD:LED_0603_1608Metric",
                  "https://www.we-online.com/components/products/datasheet/150060VS75000.pdf",
                  "LED green 0603", "Wurth Elektronik", "150060VS75000"))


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
    return _fin(P("Connector_Generic:Conn_01x02", "XT30PW-M", "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
                  "https://www.tme.eu/Document/6eb2005a51a52592b3f19e8a450c54c8/XT30PW-M.pdf",
                  "XT30 male right-angle PCB battery connector (pad 1 = -, pad 2 = +)", "Changzhou Amass", "XT30PW-M"))


# ---------------- ICs ----------------
def TPS25947():
    return _fin(P("RocketX:TPS259470ARPW", "TPS259470ARPWR", "RocketX:TI_RPW0010A_VQFN-HR-10_2x2mm", TI % "tps25947",
                  "eFuse 2.7-23 V 5.5 A 28 mOhm, true reverse current blocking, adj. OVLO, auto-retry",
                  "Texas Instruments", "TPS259470ARPWR"))


def INA228():
    return _fin(P("Sensor_Energy:INA228", "INA228AIDGSR", "Package_SO:VSSOP-10_3x3mm_P0.5mm", TI % "ina228",
                  "20-bit power/energy/charge monitor, I2C, 85 V", "Texas Instruments", "INA228AIDGSR"))


def TPS62163():
    return _fin(P("Regulator_Switching:TPS62163DSG", "TPS62163DSGR",
                  "Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_ThermalVias", TI % "tps62163",
                  "Buck converter 3-17 V in, fixed 5.0 V, 1 A, WSON-8", "Texas Instruments", "TPS62163DSGR"))


def TPS62130():
    return _fin(P("Regulator_Switching:TPS62130", "TPS62130RGTR",
                  "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias", TI % "tps62130",
                  "Buck converter 3-17 V in, adj. 0.9-6 V, 3 A, VQFN-16", "Texas Instruments", "TPS62130RGTR"))


def TLV75533():
    return _fin(P("Regulator_Linear:TLV75533PDBV", "TLV75533PDBVR", "Package_TO_SOT_SMD:SOT-23-5", TI % "tlv755p",
                  "LDO 3.3 V 500 mA, SOT-23-5", "Texas Instruments", "TLV75533PDBVR"))


def LVC2G08():
    return _fin(P("74xGxx:74LVC2G08", "SN74LVC2G08DCUR", "Package_SO:VSSOP-8_2.3x2mm_P0.5mm", TI % "sn74lvc2g08",
                  "Dual 2-input AND gate, 5 V tolerant inputs, VSSOP-8", "Texas Instruments", "SN74LVC2G08DCUR"))


def TCAN1044AV():
    return _fin(P("RocketX:TCAN1044AV_SOIC8", "TCAN1044AVDRQ1", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", TI % "tcan1044a-q1",
                  "CAN FD transceiver 5 V with VIO 1.7-5.5 V, SOIC-8", "Texas Instruments", "TCAN1044AVDRQ1"))


def ESD2CAN24():
    return _fin(P("RocketX:ESD2CAN24DBZ", "ESD2CAN24DBZRQ1", "Package_TO_SOT_SMD:SOT-23", TI % "esd2can24-q1",
                  "2-ch CAN bus ESD protection +-24 V, IEC 61000-4-2 +-30 kV contact, SOT-23", "Texas Instruments", "ESD2CAN24DBZRQ1"))


def TPD4E05U06():
    return _fin(P("Power_Protection:TPD4E05U06DQA", "TPD4E05U06DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm", TI % "tpd4e05u06",
                  "4-ch ESD protection 5.5 V, IEC 61000-4-2 +-12 kV contact, USON-10", "Texas Instruments", "TPD4E05U06DQAR"))


def TPD1E10B06():
    return _fin(P("RocketX:TPD1E10B06DPY", "TPD1E10B06DPYR", "Package_SON:Texas_DPY0002A_0.6x1mm_P0.65mm", TI % "tpd1e10b06",
                  "1-ch bidirectional ESD protection 5.5 V, IEC 61000-4-2 +-30 kV contact, 0402", "Texas Instruments", "TPD1E10B06DPYR"))
