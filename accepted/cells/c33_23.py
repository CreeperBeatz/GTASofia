"""c33_23 - the east end of Hadzhi Dimitar: the 123 m slab bl. 110, bl. 111/111A/111B,
the St Dimiter church and its yard, the market hall, the small retail row by the
church and the playground point at the north-east corner (4982, 3193).

Courtyard details seen in the district: worn gravel paths from the stair doors of
the slabs, benches by the entrances and at the bus stop on Ul. Vasil Petleshkov,
a sand play pit with a slide and a swing at the mapped playground point (there is
no mapped playground area there), picnic tables for the cafe in front of the
retail unit by the church, gravel apron round the church.
"""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CX, CY = 4900.0, 3100.0                  # cell centre (4800-5000, 3000-3200)

PATH_W = 1.7
PATH_DZ = .17
APRON_L, APRON_D = 3.2, 2.0
APRON_DZ = .17
BENCH_OFF = 3.1
PIT = 6.4                               # sand pit side
PIT_H = .24                             # timber curb height
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .13,
      "carriageway": .0, "building": .0, "industrial": .02}

@functools.lru_cache(None)
def _polys():
    return [b.poly() for b in D.buildings
            if abs(b["centre"][0] - CX) < 150 and abs(b["centre"][1] - CY) < 150]

def _free(x, y, m=.5):
    if R.in_lane(x, y, m): return False
    p = Point(x, y)
    return not any(g.contains(p) for g in _polys())

def _edge(b, i, at=None, off=0.0):
    ring = b.ring; e = b.edges[i]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    at = L / 2 if at is None else min(max(at, 0.0), L)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    x, y = p[0] + dx * at, p[1] + dy * at
    nx, ny = dy, -dx
    return (x + nx * off, y + ny * off), math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(ny, nx))

def _sf(cell):
    return surfaces(cell)

def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None

def _z(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y) or "yard", .06)


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    for b in D.in_cell("buildings", cell):
        for e in b["entrances"]:
            if e["kind"] != "staircase": continue
            (x, y), abearing, nbearing = _edge(b, e["edge"], e["at"], 0.0)
            ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
            er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
            cx, cy = x + nx * (APRON_D / 2 + .1), y + ny * (APRON_D / 2 + .1)
            ring = [(cx + ex * u + nx * v, cy + ey * u + ny * v)
                    for u, v in ((-APRON_L / 2, -APRON_D / 2), (APRON_L / 2, -APRON_D / 2),
                                 (APRON_L / 2, APRON_D / 2), (-APRON_L / 2, APRON_D / 2))]
            m.drape("concrete", shapely.Polygon(ring), APRON_DZ, 2)
            pts = [(x + nx * (APRON_D + .1), y + ny * (APRON_D + .1))]
            t = APRON_D + 1.3
            while t < 14.0:
                px, py = x + nx * t, y + ny * t
                if R.in_lane(px, py, .3): break
                pts.append((px, py)); t += 1.2
            if len(pts) >= 2:
                m.drape("gravel", shapely.LineString(pts).buffer(PATH_W / 2, cap_style=1, join_style=2), PATH_DZ, 2)
    # church yard: a worn gravel ring round the church building
    ch = D.by_id.get("w166922383")
    if ch is not None:
        ring = list(ch.ring)
        off = 2.6
        g = shapely.Polygon(ring).buffer(off, join_style=1)
        gi = shapely.Polygon(ring).buffer(-.2)
        ringg = g.difference(gi)
        m.drape("gravel", ringg, .17, 2.0)
    # sand play pit at the mapped playground point (no area there)
    px, py = 4981.9, 3193.3
    if _free(px, py, 1.0):
        h = PIT / 2
        zg = float(ground(px, py))
        ring = [(px - h, py - h), (px + h, py - h), (px + h, py + h), (px - h, py + h)]
        m.prism("wood", ring, zg - .15, zg + PIT_H, top=False, color="#8a6e52")   # timber curb
        m.drape("sand", shapely.box(px - h + .18, py - h + .18, px + h - .18, py + h - .18), .15, 2)


def place(cell):
    sf = _sf(cell)
    out = []
    for b in D.in_cell("buildings", cell):
        for e in b["entrances"]:
            if e["kind"] != "staircase": continue
            (x, y), abearing, nbearing = _edge(b, e["edge"], e["at"], 0.0)
            ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
            er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
            for s in (-2.6, 2.6):
                bx, by = x + nx * BENCH_OFF + ex * s, y + ny * BENCH_OFF + ey * s
                if _free(bx, by):
                    out.append(("furniture/bench_iron", bx, by, _z(sf, bx, by), nbearing, .95))
    # benches by the bus stop on Ul. Vasil Petleshkov
    for p in D.points["bus_stop"]:
        if p["cell"] != "c33_23": continue
        x, y = p["x"], p["y"]
        for s in (-1.4, 1.4):
            bx, by = x + 2.6, y + s
            if _free(bx, by):
                out.append(("furniture/bench", bx, by, _z(sf, bx, by), 180.0, 1.0))
    # church: two benches in the yard, facing the church from the south
    ch = D.by_id.get("w166922383")
    if ch is not None:
        cx, cy = ch["centre"]
        for s in (-3.0, 3.0):
            bx, by = cx + s, cy - 9.0
            if _free(bx, by):
                out.append(("furniture/bench_iron", bx, by, _z(sf, bx, by), 90.0, .95))
    # cafe terrace: the longest facade with open ground in front (the north edge
    # faces the market wall, so the terrace goes on the street side)
    rt = D.by_id.get("w315685995")
    if rt is not None:
        best = None
        for i, e in enumerate(rt["edges"]):
            (px, py), a_b, n_b = _edge(rt, i, None, 0.0)
            ar = math.radians(n_b)
            if not _free(px + math.cos(ar) * 4.2, py + math.sin(ar) * 4.2, .8): continue
            if best is None or e["len"] > best[0]: best = (e["len"], i, px, py, a_b, n_b)
        if best is not None:
            _, _, x, y, abearing, nbearing = best
            ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
            er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
            for s in (-3.2, 0.0, 3.2):
                tx, ty = x + nx * 4.2 + ex * s, y + ny * 4.2 + ey * s
                if not _free(tx, ty, .8): continue
                out.append(("furniture/picnic_table", tx, ty, _z(sf, tx, ty), abearing, 1.0))
                for sgn, rot in ((1, nbearing + 180), (-1, nbearing)):   # bench each side, facing the table
                    bx, by = tx + nx * sgn * 1.3, ty + ny * sgn * 1.3
                    if _free(bx, by, .4):
                        out.append(("furniture/bench_flat", bx, by, _z(sf, bx, by), rot, .9))
    # playground point: slide + swing round the sand pit
    px, py = 4981.9, 3193.3
    r = rng("c33_23", "playground")
    if _free(px, py, 1.0):
        out.append(("furniture/slide", px - 4.6, py + 1.0, _z(sf, px - 4.6, py + 1.0), r.uniform(0, 360), 1.0))
        out.append(("furniture/swing", px + 4.4, py - .6, _z(sf, px + 4.4, py - .6), r.uniform(0, 360), 1.0))
    return out