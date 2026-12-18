"""Street and courtyard detail for c-2_-3 (Karamfil, Marinkovitsa, Mihail Pantaleev and the
service-road loop). Two 2008-2010 blocks on Karamfil get paved forecourts; the 1970s-80s
four-storey yard block cluster to the south-west gets worn paths, clothes lines, a small
playground and bins; the 1936 house keeps a palissade garden fence; the substation by
Marinkovitsa gets its gravel pad and a transformer. Only at lod 0.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = .09            # worn paths 3 cm above the yard surface
PAVE_DZ = .09            # paved forecourts
PAD_DZ = .09             # gravel pads
BED_DZ = .12
FENCE_H = 1.5
PALISSADE = ("#79a988", "#6f9a80", "#84a88e", "#7aa78f")
WOOD = ("#98826a", "#8b765e", "#a18d73")
CLOTH = ("#b04a4a", "#4e6a86", "#d8d3c8", "#c9a13b", "#5f7a5a")
SLAB_TINTS = ("#dedad2", "#cdc9c1", "#bcb8b0", "#e6e2da", "#c4c0b6")


def _u(gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return unary_union(gs) if gs else shapely.Polygon()


def _free(cell):
    bx = sbox(*D.cells[cell]["bounds"])
    sf = {k: (g.intersection(bx) if g is not None else None) for k, g in surfaces(cell).items()}
    foot = _u([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(bx.buffer(5))])
    solid = _u([sf.get(k) for k in ("building", "carriageway", "pavement", "path_paved", "path_unpaved",
                                    "parking", "tram_bed", "water", "steps", "cycleway", "industrial")])
    soft = _u([sf.get(k) for k in ("yard", "grass", "bare", "wood")])
    return soft.difference(solid).difference(foot), sf


def _parts(g):
    if g is None or g.is_empty: return []
    return [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g])
            if p.geom_type == "Polygon" and p.area > .3]


def _clear(cell, free):
    """Where 0.2-3.2 m tall things may stand: off the buildings and out of the traffic lanes."""
    bx = sbox(*D.cells[cell]["bounds"]).buffer(30)
    hs = _u([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(bx)])
    lane = _u([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
               if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(bx)])
    return free.difference(hs).difference(lane.buffer(.25))


def _run_ok(clear, a, b, step=.5):
    """True when every point along a-b is clear (for fences and clothes lines)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(2, int(L / step) + 1)
    return all(clear.contains(Point(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1))


def _blob(cx, cy, r, rr, n=11, wob=.35, sq=1.0, ang=0.0):
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        pts.append((cx + rad * math.cos(a) * ca - rad * math.sin(a) * sa * sq,
                    cy + rad * math.cos(a) * sa + rad * math.sin(a) * ca * sq))
    return Polygon(pts)


def _path(m, pts, w, rr, free, mat="soil", tint=None):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2).intersection(free)
    for p in _parts(g):
        m.drape(mat, p, PATH_DZ, 2.0, color=tint)


def _pave(m, cx, cy, r, rr, free, sq=1.0, ang=0.0):
    """A paved forecourt: jointed slabs in a few tones, like the paths module but hand-laid."""
    g = _blob(cx, cy, r, rr, sq=sq, ang=ang).intersection(free)
    for p in _parts(g):
        x0, y0, x1, y1 = p.bounds; s = 3.0
        nx = max(1, int(math.ceil((x1 - x0) / s))); ny = max(1, int(math.ceil((y1 - y0) / s)))
        for i in range(nx):
            for j in range(ny):
                q = shapely.box(x0 + i * s, y0 + j * s, x0 + (i + 1) * s, y0 + (j + 1) * s).intersection(p)
                if q.is_empty or q.geom_type != "Polygon" or q.area < .3: continue
                q = q.buffer(-.03)                       # the joint line between slabs
                if q.is_empty: continue
                m.drape("paving", q, PAVE_DZ, 2.0, color=rr.choice(SLAB_TINTS))


def _fence(m, a, b, rr, clear, h=FENCE_H, palisade=True):
    col = rr.choice(PALISSADE) if palisade else rr.choice(WOOD)
    P = np.array([a, b], float); L = float(np.hypot(*(b[0] - a[0], b[1] - a[1])))
    if L < 1.5 or not _run_ok(clear, a, b): return
    n = max(2, int(L / .22)); hw = .055
    d = (P[1] - P[0]) / L; nrm = np.array([-d[1], d[0]])
    for k in range(n + 1):
        p = P[0] + d * (L * k / n)
        z = ground(p[0], p[1])
        q0, q1 = p - nrm * hw, p + nrm * hw
        m.quad("wood", (q0[0], q0[1], z + .1), (q1[0], q1[1], z + .1),
               (q1[0], q1[1], z + h + rr.uniform(-.04, .04)), (q0[0], q0[1], z + h + rr.uniform(-.04, .04)), col)
    for f in (.35, .8):
        p0, p1 = P[0], P[1]; z0, z1 = ground(*p0), ground(*p1)
        m.quad("wood", (p0[0], p0[1], z0 + h * f), (p1[0], p1[1], z1 + h * f),
               (p1[0], p1[1], z1 + h * f + .09), (p0[0], p0[1], z0 + h * f + .09), "#6f5f4c")
    for k in range(int(L / 2.5) + 1):
        p = P[0] + d * min(L, 2.5 * k + .4); z = ground(*p)
        m.box("concrete", (p[0], p[1], z + .55), (.14, .14, 1.1), math.degrees(math.atan2(d[1], d[0])), "#b2aea5")


