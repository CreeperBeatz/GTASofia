"""c38_09 (Geo Milev South, blk.240 + the Фантастико / office row): the handmade details.

- worn desire paths across the courtyards between the blocks;
- a row of bollards in front of the Фантастико entrance keeping cars off the pavement;
- benches by the Фантастико doors, by the office entrances and by blk.240, with a bin or two.
Everything follows the terrain; nothing stands in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
import ks.roads as RO

BOLLARDS = [(x, 318.5) for x in (5952.0, 5957.0, 5962.0, 5967.0)]   # in front of Фантастико
BENCHES = [(5944.3, 328.1, 350.0), (5941.5, 324.6, 350.0),          # by the Фантастико doors
           (5928.7, 292.0, 20.0), (5922.4, 298.4, 20.0),            # by the office entrances
           (5845.3, 234.7, 120.0), (5835.3, 238.9, 120.0)]          # by blk.240
BINS = [(5947.0, 326.5), (5843.0, 236.5)]


def _lane_and_houses(cell):
    near = box(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                        if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)])
    houses = unary_union([Polygon(b["ring"]).buffer(.25) for b in D.buildings if Polygon(b["ring"]).intersects(near)])
    shapely.prepare(lane); shapely.prepare(houses)
    return lane, houses


def _z_at(s, x, y):
    """Prop height offset: paved surfaces sit a bit higher than the bare yard."""
    for k in ("path_paved", "pavement", "steps", "path_unpaved"):
        g = s.get(k)
        if g is not None and g.contains(Point(x, y)): return .13
    return .06


def _worn(m, cell, segs, r, lod):
    """Worn dirt paths: the lines people actually walk (crossing -> gate/bench) plus a couple of
    random chords, draped as soil over whatever ground the courtyard is made of."""
    s = surfaces(cell)
    base = s.get("yard")
    if base is None: return
    if s.get("grass") is not None and not s["grass"].is_empty: base = unary_union([base, s["grass"]])
    cut = unary_union([s[k] for k in ("building", "carriageway", "parking", "path_paved", "pavement",
                                      "tram_bed", "steps") if s.get(k) is not None and not s[k].is_empty])
    free = base.difference(cut.buffer(.3))
    strips = [st for st in (LineString([a, b]).buffer(1.0, cap_style=2).intersection(free) for a, b in segs)
              if not st.is_empty and st.area > 15]
    if lod == 0:
        parts = [g for g in (free.geoms if free.geom_type.startswith("Multi") else [free]) if g.area > 250]
        parts.sort(key=lambda g: -g.area)
        for g in parts[:4]:
            xy = np.asarray(g.exterior.coords)[:-1]
            i, j = r.randrange(len(xy)), r.randrange(len(xy))
            if i == j: continue
            st = LineString([xy[i], xy[j]]).buffer(1.1, cap_style=2).intersection(g)
            if not st.is_empty and st.area > 20: strips.append(st)
    else:
        strips = strips[:2]
    if not strips: return
    m.drape("soil", unary_union(strips), dz=.10, step=2.0 if lod == 0 else 4.0)


WALK = [((5845.1, 222.8), (5845.3, 234.7)),       # crossing -> bench by blk.240
        ((5843.7, 212.8), (5835.3, 238.9)),
        ((5924.9, 204.2), (5928.7, 292.0)),       # tram stop -> the office benches
        ((5969.0, 239.0), (5944.3, 328.1))]       # bus stop -> Фантастико door


def build(cell, m, lod):
    r = rng(cell, "detail")
    _worn(m, cell, WALK, r, lod)


def place(cell):
    s = surfaces("c38_09")
    for x, y in BOLLARDS:
        yield "furniture/bollard", x, y, ground(x, y) + _z_at(s, x, y), 0.0, 1.0
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, ground(x, y) + _z_at(s, x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + _z_at(s, x, y), 0.0, 1.0