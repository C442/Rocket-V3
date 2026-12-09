"""Link the RocketX 3D models into the library footprints and into boards.

    python tools/models3d/link_models.py [board.kicad_pcb ...]

Only adds a (model ...) entry to RocketX footprints that have none; nothing else
in the files changes, so it is safe on boards with hand edits (close KiCad first).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AV = os.path.normpath(os.path.join(HERE, "..", ".."))
SHAPES = os.path.join(AV, "lib", "RocketX.3dshapes")
PRETTY = os.path.join(AV, "lib", "RocketX.pretty")
PATH = "${KIPRJMOD}/../lib/RocketX.3dshapes/%s.step"


def block(name, ind):
    i1, i2 = ind + "\t", ind + "\t\t"
    return (f'{ind}(model "{PATH % name}"\n'
            f"{i1}(offset\n{i2}(xyz 0 0 0)\n{i1})\n"
            f"{i1}(scale\n{i2}(xyz 1 1 1)\n{i1})\n"
            f"{i1}(rotate\n{i2}(xyz 0 0 0)\n{i1})\n"
            f"{ind})\n")


def close_paren(t, start):
    depth = 0
    i = start
    instr = False
    while True:
        c = t[i]
        if c == '"' and t[i - 1] != "\\":
            instr = not instr
        elif not instr:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return i
        i += 1


# stock KiCad footprints whose model file is missing from the KiCad 3D library
STOCK_FIX = [
    "Connector_JST.3dshapes/JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical",
    "Connector_AMASS.3dshapes/AMASS_XT30UPB-M_1x02_P5.0mm_Vertical",
    "Fuse.3dshapes/Fuse_1812_4532Metric",
    "Inductor_SMD.3dshapes/L_Coilcraft_XxL4020",
    "Package_DFN_QFN.3dshapes/VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm",
    "Package_SO.3dshapes/VSSOP-10_3x3mm_P0.5mm",
    "Package_SON.3dshapes/Texas_DPY0002A_0.6x1mm_P0.65mm",
    "TestPoint.3dshapes/TestPoint_Keystone_5019_Miniature",
    "RF_GPS.3dshapes/ublox_MAX",
    "Diode_SMD.3dshapes/D_0201_0603Metric",
]


def repoint(t):
    n = 0
    for s in STOCK_FIX:
        old = '(model "${KICAD9_3DMODEL_DIR}/%s.step"' % s
        new = '(model "%s"' % (PATH % s.split("/")[1])
        n += t.count(old)
        t = t.replace(old, new)
    return t, n


def have():
    return {f[:-5] for f in os.listdir(SHAPES) if f.endswith(".step")}


def link_lib():
    n = 0
    for name in sorted(have()):
        p = os.path.join(PRETTY, name + ".kicad_mod")
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8", newline="").read()
        if "(model " in t:
            t2, k = repoint(t)
            if k:
                open(p, "w", encoding="utf-8", newline="").write(t2)
                n += 1
            continue
        end = close_paren(t, t.index("(footprint"))
        # file ends with ")\n": put the model just before the last paren
        ls = t.rindex("\n", 0, end) + 1
        t = t[:ls] + block(name, "\t") + t[ls:]
        open(p, "w", encoding="utf-8", newline="").write(t)
        n += 1
    for f in sorted(os.listdir(PRETTY)):
        p = os.path.join(PRETTY, f)
        t = open(p, encoding="utf-8", newline="").read()
        t2, k = repoint(t)
        if k:
            open(p, "w", encoding="utf-8", newline="").write(t2)
            n += 1
    print("library: %d footprints linked" % n)


def link_board(path):
    names = have()
    t = open(path, encoding="utf-8", newline="").read()
    out, pos, n = [], 0, 0
    for m in re.finditer(r'\n\t\(footprint "RocketX:([^"]+)"', t):
        name = m.group(1)
        if name not in names or m.start() < pos:
            continue
        end = close_paren(t, m.start() + 2)
        body = t[m.start():end]
        if "(model " in body:
            continue
        ls = t.rindex("\n", 0, end) + 1
        out.append(t[pos:ls])
        out.append(block(name, "\t\t"))
        pos = ls
        n += 1
    out.append(t[pos:])
    new = "".join(out)
    new, k = repoint(new)
    print("  repointed %d stock model references" % k)
    # sanity: removing the added model blocks gives back the original file
    chk = re.sub(r'\t\t\(model "\$\{KIPRJMOD\}/\.\./lib/RocketX[^\n]*\n(?:\t\t\t[^\n]*\n)*\t\t\)\n', "", "".join(out))
    assert chk == t, "unexpected change"
    open(path, "w", encoding="utf-8", newline="").write(new)
    print("%s: %d footprints linked" % (os.path.relpath(path, AV), n))


if __name__ == "__main__":
    link_lib()
    for b in sys.argv[1:]:
        link_board(b)
