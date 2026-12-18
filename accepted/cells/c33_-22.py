"""c33_-22: six new plaster houses of the 2000s in a row along the unnamed residential street that climbs
from the roundabout up towards Simeonovo, each on its own grass plot with a few trees. The street already
has pavements and cars parked two deep; what the plot lacks is the shortcut its owners drive and walk:
a worn dirt track from the kerb to each front door, and the shared waste container at the middle of the row."""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R


@functools.lru_cache(None)
def _roads():
    out = []
    for r in D.roads:
        if r["kind"] in ("footway", "path"): continue
        pts = [tuple(p[:2]) for p in r["pts"]]
        if len(pts) < 2: continue
        ln = LineString(pts)
        if not ln.intersects(cell_box("c33_-22").buffer(120)): continue
        out.append((ln, float(r.get("width") or 6.0)))
    return out


def _door(b):
    ring = [tuple(p[:2]) for p in b.ring]
    e = b.main_edge()
    i = e["i"]; p = np.asarray(ring[i]); q = np.asarray(ring[(i + 1) % len(ring)])
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([d[1], -d[0]]) / L
    return (p + q) / 2 + n * .6, n


def _track(b, box, keep):
    got = _door(b)
    if not got: return None
    start, n = got
    best = None
    for ln, w in _roads():
        q = ln.interpolate(ln.project(Point(start)))
        dv = np.asarray([start[0] - q.x, start[1] - q.y]); dist = float(np.hypot(*dv))
        if dist < w / 2 + 1.2: continue
        if best is None or dist < best[0]: best = (dist, q, w, dv / dist)
    if best is None: return None
    dist, q, w, u = best
    if dist > 55 or float(np.dot(n, u)) < .05: return None
    end = np.asarray([q.x, q.y]) + u * (w / 2 + .3)
    g = LineString([tuple(start), tuple(end)]).buffer(1.35, cap_style=1, join_style="round")
    g = g.intersection(box).difference(keep)
    return g if g.area > 3 else None


def build(cell, m, lod):
    if lod > 1: return
    box = cell_box(cell)
    sf = surfaces(cell)
    parts = []
    for k in ("building", "carriageway", "water", "tram_bed", "cut"):
        g = sf.get(k)
        if g is None: continue
        parts += list(g.geoms) if g.geom_type.startswith("Multi") else [g]
    keep = unary_union(parts) if parts else shapely.Polygon()
    tracks = []
    for b in D.in_cell("buildings", cell):
        g = _track(b, box, keep)
        if g is not None: tracks.append(g)
    if tracks:
        m.drape("soil", unary_union(tracks), .09, 4 if lod == 0 else 14)


def _spot(cell, x, y):
    if R.in_lane(x, y, .5): return None
    sf = surfaces(cell)
    for k in ("building", "carriageway", "water", "cut"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return None
    if not cell_box(cell).buffer(-1).contains(Point(x, y)): return None
    return x, y, ground(x, y) + .06


def place(cell):
    r = rng(cell, "c33_22")
    for x, y, rot in ((4947.0, -5843.0, 15), (4949.5, -5842.0, 15)):
        s = None
        for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)):
            s = _spot(cell, x + dx, y + dy)
            if s: break
        if not s: continue
        yield "furniture/container", s[0], s[1], s[2], rot + r.uniform(-8, 8), 1.0