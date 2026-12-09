"""Symbol library access: load, flatten (extends), embed, pin geometry."""
import copy
import math
import os
from sexpr import parse, find, findall, Q

KICAD_SYM_DIR = os.environ.get("KICAD_SYM_DIR", r"C:\Users\liesb\AppData\Local\Programs\KiCad\9.0\share\kicad\symbols")
HERE = os.path.dirname(os.path.abspath(__file__))
ROCKETX_SYM = os.path.normpath(os.path.join(HERE, "..", "..", "lib", "RocketX.kicad_sym"))

_cache = {}


def _libfile(lib):
    if lib == "RocketX":
        return ROCKETX_SYM
    return os.path.join(KICAD_SYM_DIR, lib + ".kicad_sym")


def _load(lib):
    if lib not in _cache:
        with open(_libfile(lib), encoding="utf-8") as f:
            tree = parse(f.read())
        _cache[lib] = {s[1]: s for s in findall(tree, "symbol")}
    return _cache[lib]


def reload_rocketx():
    _cache.pop("RocketX", None)


def _flatten(lib, name):
    syms = _load(lib)
    s = copy.deepcopy(syms[name])
    ext = find(s, "extends")
    if not ext:
        return s
    parent = _flatten(lib, ext[1])
    pname = parent[1]
    out = [x for x in parent if not (isinstance(x, list) and x and x[0] == "property")]
    out[1] = Q(name)
    # child properties replace parent properties
    props = findall(s, "property")
    # keep parent property order where possible
    insert_at = 2
    while insert_at < len(out) and isinstance(out[insert_at], list) and out[insert_at][0] in (
            "exclude_from_sim", "in_bom", "on_board", "pin_numbers", "pin_names", "power", "in_pos_files", "duplicate_pin_numbers_are_jumpers"):
        insert_at += 1
    # child-level flags override parent flags
    for flag in ("exclude_from_sim", "in_bom", "on_board", "pin_numbers", "pin_names", "power"):
        cf = find(s, flag)
        if cf is not None:
            for i, x in enumerate(out):
                if isinstance(x, list) and x and x[0] == flag:
                    out[i] = cf
    cnames = {str(p[1]) for p in props}
    props = props + [p for p in findall(parent, "property") if str(p[1]) not in cnames]
    out[insert_at:insert_at] = props
    for x in out:
        if isinstance(x, list) and x and x[0] == "symbol" and isinstance(x[1], str) and x[1].startswith(pname + "_"):
            x[1] = Q(name + x[1][len(pname):])
    return out


def embedded(lib_id):
    """Flattened symbol for a schematic's lib_symbols section."""
    lib, name = lib_id.split(":", 1)
    s = _flatten(lib, name)
    s[1] = Q(lib_id)
    return s


def prop(lib_id, key):
    s = embedded(lib_id)
    for p in findall(s, "property"):
        if p[1] == key:
            return str(p[2])
    return None


def pins(lib_id, unit=1, body=1):
    """Return {number: (x, y, angle, name, type)} in symbol coords (y up)."""
    s = embedded(lib_id)
    name = lib_id.split(":", 1)[1]
    res = {}
    for sub in findall(s, "symbol"):
        tag = str(sub[1])
        u, b = tag[len(name) + 1:].split("_")
        u, b = int(u), int(b)
        if u not in (0, unit) or b not in (0, body):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            num = str(find(p, "number")[1])
            nm = str(find(p, "name")[1])
            res.setdefault(num, (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0, nm, p[1]))
    return res


def units(lib_id):
    s = embedded(lib_id)
    name = lib_id.split(":", 1)[1]
    us = set()
    for sub in findall(s, "symbol"):
        u = int(str(sub[1])[len(name) + 1:].split("_")[0])
        if u:
            us.add(u)
    return sorted(us) or [1]


def xform(px, py, rot, mirror_x=False):
    """symbol-space point -> offset in schematic space (y down)."""
    if mirror_x:
        py = -py
    r = math.radians(rot)
    x = px * math.cos(r) - py * math.sin(r)
    y = px * math.sin(r) + py * math.cos(r)
    return round(x, 4), round(-y, 4)
