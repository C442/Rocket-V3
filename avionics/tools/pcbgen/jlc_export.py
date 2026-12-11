"""JLCPCB fabrication + assembly package for a board (KiCad 9 python).

    python tools/pcbgen/jlc_export.py power_io

Writes <board>/output/jlc/:
  gerbers/                     Gerbers (L1-L4, mask, paste, silk, Edge.Cuts) + Excellon drill (PTH / NPTH split)
  <board>_gerbers.zip          what you upload as "Gerber file"
  <board>_bom_jlc.csv          Comment, Designator, Footprint, LCSC Part #
  <board>_cpl_jlc.csv          Designator, Mid X, Mid Y, Layer, Rotation (assembled parts only; single-sided boards: top only)
  ROTATION_CHECK.md            parts whose rotation JLC's preview may show wrong
  <board>_bom_full.csv         every part: JLC assembly / hand-soldered / DNP / PCB feature
  HAND_SOLDER_PARTS.md         shopping list for the hand-soldered parts

Plot settings follow JLCPCB's KiCad guide: Protel extensions, no X2 / netlist attributes, soldermask
subtracted from silkscreen, Excellon in mm with decimal zeros, oval holes as alternate drill, absolute
origin for Gerbers, drill and CPL. Parts that are DNP, excluded from BOM or excluded from position files
(hand-soldered bottom parts and the XT30, mounting holes, fiducials) are left out of BOM and CPL.
"""
import csv
import os
import re
import subprocess
import sys
import zipfile
from collections import OrderedDict

import pcbnew

KICAD_CLI = os.environ.get("KICAD_CLI") or os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"

# Rotation offsets JLC's placement data often needs for KiCad library footprints (the widely used
# community table of the JLC KiCad plugins). Not applied automatically: listed for the preview check.
KNOWN_OFFSETS = [
    (r"^SOT-23", 180, "SOT-23 family: pin 1 of JLC's model sits on the other side"),
    (r"^SOIC-", 270, "SOIC"),
    (r"^TSSOP-", 270, "TSSOP"),
    (r"^VSSOP-8_", 180, "VSSOP-8"),
    (r"^VSSOP-10_", 270, "VSSOP-10"),
    (r"^(VQFN|QFN|WSON|DFN|USON)-", 270, "QFN/DFN-type packages"),
    (r"^TI_RPW", 270, "eFuse VQFN-HR (custom footprint, QFN rule)"),
    (r"^JST_GH_", 180, "JST GH: JLC's model is usually turned 180 deg"),
    (r"^(D_SOD|LED_|Texas_DPY)", 0, "polarised 2-pin part: check cathode mark"),
]


