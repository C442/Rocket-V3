"""Parse a KiCad s-expression netlist (kicad-cli sch export netlist --format kicadsexpr)."""
import re

_TOK = re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+')


def _parse(txt):
    toks = _TOK.findall(txt)
    pos = 0

    def rd():
        nonlocal pos
        t = toks[pos]
        pos += 1
        if t == "(":
            l = []
            while toks[pos] != ")":
                l.append(rd())
            pos += 1
            return l
        if t.startswith('"'):
            return t[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        return t
    return rd()


def _get(node, key):
    for n in node:
        if isinstance(n, list) and n and n[0] == key:
            return n
    return None


def load(path):
    """Returns (comps, nets): comps[ref] = {ref, value, footprint, fields}; nets[name] = [(ref, pin), ...]."""
    root = _parse(open(path, encoding="utf-8").read())
    comps, nets = {}, {}
    for c in _get(root, "components")[1:]:
        ref = _get(c, "ref")[1]
        d = {"ref": ref, "value": _get(c, "value")[1], "footprint": (_get(c, "footprint") or [0, ""])[1], "fields": {}}
        f = _get(c, "fields")
        if f:
            for fl in f[1:]:
                nm = _get(fl, "name")[1]
                d["fields"][nm] = fl[2] if len(fl) > 2 and isinstance(fl[2], str) else ""
        for p in c:
            if isinstance(p, list) and p and p[0] == "property":
                v = _get(p, "value")
                d["fields"][_get(p, "name")[1]] = v[1] if v else ""
        sp, ts = _get(c, "sheetpath"), _get(c, "tstamps")
        if sp and ts:       # KiCad symbol path (sheet uuids + symbol uuid) -> links footprint and symbol
            d["path"] = _get(sp, "tstamps")[1] + ts[1]
        comps[ref] = d
    for n in _get(root, "nets")[1:]:
        name = _get(n, "name")[1]
        nets[name] = [(_get(nd, "ref")[1], _get(nd, "pin")[1]) for nd in n if isinstance(nd, list) and nd[0] == "node"]
    return comps, nets
