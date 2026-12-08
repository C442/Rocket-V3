"""Minimal S-expression reader/writer for KiCad files."""
import re


class Q(str):
    """Quoted string atom."""


_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def parse(text):
    stack, cur = [], []
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("parse error at %d: %r" % (pos, text[pos:pos + 40]))
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif m.group(3) is not None:
            s = m.group(3).replace('\\"', '"').replace('\\n', '\n').replace('\\\\', '\\')
            cur.append(Q(s))
        else:
            cur.append(m.group(4))
    return cur[0] if len(cur) == 1 else cur


def _atom(a):
    if isinstance(a, Q):
        return '"' + a.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(a, float):
        s = ("%.4f" % a).rstrip('0').rstrip('.')
        return "0" if s in ("-0", "") else s
    return str(a)


def dumps(e, ind=0):
    if not isinstance(e, list):
        return _atom(e)
    simple = all(not isinstance(x, list) for x in e)
    if simple:
        return "(" + " ".join(_atom(x) for x in e) + ")"
    out = "("
    first = True
    for x in e:
        if isinstance(x, list):
            out += "\n" + "\t" * (ind + 1) + dumps(x, ind + 1)
        else:
            out += ("" if first else " ") + _atom(x)
        first = False
    return out + "\n" + "\t" * ind + ")"


def find(e, key):
    for x in e:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]
