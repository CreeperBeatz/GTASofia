"""c58_-12 — the west end of бл. 404-410 and the shop strip by Обиколна.

What the shared modules leave empty here, made by hand (lod 0 only):
  - worn dirt paths from the staircase doors of the panel blocks to the paved
    footway network (the mapped paths stop short of most doors);
  - worn dirt aprons along the shop frontages (they have no mapped entrances);
  - two clothes lines in the courtyards between the blocks;
  - one small fenced garden plot (posts + wire, soil inside) by the shop strip;
Place: benches by the two playgrounds, a bin by the shop strip, one electric cabinet.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, cell_box

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.25          # worn dirt path
PATH_DZ = 0.085        # above grass/yard (0.06), below paved (0.13)
LINE_H = 1.95          # clothes-line pole
SAG = 0.22
LINE_L = 6.4           # distance between poles
FENCE_H = 0.95         # garden plot fence posts
PLOT_W, PLOT_D = 6.0, 4.2
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service "
            "motorway_link trunk_link secondary_link tertiary_link busway road".split())
CLOTH = ["#d8d4c8", "#8a99a8", "#a86858", "#7d8a70", "#c9b8a0", "#b8b0a0"]


def _nets(cell):
    """green / paved / solid / lanes / buildings around this cell, as the checker sees them."""
    sf = surfaces(cell)

    def G(*ks):
        gs = [sf[k] for k in ks if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else None
    paved = G("pavement", "path_paved")
    solid = G("building", "carriageway", "parking", "water", "tram_bed")
    green = G("grass", "yard", "wood")
    lane = shapely.union_all([LineString(r["pts"]).buffer(r["width"] / 2 + .4, cap_style=2)
                              for r in D.roads if r.get("kind") in DRIVE and not r.get("bridge") and not r.get("tunnel")])
    blds = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(cell_box(cell).buffer(30))])
    return paved, solid, green, lane, blds


def _cls(cell, sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _doors(b, out=1.4):
    """Door points on the ground, pushed `out` m out of the facade."""
    pts = []
    ring = b["ring"]
    for e in b.get("entrances") or []:
        i = e["edge"] % len(ring)
        p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        t = min(1.0, max(0.0, e["at"] / max(1e-6, float(np.linalg.norm(p1 - p0)))))
        q = p0 + (p1 - p0) * t + np.array(b["edges"][i]["normal"]) * out
        pts.append((float(q[0]), float(q[1])))
    return pts


def _worn_paths(cell, m, lod):
    if lod:
        return
    paved, solid, green, lane, blds = _nets(cell)
    if paved is None or green is None:
        return
    bx = cell_box(cell)
    made = 0
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "apartments" or made >= 6:
            continue
        r = rng(b["id"], "worn")
        for q in _doors(b):
            if made >= 6 or r.random() > .6:
                continue
            p = Point(*q)
            near = nearest_points(p, paved)[0]
            d = p.distance(near)
            if not 4 < d < 45:
                continue
            line = LineString([q, (near.x, near.y)])
            if line.buffer(1.2).intersection(paved).length / line.length > .4:
                continue                                  # already served
            g = line.buffer(PATH_W / 2, cap_style=2).intersection(bx).intersection(green) \
                  .difference(solid).difference(paved).difference(lane)
            if g.is_empty or g.area < 3:
                continue
            m.drape("soil", g, PATH_DZ, 2)
            made += 1


def _shop_aprons(cell, m, lod):
    """Worn dirt aprons along shop frontages that open onto yard, not paving.

    The shop strips have no mapped entrances, so _worn_paths never serves them;
    the yard in front of the glass stays pristine. A 1.1 m dirt band hugging each
    long facade is what decades of shoppers leave there.
    """
    if lod:
        return
    paved, solid, green, lane, _ = _nets(cell)
    if green is None:
        return
    sf = surfaces(cell)
    bx = cell_box(cell)

    def _yard_at(x, y, d):
        q = np.array([x, y]) + np.array(d)
        for k in ("yard", "grass", "path_paved", "pavement"):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(Point(*q)):
                return k
        return None

    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("retail", "service"):
            continue
        r = rng(b["id"], "apron")
        ring = b["ring"]
        for i, e in enumerate(b["edges"]):
            if e["len"] < 4.0 or r.random() > .8:
                continue
            p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            nrm = np.array(b["edges"][i]["normal"])
            a0, a1 = p0 + nrm * .9, p1 + nrm * .9
            if _yard_at(*a0, nrm * .6) not in ("yard", "grass") or _yard_at(*a1, nrm * .6) not in ("yard", "grass"):
                continue                                   # paving or another wall right outside
            line = LineString([tuple(a0), tuple(a1)])
            g = line.buffer(.55, cap_style=2).intersection(bx).intersection(green) \
                  .difference(solid).difference(paved).difference(lane)
            if g.is_empty or g.area < 2:
                continue
            m.drape("soil", g, .07, 2)


def _spots(cell, nets, n=3, seed="spot", db=7.5, dp=4.0, gap=30.0):
    """Open grass spots: far from buildings, lanes and paving, inside the cell."""
    _paved, _solid, green, lane, blds = nets
    if green is None:
        return []
    bx = cell_box(cell).buffer(-8)
    green = green.intersection(bx)
    x0, y0, x1, y1 = green.bounds
    out = []
    for x in np.arange(x0, x1, 5):
        for y in np.arange(y0, y1, 5):
            p = Point(float(x), float(y))
            if not green.contains(p):
                continue
            if blds.distance(p) < db or lane.distance(p) < 2.0:
                continue
            if _paved is not None and _paved.distance(p) < dp:
                continue
            if any(math.dist((x, y), q) < gap for q in out):
                continue
            out.append((float(x), float(y)))
    r = rng(cell, seed)
    r.shuffle(out)
    return out[:n]


def _clothes(m, x, y, ang, r):
    ux, uy = math.cos(ang), math.sin(ang)
    p0 = (x - ux * LINE_L / 2, y - uy * LINE_L / 2)
    p1 = (x + ux * LINE_L / 2, y + uy * LINE_L / 2)
    z0, z1 = float(ground(*p0)), float(ground(*p1))
    for q, zq in ((p0, z0), (p1, z1)):
        m.tube("metal", [(q[0], q[1], zq), (q[0], q[1], zq + LINE_H)], 0.028, 6, color="#8f9294")
    wire = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
             z0 + (z1 - z0) * t + LINE_H - SAG * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
    m.tube("metal_dark", wire, 0.007, 4)
    for t in r.sample([.3, .45, .6, .75], k=r.randint(2, 4)):
        i = int(t * 6)
        wx, wy, wz = wire[i]
        wd, hh = r.uniform(.55, .95), r.uniform(.6, .9)
        col = r.choice(CLOTH)
        sx, sy = -uy * .03, ux * .03
        m.quad("fabric", (wx - sx, wy - sy, wz), (wx + sx * 3 + ux * wd, wy + sy * 3 + uy * wd, wz),
               (wx + sx * 3 + ux * wd, wy + sy * 3 + uy * wd, wz - hh), (wx - sx, wy - sy, wz - hh), color=col)


def _garden(m, x, y, ang, r):
    """Small fenced plot: corner posts, three wires, soil inside, gate gap on one side."""
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    hw, hd = PLOT_W / 2, PLOT_D / 2
    corners = [(x + ux * a * hw + vx * b * hd, y + uy * a * hw + vy * b * hd) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    soil = Polygon(corners)
    m.drape("soil", soil, 0.05, 2)
    for i in range(4):
        p0, p1 = corners[i], corners[(i + 1) % 4]
        L = math.dist(p0, p1)
        k = max(1, round(L / 2.0))
        tops = []
        for j in range(k + 1):
            t = j / k
            qx, qy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            if i == 0 and abs(t - .5) < .18:              # gate gap
                continue
            zq = float(ground(qx, qy))
            m.box("concrete", (qx, qy, zq + FENCE_H / 2), (.07, .07, FENCE_H), rot=math.degrees(ang), color="#b0aca0")
            tops.append((qx, qy, zq))
        for h in (.35, .62, .9):
            m.tube("metal_dark", [(a, b, z + h) for a, b, z in tops], 0.008, 4)


def build(cell, m, lod):
    if lod:
        return
    _worn_paths(cell, m, lod)
    _shop_aprons(cell, m, lod)
    nets = _nets(cell)
    spots = _spots(cell, nets, n=3, seed="courtyard")
    r = rng(cell, "laundry")
    for i, (x, y) in enumerate(spots[:2]):
        _clothes(m, x, y, r.uniform(0, math.pi), rng(x, y, "line"))
    if len(spots) > 2:
        x, y = spots[2]
        _garden(m, x, y, rng(x, y, "garden").uniform(0, math.pi), rng(x, y, "garden"))


def place(cell):
    sf = surfaces(cell)
    _paved, _solid, green, lane, blds = _nets(cell)
    made = 0
    for p in D.points.get("playground", []):
        if p.get("cell") != cell or made >= 6:
            continue
        x, y = p["x"], p["y"]
        r = rng(x, y, "pgbench")
        for k in range(2):
            a = r.uniform(0, 2 * math.pi)
            bx, by = x + math.cos(a) * 3.2, y + math.sin(a) * 3.2
            if not (green and green.contains(Point(bx, by))) or lane.contains(Point(bx, by)) or blds.contains(Point(bx, by)):
                continue
            cls = _cls(cell, sf, bx, by)
            dz = .13 if cls in ("pavement", "path_paved", "cycleway") else .06 if cls in ("grass", "yard", "wood", "flowerbed") else .02
            rot = math.degrees(math.atan2(y - by, x - bx)) + r.uniform(-8, 8)   # sitter looks at the playground
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx, by, ground(bx, by) + dz, rot, 1.0
            made += 1
    # one bin and one electric cabinet by the shop strip
    for x, y, nm in ((9849.5, -3862.0, "furniture/bin_steel"), (9853.0, -3893.0, "furniture/cabinet")):
        if lane.contains(Point(x, y)) or blds.contains(Point(x, y)):
            continue
        cls = _cls(cell, sf, x, y)
        dz = .13 if cls in ("pavement", "path_paved") else .06 if cls in ("grass", "yard") else .02
        yield nm, x, y, ground(x, y) + dz, rng(x, y, nm).uniform(0, 360), 1.0