"""c33_-23: open grass slope below the top of Славка Славова street, with one old single-storey house
far back from the road. Nothing invented here but the one thing the data leaves empty: the worn track
from the kerb to that house's gate, which is what its owner walks every day."""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box


@functools.lru_cache(None)
def _roads():
    out = []
    for r in D.roads:
        if r["kind"] in ("footway", "path"): continue
        pts = [tuple(p[:2]) for p in r["pts"]]
        if len(pts) < 2: continue
        ln = LineString(pts)
        if not ln.intersects(cell_box("c33_-23").buffer(120)): continue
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
        got = _door(b)
        if not got: continue
        start, n = got
        best = None
        for ln, w in _roads():
            q = ln.interpolate(ln.project(Point(start)))
            dv = np.asarray([start[0] - q.x, start[1] - q.y]); dist = float(np.hypot(*dv))
            if dist < w / 2 + 1.2: continue
            if best is None or dist < best[0]: best = (dist, q, w, dv / dist)
        if best is None: continue
        dist, q, w, u = best
        if dist > 60 or float(np.dot(n, u)) < .05: continue
        end = np.asarray([q.x, q.y]) + u * (w / 2 + .3)
        g = LineString([tuple(start), tuple(end)]).buffer(1.2, cap_style=1, join_style="round")
        g = g.intersection(box).difference(keep)
        if g.area > 3: tracks.append(g)
    if tracks:
        m.drape("soil", unary_union(tracks), .09, 4 if lod == 0 else 14)