"""Street edges of the villa quarter c-2_-7 (Boyana NW).

What a real yard here adds on top of the plain ground module:
  * concrete drive aprons from the lane to every garage and house door,
  * worn soil paths where people really walk from the pavement to the door,
  * cut soil beds with shrubs along the house fronts,
  * one Soviet transformer cabinet beside the garage row on Резньовете.
Everything lies on the terrain (drapes at 0.07..0.16 m, below the 0.2 m lane
test) or is small solid furniture; nothing stands in a lane or inside a
building, and every polygon is clipped to the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, kit, rng, surfaces
from ks import roads as R

# garages/sheds that get a drive, houses with a drive
DRIVES = ["w484814986", "w484814939", "w484814937", "w484814977", "w484817522",
          "w484817526", "w484817527", "w484814969", "w484817529", "w170718656",
          "w484814938", "w170741596", "w170741729", "w170718658", "w484814995",
          "w170741674", "w170718660"]
# houses with a worn path from the pavement to the door
WORN = ["w170741729", "w170741596", "w484814969", "w170718658", "w484814995"]
# houses with a cut soil bed and shrubs along the front
BEDS = ["w170741729", "w170718658", "w484814969", "w170741596", "w170718656",
        "w484814938", "w484817529", "w170741674", "w171185406", "w484814991"]


def _road_near(b, roads):
    """Nearest drivable road centre line to the building centre."""
    best = None
    c = Point(b.centre)
    for rd in roads:
        l = R.line(rd)
        d = l.distance(c)
        if best is None or d < best[0]:
            best = (d, l, rd)
    return best


def _drive(m, b, roads, others, clip, r):
    """Concrete apron from the carriageway edge to the wall of b, clipped to the cell."""
    d, l, rd = _road_near(b, roads)
    if not 2.5 < d < 45:
        return
    c = Point(b.centre)
    p = l.interpolate(l.project(c))
    u = shapely.Point(c.x - p.x, c.y - p.y)
    u = (c.x - p.x, c.y - p.y)
    n = math.hypot(*u) or 1.0
    a = shapely.Point(p.x + u[0] / n * (rd["width"] / 2 - .25), p.y + u[1] / n * (rd["width"] / 2 - .25))
    ring = b.poly().exterior
    e = ring.interpolate(ring.project(a))
    t = (e.x - a.x, e.y - a.y)
    L = math.hypot(*t)
    if L < 2.5:
        return
    t = (t[0] / L, t[1] / L)
    nn = (-t[1], t[0])
    hw = r.uniform(1.3, 1.6)
    q = Polygon([(a.x + nn[0] * hw, a.y + nn[1] * hw), (e.x + nn[0] * hw, e.y + nn[1] * hw),
                 (e.x - nn[0] * hw, e.y - nn[1] * hw), (a.x - nn[0] * hw, a.y - nn[1] * hw)])
    if q.intersection(others).area > 1.0:                       # crosses a neighbour
        return
    q = q.intersection(clip)
    if q.is_empty or q.area < 4:
        return
    m.drape("concrete", q, .16, 2.0, "#a5a199")


def _worn(m, b, pav, clip):
    """Worn soil path: the part of the walk from the door towards the pavement."""
    e = b.main_edge()
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    ray = LineString([(mx + nx * .4, my + ny * .4), (mx + nx * 9, my + ny * 9)])
    hit = ray.intersection(pav)
    for part in getattr(hit, "geoms", [hit]):
        if part.is_empty or part.geom_type != "LineString" or part.length < 3:
            continue
        g = part.buffer(.7, cap_style=2).intersection(clip)
        if g.is_empty or g.area < 3:
            continue
        m.drape("soil", g, .09, 1.5, "#9c8f7d")


def _bed(m, b, clip):
    """Cut soil bed strip along the street front of a house."""
    e = b.main_edge()
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    nx, ny = e["normal"]
    L = math.dist(p, q)
    if L < 4:
        return None
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    g = Polygon([(p[0] + nx * .15, p[1] + ny * .15), (q[0] + nx * .15, q[1] + ny * .15),
                 (q[0] + nx * 1.9, q[1] + ny * 1.9), (p[0] + nx * 1.9, p[1] + ny * 1.9)])
    g = g.intersection(clip)
    if g.is_empty or g.area < 4:
        return None
    m.drape("soil", g, .07, 2.0, "#8f7f6a")
    return g


def _shrub(m, x, y, h, r):
    """Clipped shrub: one rounded kit-hedge blob on a short axis, leaf cards not boxes."""
    z = ground(x, y)
    a = r.uniform(0, math.pi)
    L = r.uniform(.5, .95)
    P = np.array([[x - math.cos(a) * L / 2, y - math.sin(a) * L / 2],
                  [x + math.cos(a) * L / 2, y + math.sin(a) * L / 2]])
    kit.hedge(m, P, [z, z], h, 0, r, half=r.uniform(.32, .46))


def _hut(m, x, y, rot):
    """Soviet transformer cabinet: grey concrete box, door and vent louvres facing the lane."""
    z = ground(x, y)
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)

    def pt(lx, ly):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca)

    m.box("concrete", (x, y, z + 1.05), (1.7, 1.0, 2.1), rot, "#9b9e9c")
    m.box("concrete", (x, y, z + 2.16), (1.82, 1.12, .12), rot, "#8d908e")
    dx, dy = pt(0, .52)
    m.box("metal_dark", (dx, dy, z + .95), (.95, .05, 1.7), rot, "#7e8280")
    for k in range(3):
        vx, vy = pt(-.28 + k * .28, .52)
        m.box("metal_dark", (vx, vy, z + 1.62), (.2, .04, .06), rot, "#6d716f")


def build(cell, m, lod):
    if lod:
        return
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0], bx[1], bx[2], bx[3])
    sf = surfaces(cell)
    pav = sf.get("pavement")
    bs = {b.id: b for b in D.in_cell("buildings", cell)}
    roads = [r for r in R.drivable() if R.line(r).intersects(clip.buffer(60))]
    others = shapely.union_all([b.poly() for b in D.buildings if b.cell == cell])
    for i in DRIVES:
        b = bs.get(i)
        if b:
            _drive(m, b, roads, others, clip, rng(i, "drv"))
    if pav is not None:
        for i in WORN:
            b = bs.get(i)
            if b:
                _worn(m, b, pav, clip)
    for i in BEDS:
        b = bs.get(i)
        if not b:
            continue
        g = _bed(m, b, clip)
        if g is None:
            continue
        e = b.main_edge()
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        r = rng(i, "shrub")
        k = r.randint(2, 3)
        for j in range(k):
            t = (j + r.uniform(.25, .75)) / k
            x = p[0] + (q[0] - p[0]) * t + nx * r.uniform(.8, 1.5)
            y = p[1] + (q[1] - p[1]) * t + ny * r.uniform(.8, 1.5)
            if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1):
                continue
            if R.in_lane(x, y, 1.0):
                continue
            _shrub(m, x, y, r.uniform(.7, 1.1), r)
    # transformer cabinet beside the garage row on Резньовете, door to the lane
    x, y = R.push_out(-2066.5, -2852.0, 1.2)
    if x is not None and not R.in_lane(x, y, .8):
        _hut(m, x, y, -6)