def natural(ref):
    m = re.match(r"([A-Za-z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def run(*args):
    subprocess.run([KICAD_CLI, *args], check=True, stdout=subprocess.DEVNULL)


# Sourcing notes for the full BOM (stock state checked on LCSC/JLC, Dec 2026)
SOURCING = {
    "INA228AIDGSR": "LCSC pre-order / low stock",
    "TPS62163DSGR": "LCSC pre-order / low stock",
    "BM02B-GHS-TBT": "LCSC pre-order, minimum order 72",
    "ESD2CAN24DBZRQ1": "LCSC pre-order (in-stock ESD2CANFD24DBZRQ1 C20345392 has a lower surge rating)",
    "RC0402FR-07255KL": "LCSC pre-order (no in-stock Yageo 255k 0402)",
    "MF-MSMF110/16-2": "NRND at Bourns, in stock at LCSC",
}

# Distributor numbers for the hand-solder parts (Mouser EU / DigiKey cut tape, checked 2026-12-08)
DISTRIBUTORS = {
    "MF-MSMF110/16-2": ("652-MF-MSMF110/16-2", "MF-MSMF110/16-2CT-ND", "NRND; stock at all three"),
    "MF-MSMF110/24X-2": ("652-MF-MSMF110/24X-2", "MF-MSMF110/24X-2CT-ND", "active, in stock"),
    "1812L050/30PR": ("576-1812L050/30PR", "search 1812L050/30PR", "active (LCSC C151168)"),
    "MF-MSMF050-2": ("652-MF-MSMF050-2", "MF-MSMF050-2CT-ND", "NRND; in stock"),
    "SMF15CA": ("576-SMF15CA", "18-SMF15CACT-ND", "in stock; buy the Littelfuse part"),
    "SMF15A": ("576-SMF15A", "F5817CT-ND", "0 stock at Mouser/DigiKey (Mouser 576-SMF15A-T13 in stock); use LCSC"),
    "SMF5.0A": ("576-SMF5.0A", "F5748CT-ND", "0 stock at Mouser/DigiKey (Jan 2027); use LCSC"),
    "BM02B-GHS-TBT": ("306-BM02BGHSTBTLFSNN", "455-BM02B-GHS-TBTCT-ND", "in stock at Mouser/DigiKey"),
    "BM03B-GHS-TBT": ("306-BM03BGHSTBTLFSNN", "455-BM03B-GHS-TBTCT-ND", "DigiKey in stock, Mouser 0"),
    "BM04B-GHS-TBT": ("306-BM04BGHSTBTLFSNN", "455-BM04B-GHS-TBTCT-ND", "DigiKey in stock, Mouser 0"),
    "BM06B-GHS-TBT": ("306-BM06BGHSTBTLFSNN", "455-BM06B-GHS-TBTCT-ND", "0 stock at Mouser/DigiKey (mid Dec); check LCSC"),
    "BM14B-GHS-TBT": ("306-BM14BGHSTBTLFSN", "455-1590-1-ND", "DigiKey in stock, Mouser 0"),
    "XT30UPB-M": ("-", "-", "Amass not at Mouser/DigiKey: LCSC or RC shops"),
}


def write_full_bom(b, path):
    """Every footprint on the board, one line per orderable part, with how it gets on the board."""
    def fld(fp, n):
        return fp.GetFieldText(n) if fp.HasFieldByName(n) else ""

    def assembly(fp):
        if fld(fp, "MPN") in ("", "N/A") or fp.GetValue() == "Fiducial":
            return "PCB feature (nothing to buy)"
        if fp.IsDNP():
            return "DNP (not fitted)"
        if fp.IsExcludedFromPosFiles() or fp.IsExcludedFromBOM():
            return "Hand-soldered (not in JLC BOM/CPL)"
        return "JLC assembly"

    order = {"JLC assembly": 0, "Hand-soldered (not in JLC BOM/CPL)": 1, "DNP (not fitted)": 2,
             "PCB feature (nothing to buy)": 3}
    groups = OrderedDict()
    for fp in sorted(b.GetFootprints(), key=lambda f: natural(f.GetReference())):
        a = assembly(fp)
        foot = fp.GetFPID().GetLibItemName().wx_str()
        mpn = fld(fp, "MPN")
        key = (a, mpn, foot) if a != "PCB feature (nothing to buy)" else (a, fp.GetValue(), foot)
        g = groups.setdefault(key, {"refs": [], "vals": set(), "sides": set(), "fp": fp})
        g["refs"].append(fp.GetReference())
        g["vals"].add(fp.GetValue())
        g["sides"].add("Bottom" if fp.IsFlipped() else "Top")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Assembly", "Qty", "Designators", "Value", "Manufacturer", "MPN", "LCSC Part #",
                    "Description", "Footprint", "Side", "Sourcing note"])
        for (a, mpn, foot), g in sorted(groups.items(), key=lambda kv: (order[kv[0][0]],
                                                                        natural(kv[1]["refs"][0]))):
            fp = g["fp"]
            val = g["vals"].pop() if len(g["vals"]) == 1 else "(per net)"
            real = a != "PCB feature (nothing to buy)"
            w.writerow([a, len(g["refs"]), ",".join(g["refs"]), val,
                        fld(fp, "Manufacturer") if real else "", mpn if real else "",
                        fld(fp, "LCSC") if real else "", fld(fp, "Description"), foot,
                        "/".join(sorted(g["sides"])), SOURCING.get(mpn, "")])


