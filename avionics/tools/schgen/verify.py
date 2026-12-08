"""Compare the KiCad-exported netlist with the connectivity intended in build.py."""
import os
import subprocess
import sys
from collections import defaultdict
import importlib
from sexpr import parse, findall, find

KCLI = r"C:\Users\liesb\AppData\Local\Programs\KiCad\9.0\bin\kicad-cli.exe"


def main(mod="build"):
    build = importlib.import_module(mod)
    children, root = build.main()
    out = os.path.join(build.OUT, "output", "verify.net")
    subprocess.run([KCLI, "sch", "export", "netlist", "-o", out, os.path.join(build.OUT, build.PROJECT + ".kicad_sch")],
                   check=True, capture_output=True)
    intent = defaultdict(set)
    nc = set()
    for s in children + [root]:
        for ref, pin, key in s.intent:
            if ref == "#FLG":
                continue
            if key[0] == "NC":
                nc.add((ref, pin))
            else:
                intent[key].add((ref, pin))
    want = {frozenset(v) for v in intent.values()}
    tree = parse(open(out, encoding="utf-8").read())
    got, names = set(), {}
    for net in findall(find(tree, "nets"), "net"):
        nodes = frozenset((str(find(n, "ref")[1]), str(find(n, "pin")[1])) for n in findall(net, "node"))
        nodes = frozenset(n for n in nodes if not n[0].startswith("#"))
        if not nodes:
            continue
        if len(nodes) == 1 and next(iter(nodes)) in nc:
            continue
        got.add(nodes)
        names[nodes] = str(find(net, "name")[1])
    ok = True
    for g in got - want:
        ok = False
        print("UNEXPECTED net", names[g], sorted(g)[:8])
    for w in want - got:
        ok = False
        k = [k for k, v in intent.items() if frozenset(v) == w]
        print("MISSING intended net", k, sorted(w)[:8])
    single = [names[g] for g in got if len(g) == 1]
    print("nets:", len(got), "single-node nets:", single)
    print("VERIFY", "OK" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main(*(sys.argv[1:2] or ["build"])) else 1)
