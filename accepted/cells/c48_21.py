"""c48_21 — Vasil Levski East: a low-rise villa and garden district.

Hand details on top of the archetypes: worn concrete front paths from the pavement to
the front doors of the garden houses, and a gravel apron where the two garage sheds
open towards Дряновски манастир. Three benches on the tree-lined pavements.
Standalone: only ks imports (docs/CONTRACT.md)."""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Polygon, Point

from ks import D, ground, rng, surfaces
from ks import roads as R

# houses whose front path would run straight through a garden fence (barriers.py
# leaves gates only where a data path surface exists) — no path there
NO_PATH = set()

PATH_W = 1.0            # worn front path width, m
PATH_Z = 0.09           # sits over the yard surface (dz .06), under the pavement (dz .13)
PAV_Z = 0.15            # ...and just over the pavement where it meets it
CONC = ("#b6b2aa", "#c0bcb2", "#aaa69e", "#bcb8ae")     # worn concrete slabs, sun-faded
GRAVEL = "#b4b0a6"


def _polys(g):
    if g is None or g.is_empty: return
    for p in (g.geoms if g.geom_type.startswith("Multi") else [g]): yield p


def _fenced(cell, pav):
    """Yard edges that barriers.py fences along the pavement side (same rule, copied):
    a path crossing one of these would run into a solid fence."""
    sf = surfaces(cell)
    yards = sf.get("yard")
    if yards is None or pav is None: return []
    from ks.build import arch_of
    hp = [Polygon(b.ring) for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    pb = pav.buffer(0.9)
    out = []
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        for bl in (y.boundary.geoms if y.boundary.geom_type == "MultiLineString" else [y.boundary]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if shapely.LineString([p, q]).intersection(pb).length > 1.0:
                    out.append(shapely.LineString([p, q]))
    return out


def _door(b):
    """(point, outward normal) of the front door, exactly where house.py puts it."""
    ed = b.get("entrances") or []
    ei = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if ei is None: return None
    e = next((e for e in b["edges"] if e["i"] == ei), None)
    if not e or e.get("party", 0) > .5: return None
    ring = b["ring"]
    p = np.asarray(ring[e["i"]], float); q = np.asarray(ring[(e["i"] + 1) % len(ring)], float)
    L = float(np.hypot(*(q - p)))
    if L < 2.2: return None
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (b["area"] - 160) / 120)))))
    if n < 3: return None                                      # house.py: no door unless n >= 3
    s = L / n
    du = (n // 2) * s + (s - 1.0) / 2 + .5                     # door centre along the wall
    d = p + (q - p) * (du / L)
    nrm = np.asarray(e.get("normal") or [0, 0], float)
    c = np.asarray(Polygon(ring).centroid.coords[0], float)
    if np.linalg.norm(nrm) < 1e-6 or float(np.dot(nrm, d - c)) < 0: nrm = d - c
    nrm = nrm / np.linalg.norm(nrm)
    return d, nrm


def _front_path(m, b, cell, pav, blocked, lanes, fences, r):
    mine = {g for g in blocked if g.contains(Point(b["ring"][0])) or shapely.Point(b["centre"]).within(g.buffer(.01))}
    """A worn path from the front door to the nearest piece of pavement, if nothing
    (neighbour, car lane) is in the way."""
    got = _door(b)
    if not got: return
    d, nrm = got
    if pav is None or pav.is_empty: return
    n, q = shapely.ops.nearest_points(Point(d), pav.boundary)
    q = np.asarray(q.coords[0], float)
    L = float(np.hypot(*(q - d)))
    if L < 1.5 or L > 24: return
    blocked = [g for g in blocked if g not in mine]
    seg = shapely.LineString([d + nrm * .3, q])
    if any(g.intersects(seg) for g in blocked): return          # through a neighbour: no
    if lanes.intersects(seg): return                            # across a carriageway: no
    if any(f.intersects(seg) for f in fences): return           # into a fenced yard: no
    # one gentle bend, so the path is not a ruler line
    side = np.array([-(q - d)[1], (q - d)[0]]) / max(L, 1e-6)
    mid = d + (q - d) * .55 + side * r.uniform(-.8, .8)
    mseg = shapely.LineString([d + nrm * .3, mid, q])
    if any(g.intersects(mseg) for g in blocked) or lanes.intersects(mseg) or any(f.intersects(mseg) for f in fences):
        mid = d + (q - d) * .55
        mseg = shapely.LineString([d + nrm * .3, mid, q])
        if any(g.intersects(mseg) for g in blocked) or lanes.intersects(mseg) or any(f.intersects(mseg) for f in fences): return
    pts = [d + nrm * .3, mid, q + (q - mid) / max(np.hypot(*(q - mid)), 1e-6) * .4]
    zz = lambda xs, ys: np.where(shapely.contains(pav, shapely.points(xs, ys)), ground(xs, ys) + PAV_Z, ground(xs, ys) + PATH_Z)
    m.ribbon("paving", [tuple(p) for p in pts], PATH_W * r.uniform(.9, 1.1), zz, color=r.choice(CONC))


def _garage_apron(m):
    """Gravel where the two garage sheds at 7964-7975, 2641-2652 meet the street:
    a worn drive across the pavement edge up to the garage doors."""
    m.ribbon("gravel", [(7969.6, 2636.6), (7969.4, 2639.9)], 3.0,
             lambda xs, ys: ground(xs, ys) + .16, color=GRAVEL)
    m.ribbon("gravel", [(7965.2, 2639.9), (7969.4, 2639.9), (7973.6, 2639.9)], 2.0,
             lambda xs, ys: ground(xs, ys) + .16, color=GRAVEL)


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    pav = sf.get("pavement")
    from ks.build import arch_of                            # house yards only: sheds/garages get no path
    from ks import roads as RO
    blocked = [Polygon(b.ring).buffer(.15) for b in D.in_cell("buildings", cell)]
    lanes = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                               for r in RO.drivable() if not r["tunnel"] and not r["bridge"]])
    fences = _fenced(cell, pav)
    for b in D.in_cell("buildings", cell):
        if b["id"] in NO_PATH or arch_of(b) != "house": continue
        r = rng(b["id"], "path")
        _front_path(m, b, cell, pav, blocked, lanes, fences, r)
    _garage_apron(m)


def place(cell):
    """Benches by the pavement trees, one steel bin by the Dobrvski crossroads."""
    z = lambda x, y: ground(x, y) + .13
    yield "furniture/bench_iron", 7858.9, 2630.9, z(7858.9, 2630.9), 100.0, 1.0
    yield "furniture/bench_iron", 7910.4, 2707.0, z(7910.4, 2707.0), 30.0, 1.0
    yield "furniture/bench_iron", 7919.9, 2748.8, z(7919.9, 2748.8), 120.0, 0.95
    yield "furniture/bin_steel", 7913.0, 2708.0, z(7913.0, 2708.0), 20.0, 1.0