#!/bin/sh
# Renders, assembly PDFs and per-layer copper PNGs for the Power/IO board (Git Bash, KiCad 9 per-user install).
set -e
cd "$(dirname "$0")/../../power_io"
K=${KICAD_BIN:-/c/Users/liesb/AppData/Local/Programs/KiCad/9.0/bin}; X=${KICAD_EXE-.exe}
O=output/layout
B=power_io.kicad_pcb
"$K/kicad-cli$X" pcb render --side top --quality high --background opaque -o $O/render_top.png $B >/dev/null
"$K/kicad-cli$X" pcb render --side bottom --quality high --background opaque -o $O/render_bottom.png $B >/dev/null
"$K/kicad-cli$X" pcb render --rotate="320,0,25" --perspective --zoom 0.9 --quality high --background opaque -o $O/render_iso_top.png $B >/dev/null
"$K/kicad-cli$X" pcb render --side bottom --rotate="40,0,-25" --perspective --zoom 0.9 --quality high --background opaque -o $O/render_iso_bottom.png $B >/dev/null
"$K/kicad-cli$X" pcb export pdf --mode-single --sp --cdnp --layers "F.Fab,F.SilkS,F.CrtYd,Edge.Cuts" -o $O/assembly_top.pdf $B >/dev/null
"$K/kicad-cli$X" pcb export pdf --mode-single --sp --cdnp --mirror --layers "B.Fab,B.SilkS,B.CrtYd,Edge.Cuts" -o $O/assembly_bottom.pdf $B >/dev/null
i=1
for L in F.Cu In1.Cu In2.Cu B.Cu; do
  M=""; [ $L = B.Cu ] && M="--mirror"
  "$K/kicad-cli$X" pcb export pdf --mode-single $M --layers "$L,Edge.Cuts" -o $O/copper_L${i}_${L%%.*}.pdf $B >/dev/null
  i=$((i+1))
done
${PYEXE:-"$K/python.exe"} -W ignore - $O <<'PY'
import sys, glob, os, fitz
O = sys.argv[1]
for s in ("top", "bottom"):
    p = f"{O}/assembly_{s}.pdf"; d = fitz.open(p); pg = d[0]; r = fitz.Rect()
    for dr in pg.get_drawings(): r |= dr["rect"]
    pg.set_cropbox(fitz.Rect(r.x0 - 8, r.y0 - 8, r.x1 + 8, r.y1 + 8)); d.saveIncr()
for p in sorted(glob.glob(f"{O}/copper_L*.pdf")):
    d = fitz.open(p); pg = d[0]; r = fitz.Rect()
    for dr in pg.get_drawings(): r |= dr["rect"]
    pg.set_cropbox(fitz.Rect(r.x0 - 6, r.y0 - 6, r.x1 + 6, r.y1 + 6))
    pg.get_pixmap(dpi=300).save(p[:-4] + ".png")
    d.close(); os.remove(p)
PY