def write_hand_list(b, path, boards=(2, 5)):
    """Shopping list for the parts Ben solders himself (bottom side + THT): one line per MPN."""
    groups = OrderedDict()
    for fp in sorted(b.GetFootprints(), key=lambda f: natural(f.GetReference())):
        if fp.IsDNP() or not (fp.IsExcludedFromPosFiles() or fp.IsExcludedFromBOM()):
            continue
        mpn = fp.GetFieldText("MPN") if fp.HasFieldByName("MPN") else ""
        if mpn in ("", "N/A"):
            continue
        g = groups.setdefault(mpn, {"refs": [], "fp": fp})
        g["refs"].append(fp.GetReference())
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Hand-solder parts (not assembled by JLC)\n\n"
                "Bottom-side and through-hole parts. Order them together with the JLC boards (LCSC parts can "
                "ship in the same parcel). The MPN finds the same part at Mouser / DigiKey. Order a few spares: "
                "the GH connectors and 1812 PTCs are cheap and easy to lose.\n\n")
        f.write("| MPN | Manufacturer | LCSC | Mouser | DigiKey | Description | Designators | Per board | %s | "
                "Note |\n" % " | ".join("x%d boards" % n for n in boards))
        f.write("|---|---|---|---|---|---|---|---|%s---|\n" % ("---|" * len(boards)))
        for mpn, g in groups.items():
            fp = g["fp"]
            fld = lambda n: fp.GetFieldText(n) if fp.HasFieldByName(n) else ""
            q = len(g["refs"])
            mo, dk, note = DISTRIBUTORS.get(mpn, ("?", "?", ""))
            note = "; ".join(x for x in (note, SOURCING.get(mpn, "")) if x)
            f.write("| %s | %s | %s | %s | %s | %s | %s | %d | %s | %s |\n" % (
                mpn, fld("Manufacturer"), fld("LCSC"), mo, dk, fld("Description"),
                ", ".join(sorted(g["refs"], key=natural)), q, " | ".join(str(q * n) for n in boards), note))
        f.write("\nDistributor numbers and stock checked on 2026-12-08 (Mouser EU site, DigiKey). "
                "Stock changes daily, so check it again before you order.\n")


