"""c31_-22: villa streets of Simeonovo North (Елисавета Вазова, Жени Патева,
Илко Ешкенази, Захария Шумлянска). 1-2 floor houses with big gardens on a slope.
Place details the generic modules leave empty: worn paths and gravel drives from
house to street, low wire fences flanking the drives, clothes lines in side yards.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, ground, rng
from ks import roads as R

CELL = "c31_-22"
FENCE_P = .55          # share of plots that get a wire fence
CLOTHES_P = .30        # share of houses with a clothes line
PATH_M = ["gravel", "soil", "paving"]


def _near_roads(bx):
    near = bx.buffer(45)
    out = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        L = R.line(r)
        if L.intersects(near):
            out.append((r, L))
    return out


def _front(poly, L, w2):
    """(S, E, dirv, corners) : start at building boundary, end at the kerb, outward dir."""
    c = poly.centroid
    F = L.interpolate(L.project(c))
    dv = np.array([c.x - F.x, c.y - F.y], dtype=float)
    n = np.linalg.norm(dv)
    if n < 1.5:
        return None
    dv /= n
    ray = LineString([(c.x, c.y), (c.x + dv[0] * 80, c.y + dv[1] * 80)])
    inter = ray.intersection(poly.boundary)
    if inter.is_empty:
        return None
    pts = shapely.get_coordinates(inter)
    S = min(pts, key=lambda p: math.dist(p, (c.x, c.y)))
    E = (F.x + dv[0] * (w2 + .05), F.y + dv[1] * (w2 + .05))
    return S, E, dv, F


def _fence_seg(m, a, b, color="#9a968c"):
    """One run of low wire fence: concrete posts, three wires, following the slope."""
    Lg = LineString([a, b])
    ln = Lg.length
    if ln < 1.6:
        return
    n = max(2, int(ln / 2.4) + 1)
    ts = [i / (n - 1) for i in range(n)]
    tops = []
    for t in ts:
        x, y = Lg.interpolate(t, normalized=True).coords[0]
        g = ground(x, y)
        m.box("concrete", (x, y, g + .62), (.09, .09, 1.24), 0, color)
        tops.append((x, y, g))
    for h in (.45, .85, 1.22):
        m.tube("metal", [(x, y, g + h) for x, y, g in tops], .013, 4, "#7e7c76")


def build(cell, m, lod):
    if lod != 0 or cell != CELL:
        return
    bx = box(*D.cells[cell]["bounds"])
    roads = _near_roads(bx)
    if not roads:
        return
    blds = [(b, Polygon(b.ring)) for b in D.in_cell("buildings", cell)]
    hs = shapely.union_all([p for _, p in blds])
    kerbs = shapely.union_all([L.buffer(r["width"] / 2, cap_style=2) for r, L in roads])
    for b, poly in blds:
        kind = b.get("kind") or ""
        if kind in ("shed",) or kind == "utility":
            continue
        r = rng(b["id"], "yard")
        best = min(((L.distance(poly), r_, L) for r_, L in roads), key=lambda t: t[0])
        d, rr, L = best
        if d > 32:
            continue
        w2 = rr["width"] / 2
        fr = _front(poly, L, w2)
        if not fr:
            continue
        S, E, dv, F = fr
        garage = kind in ("garage", "garages")
        wd = 3.0 if garage else 1.3
        path = LineString([S, E]).buffer(wd / 2, cap_style=2).intersection(bx)
        path = path.difference(hs).difference(kerbs)
        if not path.is_empty and path.area > .5:
            mat = "gravel" if garage else PATH_M[r.randrange(3)]
            dz = .075 + .02 * r.random()
            m.drape(mat, path, dz, 4, color={"gravel": None, "soil": "#8d8272", "paving": "#b6b1a6"}[mat])
        if garage:
            continue
        # wire fences flanking the drive, from the front corners to the kerb
        if r.random() < FENCE_P:
            ring = list(poly.exterior.coords)[:-1]
            # front edge = ring edge whose midpoint is closest to F
            fe, fi = 1e9, 0
            for i in range(len(ring)):
                a = np.array(ring[i]); q = np.array(ring[(i + 1) % len(ring)])
                dm = np.linalg.norm((a + q) / 2 - np.array([F.x, F.y]))
                if dm < fe:
                    fe, fi = dm, i
            for i in (fi, (fi + 1) % len(ring)):
                C = np.array(ring[i], dtype=float)
                sc = float((C - np.array([F.x, F.y])) @ dv)
                t = sc - (w2 + .6)
                if t < 2.0 or t > 26:
                    continue
                C2 = C - dv * t
                seg = LineString([tuple(C), tuple(C2)]).intersection(bx)
                if seg.is_empty:
                    continue
                parts = [g for g in shapely.get_parts(seg) if g.geom_type == "LineString" and g.length > 1.4]
                for g in parts:
                    _fence_seg(m, *g.coords)
        # clothes line in a side yard
        if r.random() < CLOTHES_P:
            perp = np.array([-dv[1], dv[0]])
            mid = (np.array(S) + np.array(E)) / 2
            c = poly.centroid
            for sgn in (1, -1):
                p1 = mid + perp * sgn * 3.5 + dv * 2.0
                p2 = mid + perp * sgn * 8.5 + dv * 2.0
                if shapely.Point(p1).within(hs) or shapely.Point(p2).within(hs):
                    continue
                if R.in_lane(*p1) or R.in_lane(*p2):
                    continue
                g1, g2 = ground(*p1), ground(*p2)
                m.tube("metal", [(p1[0], p1[1], g1), (p1[0], p1[1], g1 + 1.9)], .03, 5, "#8a8781")
                m.tube("metal", [(p2[0], p2[1], g2), (p2[0], p2[1], g2 + 1.9)], .03, 5, "#8a8781")
                m.tube("metal", [(p1[0], p1[1], g1 + 1.85), (p2[0], p2[1], g2 + 1.85)], .008, 4, "#6f6d68")
                for t in (.3, .62):
                    x = p1[0] + (p2[0] - p1[0]) * t
                    y = p1[1] + (p2[1] - p1[1]) * t
                    z = g1 + (g2 - g1) * t
                    col = r.choice(["#d8d4c6", "#cfd6da", "#c9b896"])
                    m.quad("fabric", (x, y, z + 1.8), (x + .12, y + .5, z + 1.8), (x + .12, y + .5, z + .95), (x, y, z + .95), col)
                    m.quad("fabric", (x, y, z + .95), (x + .12, y + .5, z + .95), (x + .12, y + .5, z + 1.8), (x, y, z + 1.8), col)
                break


def place(cell):
    if cell != CELL:
        return
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    for i, t in enumerate(trees):
        if i % 9:
            continue
        x, y = t["x"] + 2.2, t["y"] - 1.6
        if R.in_lane(x, y):
            continue
        yield "furniture/bench", x, y, ground(x, y) + .02, rng(t["x"], "bench").uniform(0, 360), 1.0
    for p in D.points.get("waste_disposal", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        if R.in_lane(x, y):
            x, y = R.push_out(x, y) or (x, y)
        yield "furniture/container", x, y, ground(x, y) + .02, 0, 1.0
        bx2, by2 = x + 1.6, y + .4
        if R.in_lane(bx2, by2):
            bx2, by2 = R.push_out(bx2, by2) or (x, y)
        yield "furniture/bin_steel", bx2, by2, ground(bx2, by2) + .02, 30, 1.0