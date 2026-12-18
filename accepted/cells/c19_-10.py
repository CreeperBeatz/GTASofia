"""c19_-10 - the Cherni vrah boulevard bend at Krastova vada centre.

What the shared modules leave open: the three construction sites on the west stand as bare
concrete cages on empty dirt, and the yard between boulevard and slabs is trampled nowhere.
This file adds what a real Sofia building site and yard have: steel hoarding panels on posts
round each site with one open gate edge, worn dirt paths from the pavement to the slab fronts
and to the small houses on Bratzitsov, a clothes line in one yard, and - at the mapped bus
stop, which the furniture module misses because its point key is "stop" not "bus_stop" -
the shelter, the stop sign, a bin, two benches and two containers.
Sizes are in named constants below; all heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, Mesh
from ks import roads as R

# ---- sizes (m) -----------------------------------------------------------------
SITE_OFF = 1.2         # hoarding stands this far outside the construction footprint
HOARD_H = 2.2          # panel height
PANEL_W = 2.4          # panel width between posts
POST = 0.07            # square post
HOARD_COLS = ["#8d9494", "#7e8a8e", "#a19a8c", "#6f7a7e", "#a8946f"]
PATH_W = 1.2           # worn dirt path
PATH_DZ = 0.07         # ... stands this far above the terrain
CLOTH_H = 1.75         # clothes line
STOP = (2128.17, -3547.74)          # the mapped bus stop node (key "stop", on w1099874349)
SITES = ("w1156811789", "w1156811791", "w1156811790")
SLABS = ("w1156811793", "w174324969")        # worn paths pavement -> these fronts
VILLAS = ("w174325023", "w902784545", "w174325047")


def _clip(cell):
    return shapely.box(*D.cells[cell]["bounds"]).buffer(-1.0)


def _near_roads(clip):
    out = []
    for r in R.drivable():
        g = R.line(r)
        if g.intersects(clip.buffer(30)):
            out.append((g, r["width"] / 2.0))
    return out


def _front(b):
    """Point 0.5 m in front of the wall that faces the street, and its outward normal."""
    e = b.main_edge()
    Rr = b["ring"]
    p, q = np.array(Rr[e["i"]], float), np.array(Rr[(e["i"] + 1) % len(Rr)], float)
    n = np.array(e["normal"], float)
    n = n / (np.linalg.norm(n) or 1)
    return (p + q) / 2 + n * 0.5, n


def _nearest(roads, p):
    best, cp, bw = 1e9, None, 6.0
    for g, hw in roads:
        d = g.distance(shapely.Point(p))
        if d < best:
            best, cp, bw = d, g.interpolate(g.project(shapely.Point(p))), hw
    n = np.array(p) - np.array(cp.coords[0])
    n = n / (np.linalg.norm(n) or 1)
    return np.array(cp.coords[0]), n, bw


def _path(m, pts):
    """Worn dirt: a ribbon following the terrain, clipped to the cell."""
    line = shapely.LineString(pts).intersection(_CLIP)
    parts = [l.coords for l in getattr(line, "geoms", [line]) if l.geom_type == "LineString" and l.length > 0.5]
    for c in parts:
        m.ribbon("soil", np.array(c), PATH_W, lambda x, y: ground(x, y) + PATH_DZ, color="#b7a98f")


def _hoard(m, poly, roads, lane, hs, r):
    """Steel hoarding on posts round a construction footprint, one edge left open as the gate."""
    rp = poly.buffer(SITE_OFF).difference(poly).intersection(_CLIP)   # a site may reach over the cell edge
    for part in [p for p in getattr(rp, "geoms", [rp]) if getattr(p, "geom_type", "") == "Polygon" and p.area > 6]:
        ring = list(part.exterior.coords)[:-1]
        edges = list(zip(ring, ring[1:] + ring[:1]))
        edges = [(a, b) for a, b in edges
                 if poly.distance(shapely.Point(*((np.array(a) + np.array(b)) / 2))) > 0.6]   # drop the site-wall edge
        mid = [(np.array((a[0] + b[0]) / 2), np.array((a[1] + b[1]) / 2)) for a, b in edges]
        gate = min(range(len(edges)), key=lambda i: min(g.distance(shapely.Point(*mid[i])) for g, _ in roads))
        for i, (a, b) in enumerate(edges):
            t = np.array(b) - np.array(a)
            L = float(np.linalg.norm(t))
            if L < 1.0:
                continue
            t = t / L
            ang = math.degrees(math.atan2(t[1], t[0]))
            col = r.choice(HOARD_COLS)
            n = max(1, int(round(L / PANEL_W)))
            if i == gate:
                n = 0                                    # the open gate edge
            for k in range(n):
                p = np.array(a) + t * (L * (k + 0.5) / n)
                if lane.contains(shapely.Point(*p)) or any(h.contains(shapely.Point(*p)) for h in hs):
                    continue
                z = ground(*p)
                m.box("metal", (p[0], p[1], z + HOARD_H / 2), (L / n - 0.08, 0.06, HOARD_H), ang, col)
                m.box("metal_dark", (p[0], p[1], z + HOARD_H + 0.03), (L / n - 0.08, 0.10, 0.06), ang, "#5c5f5e")
            for k in range(n + 1):
                if n == 0:
                    break                                # gate edge: its corners belong to the neighbours
                p = np.array(a) + t * (L * k / n)
                if lane.contains(shapely.Point(*p)) or any(h.contains(shapely.Point(*p)) for h in hs):
                    continue
                z = ground(*p)
                m.box("metal_dark", (p[0], p[1], z + (HOARD_H + 0.15) / 2 - 0.05), (POST, POST, HOARD_H + 0.15), ang, "#565b58")


def _clothes(m, p, t):
    a, b = np.array(p) - np.array(t) * 2.1, np.array(p) + np.array(t) * 2.1
    for q in (a, b):
        m.tube("metal", [(q[0], q[1], ground(*q) - 0.05), (q[0], q[1], ground(*q) + CLOTH_H)], 0.03, 4, "#8b8f8c")
    mid = (np.array(p)[0], np.array(p)[1], ground(*p) + CLOTH_H - 0.12)
    m.tube("metal", [(a[0], a[1], ground(*a) + CLOTH_H), mid, (b[0], b[1], ground(*b) + CLOTH_H)], 0.008, 4, "#9aa0a0")


def build(cell, m, lod):
    global _CLIP
    _CLIP = _clip(cell)
    roads = _near_roads(_CLIP)
    lane = shapely.union_all([g.buffer(hw - 0.1, cap_style=2) for g, hw in roads])
    shapely.prepare(lane)
    hs = [b.poly() for b in D.buildings if b.poly().intersects(_CLIP.buffer(2.0))]
    byid = {b["id"]: b for b in D.buildings}
    if lod == 0:
        for sid in SITES:
            b = byid.get(sid)
            if b is None:
                continue
            _hoard(m, b.poly(), roads, lane, hs, rng(sid, "hoard"))
    # worn paths: pavement edge -> slab fronts
    for sid in SLABS:
        b = byid.get(sid)
        if b is None:
            continue
        r = rng(sid, "path")
        f, n = _front(b)
        c, ndir, hw = _nearest(roads, f)
        d = float(np.dot(np.array(f) - c, ndir))
        if d < 3.0:
            continue
        mid = (np.array(f) + c + ndir * (hw + 0.25)) / 2 + np.array([ndir[1], -ndir[0]]) * r.uniform(-1.5, 1.5)
        _path(m, [f, mid, c + ndir * (hw + 0.25)])
    # worn paths: villa fronts -> the Bratzitsov street at the cell edge
    for sid in VILLAS:
        b = byid.get(sid)
        if b is None:
            continue
        r = rng(sid, "path")
        f, n = _front(b)
        c, ndir, hw = _nearest(roads, f)
        if float(np.dot(np.array(f) - c, ndir)) < 3.0:
            continue
        mid = (np.array(f) + c + ndir * (hw + 0.25)) / 2 + np.array([ndir[1], -ndir[0]]) * r.uniform(-1.0, 1.0)
        _path(m, [f, mid, c + ndir * (hw + 0.25)])
    # one clothes line in the yard of the middle villa
    b = byid.get("w902784545")
    if b is not None:
        f, n = _front(b)
        t = np.array([n[1], -n[0]])
        _clothes(m, np.array(f) + n * 2.6, t)


def place(cell):
    """Bus shelter + sign at the mapped stop, bins and benches where people wait and sit,
    two containers by the construction sites."""
    clip = _clip(cell)
    roads = _near_roads(clip)
    lane = shapely.union_all([g.buffer(hw - 0.1, cap_style=2) for g, hw in roads])
    hs = [b.poly() for b in D.buildings if b.poly().intersects(clip.buffer(6.0))]
    byid = {b["id"]: b for b in D.buildings}

    def ok(x, y, rad=0.5):
        p = shapely.Point(x, y)
        return clip.contains(p) and not lane.contains(p) and not any(h.buffer(-0.2).contains(p) for h in hs)

    def face_road(x, y):
        c, nd, hw = _nearest(roads, (x, y))
        return math.degrees(math.atan2(c[1] - y, c[0] - x))

    # the bus stop: shelter and sign pushed out of the lane to the open side of the side street
    g, hw = min(roads, key=lambda gh: gh[0].distance(shapely.Point(*STOP)))
    loc = g.project(shapely.Point(*STOP))
    p0, p1 = g.interpolate(max(0.0, loc - 1.0)), g.interpolate(min(g.length, loc + 1.0))
    tang = np.array([p1.x - p0.x, p1.y - p0.y])
    tang = tang / (np.linalg.norm(tang) or 1)
    t = np.array([-tang[1], tang[0]])
    q = None
    for side in (1, -1):
        cand = np.array(STOP) + t * side * (hw + 0.9)
        if ok(*cand):
            q = cand
            break
    if q is not None:
        rot = face_road(*q)
        yield "furniture/shelter", round(float(q[0]), 2), round(float(q[1]), 2), round(ground(*q) + 0.06, 2), round(rot, 1), 1.0
        perp = math.radians(rot + 90)
        yield "furniture/bus_sign", round(float(q[0] + 1.6 * math.cos(perp)), 2), round(float(q[1] + 1.6 * math.sin(perp)), 2), round(ground(*q) + 0.06, 2), round(rot, 1), 1.0
        b2 = q + tang * 2.2                       # bin beside the shelter, along the kerb
        if ok(*b2):
            yield "furniture/bin_steel", round(float(b2[0]), 2), round(float(b2[1]), 2), round(ground(*b2) + 0.06, 2), round(rot, 1), 1.0
    # benches: one in the slab yard, one by the round office
    for x, y in ((2088.0, -3500.0), (2185.0, -3515.0)):
        if ok(x, y, 0.6):
            rot = face_road(x, y) + 90
            yield "furniture/bench", x, y, round(ground(x, y) + 0.06, 2), round(rot, 1), 1.0
    # bin at the shop front of the 4-storey slab
    b = byid.get("w174324969")
    if b is not None:
        f, n = _front(b)
        q = np.array(f) + n * 1.4
        if ok(*q):
            yield "furniture/bin_steel", round(float(q[0]), 2), round(float(q[1]), 2), round(ground(*q) + 0.06, 2), round(math.degrees(math.atan2(n[1], n[0])), 1), 1.0
    # two containers by the construction sites, on the bare ground
    for x, y in ((2062.0, -3572.0), (2072.0, -3560.0)):
        if ok(x, y, 1.0):
            yield "furniture/container", x, y, round(ground(x, y) + 0.05, 2), round(rng("c19", "cont").uniform(0, 180), 1), 1.0


_CLIP = shapely.box(*D.cells["c19_-10"]["bounds"]).buffer(-1.0)