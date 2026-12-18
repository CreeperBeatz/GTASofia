"""c-13_03 - Gorna banya south-east: a villa quarter of 1-2 floor houses, four small
apartment blocks and a cluster of garages/sheds on the Каменист път and Ехо lanes.

The generic modules leave the ground of the yards empty. This file adds what a person
who lives there knows: concrete doorstep slabs and garage aprons connecting house and
garage to the pavement, worn gravel in the garage yards, two clothes lines with sheets
on them, a bench under the roadside trees and one waste container by the sheds.
Nothing goes into a traffic lane, into a building or across the pavement.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, Mesh
from ks import roads as R

CELL = "c-13_03"

DOOR_W, DOOR_D = 1.6, 1.2       # doorstep slab in front of a house door
APRON_W, APRON_D = 3.2, 4.5     # concrete apron in front of a garage / shed
SLAB = 0.08                     # slabs sit 2 cm above the yard (pavement is at .13)
GRAV = 0.07                     # worn gravel of the garage yards
LINE_H = 1.9                    # clothes-line posts
SHEET = ["#d8d4c6", "#96665c", "#7d8288", "#c9b795"]     # faded sheets on the line


def _rect(mid, n, w, d, gap):
    """rectangle w (along the wall) x d (outwards), starting gap metres out from mid."""
    t = np.array([n[1], -n[0]])
    c = np.asarray(mid) + np.asarray(n) * (gap + d / 2)
    ring = [c + n * (d / 2) * sy + t * (w / 2) * sx for sy, sx in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    return Polygon(ring)


def build(cell, m, lod):
    if lod: return                                     # lod 1+: nothing, the cell reads fine from far
    sf = surfaces(cell)
    pav, road = sf.get("pavement"), sf.get("carriageway")
    gy = unary_union([g for g in (sf.get("yard"), sf.get("grass")) if g is not None and not g.is_empty])
    keepout = unary_union([g for g in (pav, road) if g is not None and not g.is_empty]).buffer(0.05)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cellbox = SBox(x0, y0, x1, y1)
    r = rng(cell, "details")

    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "yes", "apartments", "garage", "shed"): continue
        cand = [e for e in b.edges if e.get("road") and e.get("road_dist", 99) < 20]
        if not cand: continue
        e = min(cand, key=lambda q: q["road_dist"])
        i = e["i"]
        p = np.array(b.ring[i][:2]); q = np.array(b.ring[(i + 1) % len(b.ring)][:2])
        d = q - p; L = float(np.hypot(*d))
        if L < 1.2: continue
        d = d / L
        n = np.array(d)[[1, 0]] * np.array([1, -1])               # outward for a ccw ring
        c = np.mean([np.array(pt[:2]) for pt in b.ring], axis=0)
        if np.dot(n, (p + q) / 2 - c) < 0: n = -n
        mid = (p + q) / 2

        small = b.area < 60 and b.levels == 1                    # garages and sheds get an apron
        if small or b.kind in ("garage", "shed"):
            g = _rect(mid, n, min(max(L, APRON_W), 7.0), APRON_D, 0.2).intersection(cellbox).difference(keepout)
            if g.area > 1.0: m.drape("concrete", g, SLAB, 2.0, color="#b7b3aa")
            # worn gravel work yard on the side the doors do not face: try both
            # perpendiculars, keep the one that leaves the bigger pad (tie: west)
            s1 = np.array([-n[1], n[0]])
            pads = []
            for s in (s1, -s1):
                g2 = _rect(mid + s * (L / 2 + 2.2), s, 4.5, 3.0, 0.0).intersection(gy).difference(keepout).intersection(cellbox)
                pads.append((g2.area, -g2.centroid.x if g2.area else 0.0, g2))
            a, _, g2 = max(pads, key=lambda p: (p[0], p[1]))
            if a > 2.0: m.drape("gravel", g2, GRAV, 2.0)
        else:
            g = _rect(mid, n, DOOR_W, DOOR_D, 0.15).intersection(cellbox).difference(keepout)
            if g.area > 0.8: m.drape("concrete", g, SLAB, 2.0, color="#b7b3aa")

    # ---- the shed's blank west face: wood stacks and vines, not a bare wall
    for b in D.in_cell("buildings", cell):
        if b.kind != "shed" or b.area < 60: continue
        ring = [np.array(pt[:2]) for pt in b.ring]
        c = np.mean(ring, axis=0)
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            d = q - p; L = float(np.hypot(*d))
            if L < 3.0: continue
            n = np.array([d[1], -d[0]]) / L                      # outward for a ccw ring
            if np.dot(n, (p + q) / 2 - c) < 0: n = -n
            if n[0] > -0.4: continue                             # only the west-facing faces
            t = np.array([n[1], -n[0]])
            base = (p + q) / 2 + n * 0.45
            ang = math.degrees(math.atan2(d[1], d[0]))
            m.box("wood", (*base, ground(*base) + 0.45), (min(L - 1.5, 2.4), 0.55, 0.9), rot=ang, color="#7d6748")
            for k in range(2):                                   # vine cards climbing the wall
                u = 0.2 + 0.5 * k
                px, py = p + d * u + n * 0.12
                z0 = ground(px, py)
                m.quad("leaf", (px - t[0] * .9, py - t[1] * .9, z0 + .1), (px + t[0] * .9, py + t[1] * .9, z0 + .1),
                       (px + t[0] * .9 + n[0] * .12, py + t[1] * .9 + n[1] * .12, z0 + 2.0), (px - t[0] * .9 + n[0] * .12, py - t[1] * .9 + n[1] * .12, z0 + 2.0),
                       uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color="#77855c")

    # ---- clothes lines in the two garage yards (posts, wire, a few sheets)
    for (a, bb) in (((-4302.6, -802.2), (-4302.9, -805.2)), ((-4312.5, -842.5), (-4314.5, -841.0))):
        za, zb = ground(*a), ground(*bb)
        if R.in_lane(*a) or R.in_lane(*bb): continue
        for (px, py), pz in ((a, za), (bb, zb)):
            m.tube("metal_dark", [(px, py, pz - 0.1), (px, py, pz + LINE_H)], 0.03, 5)
        m.tube("metal_dark", [(a[0], a[1], za + LINE_H), (bb[0], bb[1], zb + LINE_H)], 0.006, 4)
        for k in range(3):
            t = 0.25 + 0.25 * k
            x = a[0] + (bb[0] - a[0]) * t; y = a[1] + (bb[1] - a[1]) * t
            z = za + (zb - za) * t + LINE_H - 0.06
            w = 0.35 + 0.2 * r.random(); h = 0.8 + 0.3 * r.random()
            t2 = np.array([bb[0] - a[0], bb[1] - a[1]]); t2 /= np.hypot(*t2)
            s = np.array([t2[1], -t2[0]]) * 0.06
            m.quad("fabric", (x - t2[0] * w, y - t2[1] * w, z), (x + t2[0] * w, y + t2[1] * w, z),
                   (x + t2[0] * w + s[0], y + t2[1] * w + s[1], z - h), (x - t2[0] * w + s[0], y - t2[1] * w + s[1], z - h),
                   color=SHEET[int(r.random() * len(SHEET))])
    m.cover(cell)


def place(cell):
    sf = surfaces(cell)
    pav = sf.get("pavement"); road = sf.get("carriageway")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    roadg = unary_union([g for g in (road,) if g is not None and not g.is_empty])
    # two benches under the trees that stand by the pavement
    cands = []
    for p in trees:
        pt = Point(p["x"], p["y"])
        if not (x0 <= p["x"] < x1 and y0 <= p["y"] < y1): continue
        if pav is not None and 0.4 < pav.distance(pt) < 3.5 and not roadg.intersects(pt.buffer(1.2)):
            cands.append((p["x"], p["y"]))
    cands.sort()
    for x, y in cands[:2]:
        # face the road
        rp = roadg.exterior.coords if roadg.geom_type == "Polygon" else list(roadg.geoms[0].exterior.coords)
        near = min(rp, key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)
        rot = math.degrees(math.atan2(near[1] - y, near[0] - x))
        yield "furniture/bench", x, y, ground(x, y), rot, 1.0
    # one waste container where the sheds are, out of the lane
    cx, cy = -4313.5, -844.5
    if not R.in_lane(cx, cy):
        yield "furniture/container_green", cx, cy, ground(cx, cy), 90.0, 1.0