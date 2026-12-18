"""c37_-21 - the village edge of Simeonovo East on buil. Sveti Kliment Ohridski.

Old houses with gardens along the boulevard, the Rekmaritsa stream in a shallow
wooded gully, the Hancheto bus stops, a shavarma kiosk in the new villa at
"Arh. Borislav Stoyanov" and the К и К commerce ATM. What the generic modules
leave empty: the stream bed, worn village paths, small fenced gardens, wood
piles, clothes lines, bins and benches at the stops, the kiosk shopfront.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, Wall, kit
from ks import roads as R
from parts.shops import shopfront

CELL = "c37_-21"
X0, Y0, X1, Y1 = D.cells[CELL]["bounds"]

# ------------------------------------------------------------------ helpers (copied, this file stands alone)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_ALLB = shapely.union_all([b.poly() for b in D.buildings if b.cell == CELL and b.poly().intersects(shapely.box(X0, Y0, X1, Y1).buffer(30))])


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.contains(p): return k
    return None


def _free(sf, x, y, margin=1.2):
    """True on open ground: not a road/building, out of the lanes, clear of every wall."""
    if _cls(sf, x, y) in (None, "building", "cut", "carriageway", "tram_bed", "water"): return False
    if R.in_lane(x, y, .5): return False
    if _ALLB.distance(Point(x, y)) < margin: return False
    return True


def _spot_near(sf, cx, cy, rad, r, tries=260, margin=1.2):
    """A free spot within rad metres of (cx, cy), deterministic."""
    for _ in range(tries):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(3.0, rad)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if not (X0 + 1 < x < X1 - 1 and Y0 + 1 < y < Y1 - 1): continue
        if _free(sf, x, y, margin): return x, y
    return None


def _tube(m, mat, p0, p1, rad, col, sides=6):
    m.tube(mat, [p0, p1], rad, sides, col)


WOODCOL = ["#8a6f4d", "#7d6547", "#94795a", "#6f5b41", "#87714f"]
BARK = ["#6d5844", "#75604a", "#5f4c3a", "#7a6650"]
METAL = "#6a6e70"
FABRIC = ["#d8d4c8", "#c8ccd0", "#d0c4b0", "#b9c2c6", "#ded8cc"]


def _woodpile(m, x, y, rot, r, lod, sf):
    """A pyramid of firewood against a wall: the village smells of it in January."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    if any(not _free(sf, x + ca * s * 1.1, y + sa * s * 1.1, .35) for s in (-1, 1)): return
    if not _free(sf, x - sa * .6, y + ca * .6, .35) or not _free(sf, x + sa * .6, y - ca * .6, .35): return
    z = float(ground(x, y))
    if lod:
        m.box("wood", (x, y, z + .45), (2.2, .8, .9), rot, r.choice(BARK))
        return
    ln = 2.1 + r.uniform(-.15, .15)
    for row in range(4):
        n = 4 - row
        for k in range(n):
            off = (k - (n - 1) / 2) * .27
            px, py = x - sa * off, y + ca * off
            pz = z + .12 + row * .235
            rad = .105 + r.uniform(-.012, .02)
            col = r.choice(BARK) if r.random() < .4 else r.choice(WOODCOL)
            m.tube("bark" if col in BARK else "wood",
                   [(px - ca * ln / 2, py - sa * ln / 2, pz), (px + ca * ln / 2, py + sa * ln / 2, pz)],
                   rad, 6, col)