def main(board_dir):
    pcb = os.path.join(board_dir, os.path.basename(os.path.normpath(board_dir)) + ".kicad_pcb")
    name = os.path.splitext(os.path.basename(pcb))[0]
    out = os.path.join(board_dir, "output", "jlc")
    gdir = os.path.join(out, "gerbers")
    os.makedirs(gdir, exist_ok=True)
    for f in os.listdir(gdir):
        os.remove(os.path.join(gdir, f))

    # ---- Gerbers + drill
    run("pcb", "export", "gerbers", "--layers", LAYERS, "--no-x2", "--no-netlist", "--subtract-soldermask",
        "--precision", "6", "-o", gdir + os.sep, pcb)
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute",
        "--excellon-zeros-format", "decimal", "--excellon-oval-format", "alternate", "--excellon-units", "mm",
        "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", "-o", gdir + os.sep, pcb)
    for f in os.listdir(gdir):
        if f.endswith(".gbrjob"):
            os.remove(os.path.join(gdir, f))
    zpath = os.path.join(out, name + "_gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(gdir)):
            z.write(os.path.join(gdir, f), f)

    # ---- BOM + CPL
    b = pcbnew.LoadBoard(pcb)
    parts, skipped = [], []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if fp.IsDNP() or fp.IsExcludedFromBOM() or fp.IsExcludedFromPosFiles():
            skipped.append(ref)
            continue
        parts.append(fp)
    groups = OrderedDict()
    for fp in sorted(parts, key=lambda f: natural(f.GetReference())):
        lcsc = fp.GetFieldText("LCSC") if fp.HasFieldByName("LCSC") else ""
        foot = fp.GetFPID().GetLibItemName().wx_str()
        # one line per orderable part: same LCSC number = same line (test points carry net names as value)
        key = (foot, lcsc) if lcsc else (foot, fp.GetValue())
        g = groups.setdefault(key, {"refs": [], "vals": set(), "mpn": fp.GetFieldText("MPN")
                                    if fp.HasFieldByName("MPN") else ""})
        g["refs"].append(fp.GetReference())
        g["vals"].add(fp.GetValue())
    with open(os.path.join(out, name + "_bom_jlc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (foot, lcsc), g in groups.items():
            val = g["vals"].pop() if len(g["vals"]) == 1 else g["mpn"]
            g["comment"] = val
            w.writerow([val, ",".join(g["refs"]), foot, lcsc if lcsc.startswith("C") else ""])

    rows, checks = [], []
    for fp in sorted(parts, key=lambda f: natural(f.GetReference())):
        p = fp.GetPosition()
        side = "Bottom" if fp.IsFlipped() else "Top"
        rot = fp.GetOrientationDegrees()
        # KiCad stores a bottom footprint's angle as seen from the top; JLC wants it as seen from the bottom
        if side == "Bottom":
            rot = 180.0 - rot
        rot %= 360.0
        rows.append([fp.GetReference(), "%.4fmm" % (p.x / 1e6), "%.4fmm" % (-p.y / 1e6), side, "%.1f" % rot])
        foot = fp.GetFPID().GetLibItemName().wx_str()
        for pat, off, why in KNOWN_OFFSETS:
            if re.search(pat, foot):
                checks.append((fp.GetReference(), foot, side, rot, off, why))
                break
    with open(os.path.join(out, name + "_cpl_jlc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(rows)

    bottom = [r[0] for r in rows if r[3] == "Bottom"]
    if bottom:   # Ben assembles every board himself (2026-12-08): the CPL is only a reference, no JLC PCBA
        print("note: bottom parts in the CPL (hand-soldered, not for JLC assembly): %s" % ", ".join(bottom))
    no_lcsc = [", ".join(g["refs"]) + " (" + g["comment"] + ")" for (_, lcsc), g in groups.items()
               if not lcsc.startswith("C")]
    with open(os.path.join(out, "ROTATION_CHECK.md"), "w", encoding="utf-8") as f:
        f.write("# %s: check these in JLC's placement preview\n\n" % name)
        f.write("CPL rotations are KiCad's own (bottom side converted to the view from below). JLC's 3D models do "
                "not always share KiCad's zero orientation. The offsets below come from the community table "
                "used by the JLC KiCad plugins. They are only hints: rotate in the preview until pin 1 and "
                "polarity match the silkscreen.\n\n"
                "**Order as Economic PCBA, assemble the top side only.** Every part in the CPL is on the top. "
                "The bottom parts and the XT30 are soldered by hand (see HAND_SOLDER_PARTS.md).\n\n")
        f.write("| Part | Footprint | Side | CPL rotation | Typical correction | Note |\n|---|---|---|---|---|---|\n")
        for ref, foot, side, rot, off, why in checks:
            f.write("| %s | %s | %s | %.1f | %s | %s |\n" % (ref, foot, side, rot,
                                                            ("+%d deg" % off) if off else "polarity", why))
        f.write("\nLeft out of BOM / CPL: %s\n" % ", ".join(sorted(skipped, key=natural)))
        if no_lcsc:
            f.write("\nNo LCSC number (JLC cannot place them until one is set): %s\n" % "; ".join(no_lcsc))
    write_full_bom(b, os.path.join(out, name + "_bom_full.csv"))
    write_hand_list(b, os.path.join(out, "HAND_SOLDER_PARTS.md"))
    print("gerbers:", len(os.listdir(gdir)), "files ->", zpath)
    print("BOM lines:", len(groups), " CPL parts:", len(rows), " left out:", len(skipped))
    print("rotation checks:", len(checks), " without LCSC:", no_lcsc)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "power_io")
