"""c41_22 - the dense low-rise side of Suhata Reka: brick co-op blocks, the 1950s
house row, the kindergarten by Иван Шонев and two 18 m panels (бл. 88, 89).

Worn dirt ribbons from every staircase entrance (marched along the facade normal
until a lane, a car, a pavement or the cell edge stops them), row strips joining
the stubs of one facade, worn doorstep patches at the doors. The house gardens
already have their fences from ground/barriers - nothing here duplicates them.
Benches: three outside the kindergarten, one at the shop by Сава Цонев, three at
the stairwells of the panels.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ = 0.09             # worn path rides over the yard patches (.045-.08), under the pavement (.13)
DOOR_DZ = 0.115       # doorstep wear sits 2.5 cm over the path: never coplanar with it
OK = ("yard", "grass", "path_paved", "path_unpaved", "wood", "flowerbed")
SOIL = ("#868991", "#7e8189", "#767981")        # compacted earth: cool tints cancel the soil
                                                # texture's rust, leaving a dark grey-brown (#40382e)
                                                # a clear step under the yard's grey soil (#535045)
GRAVEL = ("#a8a59e", "#9b9891", "#8e8b84")      # gravel spread: mid greys, darker than fresh paving
PDZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}

# name, x, y, rotation (deg, the way the bench faces), verified clear of lanes/buildings
PROPS = (("furniture/bench", 6570.4, 2877.0, -71.0),     # kindergarten, south facade
         ("furniture/bench", 6590.0, 2884.0, -71.0),     # kindergarten, east end
         ("furniture/bench_iron", 6449.3, 2910.2, 201.2),  # the shop by Сава Цонев
         ("furniture/bench", 6499.0, 2944.0, 111.1),     # stairwells of the panel
         ("furniture/bench", 6516.0, 2951.0, 111.1),
         ("furniture/bench", 6487.0, 2941.0, 111.1),
         ("furniture/bench", 6443.0, 2995.0, 120.4))     # бл. 89 stairwells


def _site(cell):
    bx = D.cells[cell]["bounds"]; near = sbox(*bx).buffer(30)
    lanes = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [sbox(1e7, 1e7, 1e7, 1e7)])
    blds = unary_union([b.poly().buffer(-.25) for b in D.buildings
                        if b.poly().intersects(near)] or [sbox(1e7, 1e7, 1e7, 1e7)])
    return surfaces(cell), sbox(*bx).buffer(-1.0), lanes, blds


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _clear(sf, inner, lanes, blds, x, y):
    pt = Point(x, y)
    if not inner.contains(pt) or lanes.contains(pt) or blds.contains(pt): return False
    return _cls(sf, x, y) in OK


def _ents(cell):
    """(building, edge, x, y, nx, ny, ux, uy) of every staircase entrance, 1.1 m out."""
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]; edges = {e["i"]: e for e in b.get("edges") or []}
        for e in b.get("entrances") or []:
            i = e["edge"]
            if i >= len(ring): continue
            p0, p1 = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if L < 1e-6: continue
            ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            n = edges.get(i, {}).get("normal") or (uy, -ux)
            nl = math.hypot(n[0], n[1]) or 1.0
            at = e.get("at", 0.0)
            out.append((b["id"], i, p0[0] + ux * at + n[0] / nl * 1.1,
                        p0[1] + uy * at + n[1] / nl * 1.1, n[0] / nl, n[1] / nl, ux, uy))
    return out


def _blob(cx, cy, rx, ry, ang, r, n=10, wob=.3):
    """one worn ellipse of dirt in front of a door"""
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + rx * k * math.cos(a) * ca - ry * k * math.sin(a) * sa,
             cy + rx * k * math.cos(a) * sa + ry * k * math.sin(a) * ca)
            for k, a in ((1 + wob * (r.random() - .5), 2 * math.pi * i / n) for i in range(n))]


def build(cell, m, lod):
    sf, inner, lanes, blds = _site(cell)
    step = 0.6 if lod == 0 else 1.5
    ok = lambda x, y: _clear(sf, inner, lanes, blds, x, y)
    tips = {}
    for bid, edge, x, y, nx, ny, ux, uy in _ents(cell):
        r = rng(bid, edge, round(x, 1), "path")
        # the doorstep: where the door mat, the milk crates and the cigarettes end up
        cx, cy = x + nx * 1.6, y + ny * 1.6
        if ok(cx, cy):
            tint = SOIL[(r.randrange(len(SOIL)))]
            m.polygon("soil", _blob(cx, cy, 1.7, 1.2, math.atan2(uy, ux), rng(bid, edge, round(x, 1), "door")),
                      ground(cx, cy) + DOOR_DZ, color=tint)
        if not ok(x, y): continue
        pts = [(x, y)]
        while len(pts) * step < 26:
            qx, qy = x + nx * step * len(pts), y + ny * step * len(pts)
            if not ok(qx, qy): break
            pts.append((qx, qy))
        if len(pts) < 2: continue
        mat, tint = ("soil", SOIL[r.randrange(len(SOIL))]) if r.random() < .72 \
            else ("gravel", GRAVEL[r.randrange(len(GRAVEL))])
        m.ribbon(mat, pts, 1.2 + .4 * r.random(), z=lambda xs, ys: ground(xs, ys) + DZ, color=tint)
        tips.setdefault((bid, edge), []).append(pts[-1])
    # the stubs of one facade are joined into the strip everybody actually walks
    for (bid, edge), tp in tips.items():
        for a, b in zip(tp, tp[1:]):
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            if d > 30: continue
            n = max(2, int(d / step))
            if any(not ok(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n)): continue
            r = rng(bid, edge, "row", round(a[0], 1), round(a[1], 1))
            m.ribbon("soil", [a, b], 1.0 + .35 * r.random(), z=lambda xs, ys: ground(xs, ys) + DZ,
                     color=SOIL[r.randrange(len(SOIL))])


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in PROPS:
        yield name, x, y, ground(x, y) + PDZ.get(_cls(sf, x, y), .07), rot, 1.0