def _clothesline(m, x, y, rot, r, lod, sf):
    """Two steel poles and a sagging line with a couple of cloths."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    L = 5.5 + r.uniform(-.5, .5)
    ends = []
    for s in (-1, 1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        if not _free(sf, px, py, .8): return
        ends.append((px, py, float(ground(px, py))))
    if lod:
        for px, py, pz in ends: _tube(m, "metal_dark", (px, py, pz), (px, py, pz + 2.1), .03, "#565a5c", 5)
        return
    tops = []
    for px, py, pz in ends:
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.15)], .035, 6, "#565a5c")
        tops.append((px, py, pz + 2.0))
    (ax, ay, az), (bx, by, bz) = tops
    mid = ((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2 - .18)
    m.tube("metal", [(ax, ay, az), mid], .012, 4, "#3f4244")
    m.tube("metal", [mid, (bx, by, bz)], .012, 4, "#3f4244")
    for t in (.3, .55, .78):
        if r.random() < .35: continue
        px = ax + (bx - ax) * t; py = ay + (by - ay) * t; pz = az + (bz - az) * t - .17
        w = .5 + r.uniform(-.1, .2); h = .65 + r.uniform(-.1, .25)
        nx, ny = -sa * w / 2, ca * w / 2
        col = r.choice(FABRIC)
        m.quad("fabric", (px - nx, py - ny, pz), (px + nx, py + ny, pz),
               (px + nx + r.uniform(-.06, .06), py + ny + r.uniform(-.06, .06), pz - h),
               (px - nx + r.uniform(-.06, .06), py - ny + r.uniform(-.06, .06), pz - h), col)


def _garden(m, cx, cy, w, d, rot, r, lod, fence, sf):
    """A small plot: soil bed, low fence (hedge or wire with posts), a tree or two."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = [(cx + ca * u - sa * v, cy + sa * u + ca * v)
            for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    if any(not _free(sf, px, py, .6) for px, py in ring): return      # the plot must stand clear of walls and lanes
    bed = Polygon(ring)
    m.drape("soil", bed, .05, 2.0, "#6d5a44")
    if lod > 1: return
    loop = ring + [ring[0]]
    if fence == "hedge":
        z = [float(ground(px, py)) for px, py in loop]
        kit.hedge(m, loop, z, .55 + r.uniform(-.05, .1), lod, r, half=.3)
    else:                                                                            # wire fence, posts every ~2 m
        pts = []
        for i in range(4):
            (ax, ay), (bx, by) = loop[i], loop[i + 1]
            n = max(1, int(math.hypot(bx - ax, by - ay) / 2.0))
            for k in range(n): pts.append((ax + (bx - ax) * k / n, ay + (by - ay) * k / n))
        pts.append(pts[0])
        line = LineString(pts).difference(R._lane_area(.5))
        segs = [list(g.coords) for g in getattr(line, "geoms", [line]) if g.geom_type == "LineString" and g.length > .3]
        for sg in segs:
            zs = [float(ground(px, py)) for px, py in sg]
            for (px, py), pz in zip(sg, zs):
                m.tube("metal_dark", [(px, py, pz), (px, py, pz + 1.05)], .028, 5, "#5c5148")
            for h in (.45, .95):
                for k in range(len(sg) - 1):
                    (px, py), pz = sg[k], zs[k]
                    qx, qy = sg[k + 1]
                    m.tube("metal", [(px, py, pz + h), (qx, qy, zs[k + 1] + h)], .008, 4, "#77706a")
    # a few young shrubs in the bed
    if lod == 0:
        for k in range(3):
            u = -w / 2 + (k + 1) * w / 4
            px, py = cx + ca * u + r.uniform(-.4, .4), cy + sa * u + r.uniform(-.4, .4)
            kit.add(m, "tree/shrub", 0, pos=(px, py, float(ground(px, py)) + .05), rot=r.uniform(0, 360), scale=.55 + r.uniform(-.1, .15))