def _clothes(m, a, b, rr, clear):
    if not _run_ok(clear, a, b): return
    for (x, y) in (a, b):
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.15)], .035, 6, "#666c72")
    za, zb = ground(*a) + 2.05, ground(*b) + 2.05
    ts = np.linspace(0, 1, 9); pts = []
    for t in ts:
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        pts.append((x, y, za + (zb - za) * t - .28 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 4, "#565c62")
    for t in [rr.uniform(.15, .85) for _ in range(int(rr.uniform(2, 4)))]:
        i = int(np.searchsorted(ts, t)); x, y, z = pts[min(i, 8)]
        w, h = rr.uniform(.5, .8), rr.uniform(.6, .9)
        dx, dy = (b[0] - a[0]), (b[1] - a[1]); L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        m.quad("fabric", (x - nx, y - ny, z), (x + nx, y + ny, z),
               (x + nx + rr.uniform(-.06, .06), y + ny + rr.uniform(-.06, .06), z - h),
               (x - nx + rr.uniform(-.06, .06), y - ny + rr.uniform(-.06, .06), z - h), rr.choice(CLOTH))


def _substation(m, rr, free, clear):
    """Gravel pad inside the power=substation ring + a small transformer on a plinth."""
    ring = None
    for l in D.lines:
        if l.get("kind") == "power=substation" and l.get("cell") == "c-2_-3":
            ring = Polygon([(p[0], p[1]) for p in l["pts"]]); break
    if ring is None or ring.is_empty: return
    pad = ring.difference(_u([Polygon(b["ring"]) for b in D.buildings if ring.intersects(Polygon(b["ring"]))]))
    for p in _parts(pad):
        m.drape("gravel", p, PAD_DZ, 2.0, color="#c8c4bc")
    c = ring.centroid
    tx = ty = None
    for rad in (2.5, 3.5, 4.5, 5.5):                       # find clear ground beside the building
        for ang in np.linspace(0, 2 * math.pi, 16, endpoint=False):
            qx, qy = c.x + rad * math.cos(ang), c.y + rad * math.sin(ang)
            corners = [(qx + dx, qy + dy) for dx in (-1.1, 1.1) for dy in (-.8, .8)]
            if all(free.contains(Point(*p)) and clear.contains(Point(*p)) for p in corners):
                tx, ty = qx, qy; break
        if tx is not None: break
    if tx is None: return
    z = ground(tx, ty)
    m.box("concrete", (tx, ty, z + .15), (2.2, 1.6, .3), 0.0, "#a8a49b")           # plinth
    m.box("metal", (tx, ty, z + .95), (1.7, 1.1, 1.3), 0.0, "#8d9296")             # tank
    for i, dx in enumerate((-.5, 0, .5)):                                            # bushings
        m.tube("pvc", [(tx + dx, ty, z + 1.6), (tx + dx, ty, z + 2.05)], .06, 6, "#9a938a")
    m.tube("metal_dark", [(tx - .85, ty, z + .5), (tx - .85, ty + .9, z + .5)], .05, 5, "#666c72")   # pipe out


def build(cell, m, lod):
    if lod: return
    rr = rng(cell, "cells")
    free, sf = _free(cell)
    clear = _clear(cell, free)

    # ---- paved forecourts in front of the two Karamfil blocks (2008-2010)
    _pave(m, -2126, -2152, 9.0, rr, free, sq=1.3)
    _pave(m, -2068, -2166, 11.0, rr, free, sq=.8)

    # ---- worn paths: from the Karamfil blocks to the service road, and through the
    #      four-storey cluster to the south-west
    _path(m, [(-2126, -2158), (-2118, -2166), (-2106, -2170), (-2096, -2166)], 1.5, rr, free)
    _path(m, [(-2068, -2172), (-2072, -2180), (-2078, -2190)], 1.4, rr, free)
    _path(m, [(-2160, -2012), (-2150, -2024), (-2149, -2040), (-2156, -2056), (-2170, -2062)], 1.4, rr, free)
    _path(m, [(-2170, -2062), (-2182, -2050), (-2188, -2036)], 1.3, rr, free)
    _path(m, [(-2149, -2040), (-2138, -2036)], 1.1, rr, free)
    # the old 1936 house: path from its gate down to Mihail Pantaleev
    _path(m, [(-2052, -2050), (-2050, -2036), (-2046, -2022), (-2040, -2012)], 1.3, rr, free)
    # Marinkovitsa: from the restaurant door towards the office block
    _path(m, [(-2031, -2090), (-2040, -2096), (-2050, -2098)], 1.2, rr, free)

    # ---- playground in the open grass between the four-storey blocks
    pg = _blob(-2166, -2020, 8.0, rr, sq=.75, ang=.4).intersection(free)
    for p in _parts(pg):
        m.drape("soil", p, PAD_DZ, 2.0, color="#9a8a70")
    _path(m, [(-2160, -2012), (-2166, -2020)], 1.2, rr, free)

    # ---- substation
    _substation(m, rr, free, clear)

    # ---- clothes lines in the cluster yards
    _clothes(m, (-2158, -2048), (-2149, -2045), rr, clear)
    _clothes(m, (-2178, -2028), (-2170, -2025), rr, clear)
    _clothes(m, (-2143, -2096), (-2135, -2093), rr, clear)

    # ---- palissade fence of the old house's garden + a wood run by the service building
    _fence(m, (-2062, -2050), (-2049, -2049), rr, clear)
    _fence(m, (-2062, -2050), (-2063, -2038), rr, clear)
    _fence(m, (-2066, -2072), (-2054, -2071), rr, clear, palisade=False)

    # ---- flower beds by the older houses
    for (fx, fy) in ((-2012, -2188), (-2091, -2023), (-2050, -2014), (-2030, -2048)):
        g = _blob(fx, fy, rr.uniform(1.0, 1.5), rr, sq=rr.uniform(.6, .9)).intersection(free)
        for p in _parts(g):
            m.drape("soil", p, BED_DZ, 2.0, color="#8a7a62")

    # ---- repair patches: flat concrete scraps where the yard surface gave up
    for _ in range(10):
        x = rr.uniform(-2195, -2005); y = rr.uniform(-2195, -2005)
        if not free.contains(Point(x, y)): continue
        z = ground(x, y)
        m.box("concrete", (x, y, z + .05), (rr.uniform(.5, .9), rr.uniform(.4, .7), .1), rr.uniform(0, 180), "#a8a49b")


def place(cell):
    rr = rng(cell, "cells-place")
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    pave = _u([sf.get(k) for k in ("pavement", "path_paved")])
    shapely.prepare(pave)
    yard = _u([sf.get(k) for k in ("yard", "grass", "bare")])
    shapely.prepare(yard)
    bx = sbox(*D.cells[cell]["bounds"])
    hs = _u([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(bx)])
    shapely.prepare(hs)
    pg = _blob(-2166, -2020, 8.0, rng(cell, "cells"), sq=.75, ang=.4)     # same pad as build()

    def ok(x, y, g):
        return g.contains(Point(x, y)) and not R.in_lane(x, y, .3) and not hs.contains(Point(x, y))

    def zg(x, y, dz=.13):
        return round(ground(x, y) + dz, 2)

    # ---- playground equipment on the pad
    for (name, x, y, rot) in (("furniture/slide", -2169, -2018, 200.0), ("furniture/swing", -2163, -2022, 20.0),
                              ("furniture/climbing_frame", -2167, -2025, 110.0), ("furniture/seesaw", -2162, -2016, 65.0),
                              ("furniture/spring_rider", -2172, -2022, 300.0)):
        if ok(x, y, pg):
            yield name, x, y, zg(x, y, .09), rot, 1.0
    if ok(-2159, -2014, yard): yield "furniture/bench_iron", -2159, -2014, zg(-2159, -2014, .09), 250.0, 1.0

    # ---- benches by the Karamfil blocks
    for (x, y, rot) in ((-2124, -2156, 90.0), (-2066, -2170, 270.0)):
        if ok(x, y, pave) or ok(x, y, yard): yield "furniture/bench", x, y, zg(x, y), rot, 1.0

    # ---- bins by the block entrances
    for (x, y) in ((-2143, -2010), (-2152, -2044), (-2186, -2034), (-2144, -2098), (-2128, -2158), (-2064, -2172)):
        if ok(x, y, pave) or ok(x, y, yard):
            yield rr.choice(("furniture/bin_steel", "furniture/bin_stone")), x, y, zg(x, y), rr.uniform(0, 360), 1.0

    # ---- container groups aligned with the service road
    for (x, y, ang) in ((-2141, -2058, 15.0), (-2036, -2050, 80.0)):
        if ok(x, y, yard) or ok(x, y, pave):
            for i in range(2):
                xx, yy = x + math.cos(math.radians(ang)) * 1.7 * i, y + math.sin(math.radians(ang)) * 1.7 * i
                if ok(xx, yy, yard) or ok(xx, yy, pave):
                    yield "furniture/container", round(xx, 2), round(yy, 2), zg(xx, yy), ang + rr.uniform(-4, 4), 1.0

    # ---- postbox and bike racks by the newer blocks
    if ok(-2122, -2148, pave): yield "furniture/postbox", -2122, -2148, zg(-2122, -2148), 180.0, 1.0
    for (x, y, rot) in ((-2130, -2142, 90.0), (-2062, -2156, 270.0)):
        if ok(x, y, pave) or ok(x, y, yard): yield "furniture/bike_rack", x, y, zg(x, y), rot, 1.0