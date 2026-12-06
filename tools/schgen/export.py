"""ERC + PDF + BOM export via kicad-cli."""
import json, os, subprocess, sys
import build
K = r"C:\Users\liesb\AppData\Local\Programs\KiCad\9.0\bin\kicad-cli.exe"
SCH = os.path.join(build.OUT, "power_io.kicad_sch")
O = os.path.join(build.OUT, "output")


def run(*a):
    subprocess.run([K, *a], check=True, capture_output=True)


def main():
    run("sch", "erc", "--format", "json", "--severity-all", "-o", os.path.join(O, "erc.json"), SCH)
    run("sch", "erc", "--severity-all", "-o", os.path.join(O, "power_io_erc.rpt"), SCH)
    d = json.load(open(os.path.join(O, "erc.json")))
    v = [(s["path"], x["severity"], x["description"]) for s in d["sheets"] for x in s["violations"]]
    print("ERC violations:", len(v))
    for x in v:
        print("  ", x)
    run("sch", "export", "pdf", "-o", os.path.join(O, "power_io_schematic.pdf"), SCH)
    run("sch", "export", "bom", "-o", os.path.join(O, "power_io_bom.csv"),
        "--fields", "Reference,Value,${QUANTITY},Manufacturer,MPN,LCSC,Description,Footprint,Datasheet,${DNP}",
        "--labels", "Reference,Value,Qty,Manufacturer,MPN,LCSC,Description,Footprint,Datasheet,DNP",
        "--group-by", "MPN,Value,${DNP}", "--sort-field", "Reference", "--ref-range-delimiter", "", SCH)
    return not any(x[1] == "error" for x in v)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
