"""Compare a board's current netlist with a saved baseline (node sets only, net names ignored).
Usage: python netcmp.py <board> <baseline.net>"""
import os, subprocess, sys
from sexpr import parse, findall, find
KCLI = r"C:\Users\liesb\AppData\Local\Programs\KiCad\9.0\bin\kicad-cli.exe"


def nets(path):
    t = parse(open(path, encoding="utf-8").read())
    out = {}
    for n in findall(find(t, "nets"), "net"):
        nodes = frozenset((str(find(x, "ref")[1]), str(find(x, "pin")[1])) for x in findall(n, "node"))
        nodes = frozenset(x for x in nodes if not x[0].startswith("#"))
        if nodes:
            out[nodes] = str(find(n, "name")[1])
    return out


def main(board, base):
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.normpath(os.path.join(here, "..", "..", board))
    cur = os.path.join(root, "output", "netcmp.net")
    subprocess.run([KCLI, "sch", "export", "netlist", "-o", cur, os.path.join(root, board + ".kicad_sch")],
                   check=True, capture_output=True)
    a, b = nets(base), nets(cur)
    ok = set(a) == set(b)
    for k in set(a) - set(b):
        print("only in baseline:", a[k], sorted(k)[:8])
    for k in set(b) - set(a):
        print("only now:", b[k], sorted(k)[:8])
    print("NETLIST", "IDENTICAL" if ok else "CHANGED", "(%d nets)" % len(b))
    return ok


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:3]) else 1)
