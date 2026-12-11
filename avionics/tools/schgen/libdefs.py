"""All RocketX custom symbols (shared by every board project)."""
import symgen
import parts as P


# Teensy 4.1 edge pins -> function names (PJRC card rev4); pad numbers from fpgen.teensy_pad
TEENSY_FUNC = {
    0: "RX1/CRX2/CS1", 1: "TX1/CTX2/MISO1", 2: "PWM", 3: "PWM", 4: "PWM", 5: "PWM", 6: "PWM", 7: "RX2/PWM", 8: "TX2/PWM",
    9: "PWM", 10: "CS/PWM", 11: "MOSI/PWM", 12: "MISO/PWM", 13: "SCK/LED/PWM", 14: "TX3/A0", 15: "RX3/A1",
    16: "RX4/SCL1/A2", 17: "TX4/SDA1/A3", 18: "SDA/A4", 19: "SCL/A5", 20: "TX5/A6", 21: "RX5/A7", 22: "CTX1/A8/PWM",
    23: "CRX1/A9/PWM", 24: "TX6/SCL2/A10", 25: "RX6/SDA2/A11", 26: "MOSI1/A12", 27: "SCK1/A13", 28: "RX7/PWM",
    29: "TX7/PWM", 30: "CRX3", 31: "CTX3", 32: "", 33: "PWM", 34: "RX8", 35: "TX8", 36: "CS/PWM", 37: "CS/PWM",
    38: "CS1/A14", 39: "MISO1/A15", 40: "A16", 41: "A17"}


def teensy_pads():
    """Teensy pin label -> list of footprint pad numbers."""
    import fpgen
    m = {}
    for side, col in (("L", fpgen.TEENSY_LEFT), ("R", fpgen.TEENSY_RIGHT)):
        for i, lab in enumerate(col):
            m.setdefault(lab, []).append(fpgen.teensy_pad((side, i)))
    return m


