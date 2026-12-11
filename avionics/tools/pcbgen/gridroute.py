"""Small grid router for a few nets on an already routed board (plain Python + numpy, no KiCad).

Used where Freerouting cannot fit several new nets through a full board at once: routes one net at a time
on a 0.1 mm grid with A* (F.Cu / In2.Cu / B.Cu, 45 degree moves, via and bend costs), treating all copper of
other nets as obstacles with the board clearances, then adds the result as an obstacle for the next net.

Input: geometry JSON from geom.py (pads, tracks, vias, holes, rule areas). Output: JSON list of
segments / vias per net, applied to the board by servo_wdt_route.py (step "apply").
"""
import heapq
import json
import math
import sys

import numpy as np
from matplotlib.path import Path

RES = 0.05                 # obstacle raster (mm)
STEP = 0.1                 # search grid (mm)
LAYERS = ("F", "In2", "B")
TRACK_W = 0.2
CLR = 0.15                 # Default net class clearance; power nets get PWR_EXTRA on top (PWR_3V3 0.2)
PWR_EXTRA = 0.05
HOLE_CLR = 0.25
HOLE2HOLE = 0.5
EDGE_CLR = 0.5
VIA_D, VIA_DRILL = 0.6, 0.3
BOARD_C, BOARD_R = (100.0, 100.0), 35.0
SAFE = 0.03                # raster rounding margin


class Grid:
    def __init__(self, geom, x0, y0, x1, y1):
        self.x0, self.y0 = x0, y0
        self.nx, self.ny = int(round((x1 - x0) / RES)) + 1, int(round((y1 - y0) / RES)) + 1
        xs = x0 + np.arange(self.nx) * RES
        ys = y0 + np.arange(self.ny) * RES
        self.X, self.Y = np.meshgrid(xs, ys)
        self.g = geom

    def empty(self):
        return np.zeros((self.ny, self.nx), bool)

    def ij(self, x, y):
        return int(round((y - self.y0) / RES)), int(round((x - self.x0) / RES))

    def win(self, xa, ya, xb, yb, r):
        i0, j0 = self.ij(min(xa, xb) - r, min(ya, yb) - r)
        i1, j1 = self.ij(max(xa, xb) + r, max(ya, yb) + r)
        i0, j0 = max(i0 - 1, 0), max(j0 - 1, 0)
        i1, j1 = min(i1 + 2, self.ny), min(j1 + 2, self.nx)
        return slice(i0, i1), slice(j0, j1)

    def seg(self, m, xa, ya, xb, yb, r):
        """mark all raster points within r of segment a-b"""
        si, sj = self.win(xa, ya, xb, yb, r)
        if si.start >= si.stop or sj.start >= sj.stop:
            return
        X, Y = self.X[si, sj], self.Y[si, sj]
        dx, dy = xb - xa, yb - ya
        L2 = dx * dx + dy * dy
        t = np.zeros_like(X) if L2 == 0 else np.clip(((X - xa) * dx + (Y - ya) * dy) / L2, 0, 1)
        d2 = (X - xa - t * dx) ** 2 + (Y - ya - t * dy) ** 2
        m[si, sj] |= d2 <= r * r

    def poly(self, m, pts, r):
        """mark raster points inside the polygon or within r of its outline"""
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        si, sj = self.win(min(xs), min(ys), max(xs), max(ys), r)
        if si.start >= si.stop or sj.start >= sj.stop:
            return
        X, Y = self.X[si, sj], self.Y[si, sj]
        inside = Path(pts).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
        m[si, sj] |= inside
        for a, b in zip(pts, pts[1:] + pts[:1]):
            self.seg(m, a[0], a[1], b[0], b[1], r)


def extra(n):
    return PWR_EXTRA if n.startswith("+") or "VBAT" in n or n.startswith("VIN") else 0.0


def build(grid, net, extra_segs=(), extra_vias=()):
    """track-centre and via-centre keep-out masks for `net`"""
    g = grid.g
    rt = TRACK_W / 2 + CLR + SAFE + extra(net)      # a power net keeps its own class clearance too
    rv = VIA_D / 2 + CLR + SAFE + extra(net)
    track = {L: grid.empty() for L in LAYERS}
    via = grid.empty()
    for L, n, smd, pts in g["polys"]:
        if L in LAYERS and n != net:
            grid.poly(track[L], pts, rt + extra(n))
        if (L in LAYERS or L == "In1") and (n != net or smd):
            grid.poly(via, pts, rv + extra(n) if n != net else 0.05)
    for L, n, xa, ya, xb, yb, w in list(g["segs"]) + list(extra_segs):
        if n == net:
            continue
        if L in LAYERS:
            grid.seg(track[L], xa, ya, xb, yb, w / 2 + rt + extra(n))
        grid.seg(via, xa, ya, xb, yb, w / 2 + rv + extra(n))
    for x, y, d, drill, n in list(g["vias"]) + list(extra_vias):
        if n != net:
            for L in LAYERS:
                grid.seg(track[L], x, y, x, y, d / 2 + rt + extra(n))
            grid.seg(via, x, y, x, y, d / 2 + rv + extra(n))
        grid.seg(via, x, y, x, y, drill / 2 + HOLE2HOLE + VIA_DRILL / 2 + SAFE)
    for x, y, r in g["holes"]:
        for L in LAYERS:
            grid.seg(track[L], x, y, x, y, r + HOLE_CLR + TRACK_W / 2 + SAFE)
        grid.seg(via, x, y, x, y, r + HOLE2HOLE + VIA_DRILL / 2 + SAFE)
    for L, no_tr, no_via, outlines in g["areas"]:
        for pts in outlines:
            if no_tr and L in LAYERS:
                grid.poly(track[L], pts, TRACK_W / 2 + SAFE)
            if no_via:
                grid.poly(via, pts, VIA_D / 2 + SAFE)
    edge = np.hypot(grid.X - BOARD_C[0], grid.Y - BOARD_C[1]) > BOARD_R - EDGE_CLR - TRACK_W / 2 - SAFE
    for L in LAYERS:
        track[L] |= edge
    via |= np.hypot(grid.X - BOARD_C[0], grid.Y - BOARD_C[1]) > BOARD_R - EDGE_CLR - VIA_D / 2 - SAFE
    return track, via


DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def astar(grid, track, via, start, goal, layer_cost, via_cost=2.5, bend_cost=0.4):
    """start/goal: (x, y, layer). Search on the STEP grid. Returns list of (x, y, layer)."""
    k = int(round(STEP / RES))
    ny, nx = (grid.ny - 1) // k + 1, (grid.nx - 1) // k + 1
    Lidx = {L: i for i, L in enumerate(LAYERS)}
    free = np.stack([track[L][::k, ::k][:ny, :nx] == 0 for L in LAYERS])
    vfree = via[::k, ::k][:ny, :nx] == 0

    def node(x, y):
        return int(round((y - grid.y0) / STEP)), int(round((x - grid.x0) / STEP))

    si, sj = node(start[0], start[1])
    gi, gj = node(goal[0], goal[1])
    sL, gL = Lidx[start[2]], Lidx[goal[2]]
    free[sL, si, sj] = True
    free[gL, gi, gj] = True
    h = lambda i, j: math.hypot(i - gi, j - gj) * STEP * min(layer_cost.values())
    best = {}
    openq = [(h(si, sj), 0.0, si, sj, sL, -1, None)]
    prev = {}
    while openq:
        f, gc, i, j, L, d, par = heapq.heappop(openq)
        key = (i, j, L, d)
        if key in best:
            continue
        best[key] = gc
        prev[key] = par
        if (i, j, L) == (gi, gj, gL):
            path = []
            while key is not None:
                path.append((grid.x0 + key[1] * STEP, grid.y0 + key[0] * STEP, LAYERS[key[2]]))
                key = prev[key]
            return path[::-1]
        for nd, (di, dj) in enumerate(DIRS):
            ni, nj = i + di, j + dj
            if not (0 <= ni < ny and 0 <= nj < nx) or not free[L, ni, nj]:
                continue
            if di and dj and not (free[L, i, nj] and free[L, ni, j]):
                continue
            c = gc + math.hypot(di, dj) * STEP * layer_cost[LAYERS[L]]
            if d >= 0 and nd != d:
                turn = min((nd - d) % 8, (d - nd) % 8)
                if turn > 1:
                    continue           # 45 degree bends only
                c += bend_cost
            nk = (ni, nj, L, nd)
            if nk not in best:
                heapq.heappush(openq, (c + h(ni, nj), c, ni, nj, L, nd, key))
        if vfree[i, j]:
            for nL in range(len(LAYERS)):
                if nL != L and free[nL, i, j]:
                    nk = (i, j, nL, -1)
                    if nk not in best:
                        heapq.heappush(openq, (gc + via_cost + h(i, j), gc + via_cost, i, j, nL, -1, key))
    return None


def simplify(path):
    """grid path -> segments per layer and via points"""
    segs, vias = [], []
    run = [path[0]]
    for p in path[1:]:
        if p[2] != run[-1][2]:
            vias.append((p[0], p[1]))
            if len(run) > 1:
                segs.append(run)
            run = [p]
            continue
        run.append(p)
    if len(run) > 1:
        segs.append(run)
    out = []
    for run in segs:
        pts = [run[0]]
        for a, b, c in zip(run, run[1:], run[2:]):
            if (round(b[0] - a[0], 3), round(b[1] - a[1], 3)) != (round(c[0] - b[0], 3), round(c[1] - b[1], 3)):
                pts.append(b)
        pts.append(run[-1])
        for a, b in zip(pts, pts[1:]):
            out.append((a[2], round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3)))
    return out, vias


def main():
    geom = json.load(open(sys.argv[1]))
    # [{"net", "start": [x, y, L], "goal": [x, y, L], "stub"/"tail": [[x, y], ...] hand escapes, "cost": {...}}]
    jobs = json.load(open(sys.argv[2]))
    out_path = sys.argv[3]
    grid = Grid(geom, 84.0, 96.0, 132.0, 134.0)
    extra_s, extra_v, result = [], [], []
    for job in jobs:
        track, via = build(grid, job["net"], extra_s, extra_v)
        path = astar(grid, track, via, tuple(job["start"]), tuple(job["goal"]),
                     job.get("cost", {"F": 1.3, "In2": 1.0, "B": 1.0}), job.get("via_cost", 2.5))
        if path is None:
            print("NO PATH", job["net"])
            result.append({"net": job["net"], "segs": [], "vias": []})
            continue
        segs, vias = simplify(path)
        for key, L in (("stub", job["start"][2]), ("tail", job["goal"][2])):   # hand escapes at fine-pitch pads
            pts = job.get(key, [])
            segs += [(L, a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:])]
        L = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs)
        print(job["net"], "length %.1f mm, %d segments, %d vias" % (L, len(segs), len(vias)))
        result.append({"net": job["net"], "segs": segs, "vias": vias})
        for s in segs:
            extra_s.append([s[0], job["net"], s[1], s[2], s[3], s[4], TRACK_W])
        for x, y in vias:
            extra_v.append([x, y, VIA_D, VIA_DRILL, job["net"]])
    json.dump(result, open(out_path, "w"), indent=1)


if __name__ == "__main__":
    main()