def _worn_path(m, pts, wdt, r):
    """A dirt strip people actually walk: gravel-soil, draped on the terrain."""
    g = LineString(pts).buffer(wdt / 2, cap_style=2, join_style=2)
    m.drape("gravel", g, .035, 2.0, "#8d7f68")


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != CELL: return
    sf = surfaces(cell)
    r = rng(cell, "village")
    box = shapely.box(X0, Y0, X1, Y1)

    # ---- the Rekmaritsa: a shallow brook in the wood gully (kept off the roads)
    stream = None
    for l in D.in_cell("lines", cell):
        if l.get("kind") == "waterway=stream":
            stream = l
    if stream and lod < 2:
        pts = [(p[0], p[1]) for p in stream["pts"]]
        line = LineString(pts).intersection(box.buffer(.5))
        parts = [line] if line.geom_type == "LineString" else list(line.geoms)
        road = shapely.union_all([LineString(p[:2] for p in rr["pts"]).buffer(rr["width"] / 2 + .3)
                                  for rr in D.in_cell("roads", cell) if rr.get("kind") in ("track", "residential", "secondary")])
        for g in parts:
            water = g.buffer(.85).difference(road)
            m.drape("gravel", water, .04, 2.0, "#7c7264")
            m.drape("water", g.buffer(.55).difference(road), .09, 2.0, "#4e5a52")

    # ---- the shavarma kiosk in the new villa (POI edge 3, "Shavaritsa") + К и К ATM
    b = D.by_id["w264429013"]
    e = b.edges[3]
    w = Wall(b.ring[3], b.ring[4], b.z0, b.zg)
    if lod < 2 and w.L > 4:
        u0 = min(max(13.52 - 4.2, .4), w.L - 4.4)
        shopfront(m, w, u0, u0 + 4.0, b.zg - b.z0, 3.1, lod, r, name="Шаварика", kind="shop=kiosk")
    # ATM machine by the door side, on the yard
    ax, ay = 5751.1, -5653.0
    if _free(sf, ax, ay, 1.0):
        z = float(ground(ax, ay))
        m.box("plastic", (ax, ay, z + .7), (.75, .55, 1.4), 0, "#7a7f82")
        m.quad("flat", (ax - .19, ay + .285, z + 1.18), (ax + .19, ay + .285, z + 1.18),
               (ax + .19, ay + .285, z + .88), (ax - .19, ay + .285, z + .88), "#20242a")

    # ---- village life around the old houses
    houses = {b.id: b for b in D.buildings if b.cell == cell}
    gardens = [("w264429019", "hedge"), ("w264429018", "hedge"), ("w264429008", "wire"), ("w440410987", "hedge")]
    for bid, fence in gardens:
        b = houses.get(bid)
        if not b: continue
        s = _spot_near(sf, b.centre[0], b.centre[1], 16, rng(bid, "garden"), margin=4.6)
        if not s: continue
        _garden(m, s[0], s[1], 6.5, 4.5, rng(bid, "grot").uniform(0, 180), rng(bid, "gard"), lod, fence, sf)
    for bid in ("w440410885", "w440410823", "w440410922", "w440410881"):            # wood by the sheds
        b = houses.get(bid)
        if not b: continue
        s = _spot_near(sf, b.centre[0], b.centre[1], 10, rng(bid, "wood"), margin=1.8)
        if s: _woodpile(m, s[0], s[1], rng(bid, "wrot").uniform(0, 180), rng(bid, "wl"), lod, sf)
    for bid in ("w264429013", "w440411001", "w264429018", "w440410973"):            # clothes lines in the backs
        b = houses.get(bid)
        if not b: continue
        s = _spot_near(sf, b.centre[0], b.centre[1], 13, rng(bid, "line"), margin=3.4)
        if s: _clothesline(m, s[0], s[1], rng(bid, "lrot").uniform(0, 180), rng(bid, "cl"), lod, sf)

    # ---- worn paths: from the Hancheto stops down past the kiosk and the shops
    if lod < 2:
        stops = [p for p in D.points.get("bus_stop", []) if p.get("cell") == cell]
        for p in stops:
            sx, sy = p["x"], p["y"]
            q = R.push_out(sx, sy, 1.2)
            if not q: continue
            _worn_path(m, [(q[0], q[1]), (q[0] - 6, q[1] - 4), (q[0] - 14, q[1] - 9)], 1.1, r)


# ------------------------------------------------------------------ place
def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    r = rng(cell, "place")
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        # a bin and a bench a few metres along the pavement from the shelter
        for want, off in (("furniture/bin_steel", 6.0), ("furniture/bench", -7.0)):
            bx, by = _beside(sf, p["x"], p["y"], off, r)
            if bx is None: continue
            yield want, bx, by, float(ground(bx, by)) + .13, _face_road(bx, by), 1.0


def _beside(sf, x, y, along, r):
    """Walk `along` metres down the street from (x, y), stand on the pavement."""
    near = min(D.in_cell("roads", CELL), key=lambda rr: LineString(rr["pts"]).distance(Point(x, y)))
    line = LineString(near["pts"])
    s = line.project(Point(x, y)) + along
    if not (0 < s < line.length): return None, None
    c = line.interpolate(s)
    a = line.interpolate(min(line.length, s + .5)); b = line.interpolate(max(0, s - .5))
    n = np.array([-(a.y - b.y), a.x - b.x], float); n /= np.linalg.norm(n) or 1
    for side in (1, -1):
        for off in (2.2, 3.0, 3.8, 4.6):
            px, py = c.x + n[0] * side * off, c.y + n[1] * side * off
            if _cls(sf, px, py) in ("pavement", "path_paved") and not R.in_lane(px, py, .3):
                return px, py
    return None, None


def _face_road(x, y):
    near = min(D.in_cell("roads", CELL), key=lambda rr: LineString(rr["pts"]).distance(Point(x, y)))
    line = LineString(near["pts"])
    q = nearest_points(Point(x, y), line)[1]
    return math.degrees(math.atan2(q.y - y, q.x - x))