def custom_symbols():
    S = symgen.box_symbol
    tps = P.TPS25947()
    tcan = P.TCAN1044AV()
    esd = P.ESD2CAN24()
    tpd1 = P.TPD1E10B06()

    def props(p, kw):
        return {"Footprint": p["footprint"], "Datasheet": p["datasheet"], "Description": p["description"],
                "Manufacturer": p["manufacturer"], "MPN": p["mpn"], "LCSC": p.get("lcsc", ""), "ki_keywords": kw}
    tp = teensy_pads()
    teensy = P.TEENSY41()
    tps7 = P.TPS7A2033()

    def tpin(n):
        f = TEENSY_FUNC[n]
        return (tp[str(n)][0], "D%d%s" % (n, (" " + f) if f else ""), "bidirectional")
    return [
        S("Teensy41", "U", props(teensy, "Teensy 4.1 PJRC iMXRT1062 module"),
          left=[tpin(n) for n in range(0, 21)], right=[tpin(n) for n in range(21, 42)],
          top=[(tp["VIN"][0], "VIN", "power_in"), (",".join(tp["3.3V"]), "3.3V", "power_out")],
          bottom=[(",".join(tp["GND"]), "GND", "power_in")], width=50.8),
        S("TPS7A2033PDBV", "U", props(tps7, "LDO low noise 3.3V"),
          left=[("1", "IN", "power_in"), ("3", "EN", "input")], right=[("5", "OUT", "power_out"), ("4", "NC", "no_connect")],
          bottom=[("2", "GND", "power_in")], width=12.7),
        S("ICM-45686", "U", props(P.ICM45686(), "IMU 6-axis TDK"),
          left=[("14", "AP_SDI", "input"), ("13", "AP_SCLK", "input"), ("12", "AP_CS", "input"), ("1", "AP_SDO", "bidirectional"),
                None, ("2", "RESV", "no_connect"), ("3", "RESV", "no_connect")],
          right=[("4", "INT1", "output"), ("9", "INT2/FSYNC", "bidirectional"), None, None, None,
                 ("10", "RESV", "no_connect"), ("11", "RESV", "no_connect")],
          top=[("8", "VDD", "power_in"), ("5", "VDDIO", "power_in")], bottom=[("6", "GND", "power_in"), ("7", "RESV", "no_connect")],
          width=20.32),
        S("BMI088", "U", props(P.BMI088(), "IMU 6-axis Bosch accelerometer gyroscope"),
          left=[("8", "SCK", "input"), ("9", "SDI", "input"), ("15", "SDO1", "bidirectional"), ("10", "SDO2", "bidirectional"),
                ("14", "CSB1", "input"), ("5", "CSB2", "input"), ("7", "PS", "input")],
          right=[("16", "INT1", "bidirectional"), ("1", "INT2", "bidirectional"), ("12", "INT3", "bidirectional"),
                 ("13", "INT4", "bidirectional")],
          top=[("3", "VDD", "power_in"), ("11", "VDDIO", "power_in")],
          bottom=[("4", "GNDA", "power_in"), ("6", "GNDIO", "power_in"), ("2", "NC(GND)", "passive")], width=20.32),
        S("ADXL375", "U", props(P.ADXL375(), "accelerometer high-g ADI"),
          left=[("14", "SCLK", "input"), ("13", "SDI", "input"), ("12", "SDO", "bidirectional"), ("7", "~{CS}", "input")],
          right=[("8", "INT1", "output"), ("9", "INT2", "output"), ("3", "RES(VS)", "passive"), ("11", "RES(GND)", "passive"),
                 ("10", "NC", "no_connect")],
          top=[("6", "VS", "power_in"), ("1", "VDDIO", "power_in")], bottom=[("2,4,5", "GND", "power_in")], width=20.32),
        S("BMP581", "U", props(P.BMP581(), "barometer pressure Bosch"),
          left=[("2", "SCK", "input"), ("4", "SDI", "input"), ("5", "SDO", "bidirectional"), ("6", "CSB", "input")],
          right=[("7", "INT", "output")],
          top=[("10", "VDD", "power_in"), ("1", "VDDIO", "power_in")], bottom=[("3,8,9", "VSS", "power_in")], width=20.32),
        S("E28-2G4M20S", "U", props(P.E28(), "SX1280 SX1281 2.4GHz LoRa FLRC module PA LNA"),
          left=[("6", "NSS", "input"), ("5", "SCK", "input"), ("4", "MOSI", "input"), ("3", "MISO", "output"),
                None, ("11", "NRESET", "input"), ("9", "TX_EN", "input"), ("8", "RX_EN", "input")],
          right=[("12", "BUSY", "output"), ("13", "DIO1", "bidirectional"), ("14", "DIO2", "bidirectional"),
                 ("15", "DIO3", "bidirectional")],
          top=[("1", "VCC", "power_in")], bottom=[("2,7,10,16", "GND", "power_in")], width=20.32),
        S("MMC5983MA", "U", props(P.MMC5983MA(), "magnetometer compass Memsic"),
          left=[("16", "SDA/SDI", "bidirectional"), ("1", "SCL/SCK", "input"), ("4", "~{CS}", "input"), ("5", "SDO", "output")],
          right=[("15", "INT", "output"), ("10", "CAP", "passive"), None, ("3", "NC", "no_connect"), ("6", "NC", "no_connect"),
                 ("7", "NC", "no_connect"), ("8", "NC", "no_connect"), ("12", "NC", "no_connect"), ("14", "NC", "no_connect")],
          top=[("2", "VDD", "power_in"), ("13", "VDDIO", "power_in")], bottom=[("9,11", "GND", "power_in")], width=20.32),
        S("Antenna_1pin", "AE", props(P.GNSS_PATCH(), "antenna patch GNSS"), left=[("1", "FEED", "passive")], width=10.16),
        S("ESD_1line", "D", {"Description": "single-line bidirectional ESD diode"},
          left=[("1", "IO", "passive")], bottom=[("2", "GND", "passive")], width=7.62),
        S("BOM_ITEM", "BOM", {"Description": "BOM-only item (no schematic pins)"}, width=12.7),
        S("TPS259470ARPW", "U", props(tps, "eFuse hot swap reverse blocking ORing"),
          left=[("5", "IN", "power_in"), None, ("1", "EN/UVLO", "input"), ("2", "OVLO", "input")],
          right=[("6", "OUT", "passive"), None, ("4", "~{FLT}", "open_collector"), ("3", "AUXOFF", "open_collector")],
          bottom=[("7", "DVDT", "passive"), ("10", "ITIMER", "passive"), ("9", "ILM", "passive"), ("8", "GND", "power_in")],
          width=17.78),
        S("TCAN1044AV_SOIC8", "U", props(tcan, "CAN FD transceiver VIO"),
          left=[("1", "TXD", "input"), ("4", "RXD", "output"), None, ("8", "STB", "input")],
          right=[("7", "CANH", "bidirectional"), None, ("6", "CANL", "bidirectional"), None],
          top=[("3", "VCC", "power_in"), ("5", "VIO", "power_in")], bottom=[("2", "GND", "power_in")], width=15.24),
        S("ESD2CAN24DBZ", "D", dict(props(esd, "ESD TVS CAN"), Value=esd["mpn"]),
          left=[("1", "IO1", "passive"), ("2", "IO2", "passive")], bottom=[("3", "GND", "passive")], width=7.62),
        S("TPD1E10B06DPY", "D", props(tpd1, "ESD TVS bidirectional"),
          left=[("1", "IO", "passive")], bottom=[("2", "IO(GND)", "passive")], width=7.62),
    ]


