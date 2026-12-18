"""c32_-23: the low "Sveta Magdalena" estate (ж.к. Света Магдалена) on the northern slope of Simeonovo.
2-3 floor plaster blocks of the 1990s-2000s along Св. Мария Магдалина and Асен Овчаров, a row of garages
and sheds behind them, everything else is grass and trees. The map has no footways here at all, so people
made their own: this file lays the worn dirt tracks from the kerb to every front door, a gravel yard in
front of the garage cluster, and the shared waste containers the estate actually has."""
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
    """(centre line, width, kind) of every real road near the cell, car roads only."""
    out = []
    for r in D.roads:
        if r["kind"] in ("footway", "path"): continue
        pts = [tuple(p[:2]) for p in r["pts"]]
        if len(pts) < 2: continue
        ln = LineString(pts)
        if not ln.intersects(cell_box("c32_-23").buffer(120)): continue
        out.append((ln, float(r.get("width") or 6.0)))
    return out


def _door(b):
    """Point just outside the wall most likely to carry the front door (middle of the main free edge)."""
    ring = [tuple(p[:2]) for p in b.ring]
    e = b.main_edge()
    i = e["i"]; p = np.asarray(ring[i]); q = np.asarray(ring[(i + 1) % len(ring)])
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([d[1], -d[0]]) / L                      # outline is CCW: this points out
    return (p + q) / 2 + n * .6, n


def _track(b, box, keep):
    """Worn dirt track from the front door to the edge of the nearest car road: the polygon of it."""
    got = _door(b)
    if not got: return None
    start, n = got
    best = None
    for ln, w in _roads():
        q = ln.interpolate(ln.project(Point(start)))
        dv = np.asarray([start[0] - q.x, start[1] - q.y]); dist = float(np.hypot(*dv))
        if dist < w / 2 + 1.2: continue                  # the door already opens on the road
        if best is None or dist < best[0]: best = (dist, q, w, dv / dist)
    if best is None: return None
    dist, q, w, u = best
    if dist > 55 or float(np.dot(n, u)) < .05: return None    # door does not face the road
    end = np.asarray([q.x, q.y]) + u * (w / 2 + .3)
    g = LineString([tuple(start), tuple(end)]).buffer(1.35, cap_style=1, join_style="round")
    g = g.intersection(box).difference(keep)
    return g if g.area > 3 else None


def _keep(cell, box):
    sf = surfaces(cell)
    parts = []
    for k in ("building", "carriageway", "water", "tram_bed", "cut"):
        g = sf.get(k)
        if g is None: continue
        parts += list(g.geoms) if g.geom_type.startswith("Multi") else [g]
    return unary_union(parts) if parts else shapely.Polygon()


GARAGES = ("w392355177", "w392355183", "w392355170", "w392355171", "w448883276", "w171993588")


def build(cell, m, lod):
    if lod > 1: return
    box = cell_box(cell); keep = _keep(cell, box)
    tracks = []
    for b in D.in_cell("buildings", cell):
        g = _track(b, box, keep)
        if g is not None: tracks.append(g)
    if tracks:
        m.drape("soil", unary_union(tracks), .09, 4 if lod == 0 else 14)
    # gravel working yard in front of the garages, sheds and the old workshop
    if lod == 0:
        for bid in GARAGES:
            b = D.by_id.get(bid)
            if not b: continue
            g = shapely.Point(b["centre"]).buffer(9, resolution=8).intersection(box).difference(keep)
            if g.area > 6: m.drape("gravel", g, .09, 4)


def _spot(cell, x, y):
    """A place for a prop: on ground that is not a lane, not a building; returns (x, y, z) or None."""
    if R.in_lane(x, y, .5): return None
    sf = surfaces(cell)
    for k in ("building", "carriageway", "water", "cut"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return None
    box = cell_box(cell)
    if not box.buffer(-1).contains(Point(x, y)): return None
    return x, y, ground(x, y) + .06


def place(cell):
    r = rng(cell, "c32")
    for x, y, rot in ((4655.5, -6102.5, 20), (4658.5, -6101.5, 20), (4733.0, -6182.0, 105)):
        s = None
        for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5), (2.5, 2.5), (-2.5, -2.5)):
            s = _spot(cell, x + dx, y + dy)
            if s: break
        if not s: continue
        yield "furniture/container", s[0], s[1], s[2], rot + r.uniform(-8, 8), 1.0