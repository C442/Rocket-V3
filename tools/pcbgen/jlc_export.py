"""JLCPCB fabrication + assembly package for a board (KiCad 9 python).

    python tools/pcbgen/jlc_export.py power_io

Writes <board>/output/jlc/:
  gerbers/                     Gerbers (L1-L4, mask, paste, silk, Edge.Cuts) + Excellon drill (PTH / NPTH split)
  <board>_gerbers.zip          what you upload as "Gerber file"
  <board>_bom_jlc.csv          Comment, Designator, Footprint, LCSC Part #
  <board>_cpl_jlc.csv          Designator, Mid X, Mid Y, Layer, Rotation (both sides)
  ROTATION_CHECK.md            parts whose rotation JLC's preview may show wrong

Plot settings follow JLCPCB's KiCad guide: Protel extensions, no X2 / netlist attributes, soldermask
subtracted from silkscreen, Excellon in mm with decimal zeros, oval holes as alternate drill, absolute
origin for Gerbers, drill and CPL. Parts that are DNP, excluded from BOM or excluded from position files
(hand-soldered XT30 J101, solder jumpers, mounting holes, fiducials) are left out of BOM and CPL.
"""
import csv
import os
import re
import subprocess
import sys
import zipfile
from collections import OrderedDict

import pcbnew

KICAD_CLI = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")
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

    no_lcsc = [", ".join(g["refs"]) + " (" + g["comment"] + ")" for (_, lcsc), g in groups.items()
               if not lcsc.startswith("C")]
    with open(os.path.join(out, "ROTATION_CHECK.md"), "w", encoding="utf-8") as f:
        f.write("# %s: check these in JLC's placement preview\n\n" % name)
        f.write("CPL rotations are KiCad's own (bottom side converted to the view from below). JLC's 3D models do "
                "not always share KiCad's zero orientation. The offsets below come from the community table "
                "used by the JLC KiCad plugins. They are only hints: rotate in the preview until pin 1 and "
                "polarity match the silkscreen.\n\n")
        f.write("| Part | Footprint | Side | CPL rotation | Typical correction | Note |\n|---|---|---|---|---|---|\n")
        for ref, foot, side, rot, off, why in checks:
            f.write("| %s | %s | %s | %.1f | %s | %s |\n" % (ref, foot, side, rot,
                                                            ("+%d deg" % off) if off else "polarity", why))
        f.write("\nLeft out of BOM / CPL: %s\n" % ", ".join(sorted(skipped, key=natural)))
        if no_lcsc:
            f.write("\nNo LCSC number (JLC cannot place them until one is set): %s\n" % "; ".join(no_lcsc))
    print("gerbers:", len(os.listdir(gdir)), "files ->", zpath)
    print("BOM lines:", len(groups), " CPL parts:", len(rows), " left out:", len(skipped))
    print("rotation checks:", len(checks), " without LCSC:", no_lcsc)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "power_io")
