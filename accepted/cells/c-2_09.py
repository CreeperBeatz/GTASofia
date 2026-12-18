"""Street details of c-2_09 (Овча купел, бл.2-3 area).

Paved entrance walks from every staircase of бл.2 (w167325546) and бл.3 (w167325623)
to the first hard surface, a small playground in the courtyard lawn south-west of
бл.3, a gravel apron in front of the garage row (w174908905), iron benches and a
container group at the entrances.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06}
SLAB = .12                        # entrance walk above the terrain (yard apron sits at .08)
STOP = ("pavement", "path_paved", "carriageway", "parking")
PG = (-2152.0, 230.0, 7.5)        # playground: centre x, y, radius - the courtyard lawn


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _ent(b, e):
    """Entrance point + outward normal from one entrance record of a building."""
    ring = b.ring; i = e["edge"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p, q)
    if L < 1e-6 or not (0 <= e["at"] <= L): return None
    t = e["at"] / L
    nx, ny = b.edges[i]["normal"]
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), (nx, ny)


def _ways(m, cell, sf, b):
    """A 1.6 m paving_slab walk from every entrance out to the pavement or road."""
    cb = cell_box(cell)
    for e in (b.entrances or []):
        got = _ent(b, e)
        if got is None: continue
        (x0, y0), (nx, ny) = got
        pts = [(x0, y0)]; s = 0.0
        while s < 46.0:
            s += .25
            x, y = x0 + nx * s, y0 + ny * s
            if not cb.contains(Point(x, y)): break
            c = _cls(sf, x, y)
            if c == "building": break
            if c in STOP:
                pts.append((x0 + nx * (s - .12), y0 + ny * (s - .12))); break
            pts.append((x, y))
        if len(pts) < 2 or math.dist(pts[0], pts[-1]) < 2.5: continue
        m.ribbon("paving_slab", pts, 1.6, lambda xs, ys: ground(xs, ys) + SLAB)


def build(cell, m, lod):
    sf = surfaces(cell)
    cb = cell_box(cell)
    for bid in ("w167325623", "w167325546"):
        b = next((b for b in D.buildings if b.id == bid), None)
        if b is not None: _ways(m, cell, sf, b)

    # ---- playground: sand drape with a low kerb, equipment comes from place()
    r = rng("c-2_09", "playground")
    cx, cy, rad = PG
    a0 = r.uniform(0, 2 * math.pi); pts = []
    for i in range(18):
        a = a0 + 2 * math.pi * i / 18
        rr = rad * (1 + .14 * (r.random() * 2 - 1))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    blob = Polygon(pts).intersection(cb)
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    sand = blob.difference(hs.buffer(.2))
    if not sand.is_empty:
        m.drape("sand", sand, .09, 4)
        if not lod:
            m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .18), (-.05, .18)],
                    list(sand.exterior.coords), closed=True,
                    z=lambda xs, ys: ground(xs, ys), caps=False)

    # ---- gravel apron around the garage row
    g = next((b for b in D.buildings if b.id == "w174908905"), None)
    if g is not None:
        band = (g.poly().buffer(2.4, join_style=2)
                .difference(g.poly().buffer(.05)).intersection(cb))
        if not band.is_empty: m.drape("gravel", band, .11, 4)


def place(cell):
    sf = surfaces(cell)
    r = rng("c-2_09", "props")
    free = lambda x, y, mg=.5: (not R.in_lane(x, y, mg)) and \
        _cls(sf, x, y) in ("grass", "yard", "bare", "wood", "path_unpaved")

    # ---- benches beside the entrance walks, facing away from the blocks
    for bid in ("w167325623", "w167325546"):
        b = next((b for b in D.buildings if b.id == bid), None)
        if b is None: continue
        for j, e in enumerate(b.entrances or []):
            got = _ent(b, e)
            if got is None: continue
            (x0, y0), (nx, ny) = got
            tx, ty = -ny, nx
            side = 2.5 if j % 2 == 0 else -2.5
            x, y = x0 + nx * 3.4 + tx * side, y0 + ny * 3.4 + ty * side
            if not free(x, y): continue
            rot = math.degrees(math.atan2(ny, nx)) + r.uniform(-8, 8)
            nm = "furniture/bench_iron" if r.random() < .7 else "furniture/bench"
            yield nm, x, y, _z(sf, x, y), rot, 1.0

    # ---- container group by the busiest entrance of бл.3
    b3 = next((b for b in D.buildings if b.id == "w167325623"), None)
    if b3 is not None and b3.entrances:
        got = _ent(b3, b3.entrances[0])
        if got:
            (x0, y0), (nx, ny) = got
            tx, ty = -ny, nx
            deg = math.degrees(math.atan2(ty, tx))
            bx, by = x0 + nx * 7.5 + tx * 4.2, y0 + ny * 7.5 + ty * 4.2
            for k in range(2):
                x, y = bx + tx * (k * 2.7 - 1.35), by + ty * (k * 2.7 - 1.35)
                if not free(x, y, 1.0): continue
                if R.blocks_lane(x, y, deg, 2.3, 1.1): continue
                yield ("furniture/container_green" if k else "furniture/container"), \
                    x, y, _z(sf, x, y), deg, 1.0

    # ---- playground equipment on the sand, one bench watching it
    cx, cy = PG[0], PG[1]
    for nm, dx, dy, rot in (("furniture/swing", -3.0, -1.6, 15),
                            ("furniture/slide", 2.6, 1.2, 100),
                            ("furniture/climbing_frame", -0.6, 3.4, 25)):
        x, y = cx + dx, cy + dy
        if not free(x, y, 1.0): continue
        yield nm, x, y, _z(sf, x, y) + .03, rot + r.uniform(-6, 6), 1.0
    x, y = cx + 6.0, cy - 3.0
    if free(x, y):
        yield "furniture/bench_iron", x, y, _z(sf, x, y), \
            math.degrees(math.atan2(cy - y, cx - x)), 1.0