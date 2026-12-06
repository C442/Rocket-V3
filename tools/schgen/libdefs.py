"""All RocketX custom symbols (shared by every board project)."""
import symgen
import parts as P


def custom_symbols():
    S = symgen.box_symbol
    tps = P.TPS25947()
    tcan = P.TCAN1044AV()
    esd = P.ESD2CAN24()
    tpd1 = P.TPD1E10B06()

    def props(p, kw):
        return {"Footprint": p["footprint"], "Datasheet": p["datasheet"], "Description": p["description"],
                "Manufacturer": p["manufacturer"], "MPN": p["mpn"], "LCSC": p.get("lcsc", ""), "ki_keywords": kw}
    return [
        S("TPS259470ARPW", "U", props(tps, "eFuse hot swap reverse blocking ORing"),
          left=[("5", "IN", "power_in"), None, ("1", "EN/UVLO", "input"), ("2", "OVLO", "input")],
          right=[("6", "OUT", "passive"), None, ("4", "~{FLT}", "open_collector"), ("3", "AUXOFF", "open_collector")],
          bottom=[("7", "DVDT", "passive"), ("10", "ITIMER", "passive"), ("9", "ILM", "passive"), ("8", "GND", "power_in")],
          width=17.78),
        S("TCAN1044AV_SOIC8", "U", props(tcan, "CAN FD transceiver VIO"),
          left=[("1", "TXD", "input"), ("4", "RXD", "output"), None, ("8", "STB", "input")],
          right=[("7", "CANH", "bidirectional"), None, ("6", "CANL", "bidirectional"), None],
          top=[("3", "VCC", "power_in"), ("5", "VIO", "power_in")], bottom=[("2", "GND", "power_in")], width=15.24),
        S("ESD2CAN24DBZ", "D", props(esd, "ESD TVS CAN"),
          left=[("1", "IO1", "passive"), ("2", "IO2", "passive")], bottom=[("3", "GND", "passive")], width=7.62),
        S("TPD1E10B06DPY", "D", props(tpd1, "ESD TVS bidirectional"),
          left=[("1", "IO", "passive")], bottom=[("2", "IO(GND)", "passive")], width=7.62),
    ]


