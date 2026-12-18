"""Cell c-1_-10, Boyana north-west (the villa district under Boyana church):
the park gets its two village playgrounds - sand beds with a low kerb and worn
patches, because only the points are mapped, not the areas; the boarded
construction plot on Boyansko ezero gets a sheet-metal site fence with a gate
and a pipe yard; the street-facing houses get clipped garden hedges with worn
soil paths through the gap and clothes lines in the front yard; benches and a
picnic table stand under the park trees near the footways."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, kit, roads

# ---- playgrounds (m) -----------------------------------------------------------
PADS = ((-1802.6, -3454.2, 4.6), (-1806.91, -3503.33, 5.0))
PAD_DZ = .13              # sand bed above the grass drape (.06) AND above the
WORN_DZ = .025            # dry-grass worn patches of ground/areas (.10/.115)
KERB_H = .18
SAND = ("#e4e7e6", "#dae0df", "#d1d8d7")          # pale cool playground sand

# ---- construction site fence (m) ------------------------------------------------
PLOT = ((-1928, -3573), (-1935, -3589), (-1901, -3602), (-1895, -3585))
GATE = (-1898.0, -3593.5)                         # gate gap on the east side
FENCE_H = 2.0
POST_STEP = 2.5
PANELS = ("#7f8683", "#8a9089", "#767d7a", "#848b86")   # dusty site sheeting
PIPES = ((-1922.0, -3583.0), (-1918.6, -3585.6))  # pipe yard inside the plot

# ---- garden edges: houses facing a street, hedge height, clothes lines ---------
GARDENS = ("w195816836", "w400342454", "w400342519", "w400342521")
CLOTHES_ON = ("w195816836", "w400342454")
HEDGE_H = .95
HEDGE_GAP = 2.4                                   # gap in the hedge for the path

# ---- park furniture (name, x, y, rot deg) ---------------------------------------
BENCHES = (("bench_iron", -1806.8, -3464.0, -75),
           ("bench", -1817.5, -3508.6, -35),
           ("bench", -1850.0, -3573.0, 65),
           ("bench_iron", -1826.0, -3534.5, -20))
PICNICS = ((-1845.5, -3566.0, 30),)
EQUIP = (("swing", -1804.6, -3455.6, 200),
         ("slide", -1801.6, -3454.4, 110),
         ("seesaw", -1809.6, -3504.4, 15),
         ("spring_rider", -1804.4, -3501.6, 240))

CLOTH = ("#c9c2b4", "#8fa3b0", "#b0562e")         # faded sheets on the line


def _blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    """Soft noisy ellipse polygon (copied pattern from gen/ground/areas)."""
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def _road_line(name):
    for r in D.roads:
        if (r["tags"] or {}).get("name") == name:
            return shapely.LineString([p[:2] for p in r["pts"]])
    return None


# ===============================================================================
#  built geometry
# ===============================================================================
def build(cell, m, lod):
    if lod: return                                   # park detail only near up
    r = rng(cell, "c10")
    sf = surfaces(cell)
    grass = sf.get("grass")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]

    # ---- playground beds: sand over the grass, kerb all round, worn patches
    for cx, cy, rad in PADS:
        g = _blob(cx, cy, rad, r, wob=.22, sq=.92, ang=r.uniform(0, 3.14))
        if grass is not None: g = g.intersection(grass)
        g = g.intersection(Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))
        if g.is_empty or g.area < 12: continue
        m.drape("sand", g, PAD_DZ, 4, r.choice(SAND))
        parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for p in parts:
            if p.area < 12: continue
            m.sweep("kerb", [(-.04, 0), (.04, 0), (.04, KERB_H), (-.04, KERB_H)],
                    list(p.exterior.coords), closed=True,
                    z=lambda xs, ys: ground(xs, ys), caps=False)
        c = g.representative_point()
        for k in range(2):
            p = _blob(c.x + r.uniform(-.3, .3) * rad, c.y + r.uniform(-.3, .3) * rad,
                      r.uniform(2.2, 3.4), r, wob=.7, sq=r.uniform(.5, .9),
                      ang=r.uniform(0, 3.14)).intersection(g)
            if p.area > 8: m.drape("sand", p, PAD_DZ + WORN_DZ, 6, SAND[(k + 1) % 3])

    # ---- construction site: sheet-metal fence on the plot edge, gate gap, pipes
    plot = Polygon(PLOT).intersection(Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))
    if not plot.is_empty and plot.geom_type == "Polygon":
        ring = list(plot.exterior.coords)[:-1]
        gate = np.array(GATE)
        posts, seen = [], set()
        for i in range(len(ring)):
            a, b = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            L = float(np.hypot(*(b - a)))
            if L < .5: continue
            d = (b - a) / L
            nseg = max(1, int(round(L / POST_STEP)))
            for k in range(nseg):
                u0 = a + d * (L * k / nseg); u1 = a + d * (L * (k + 1) / nseg)
                za, zb = float(ground(*u0)), float(ground(*u1))
                if math.dist((u0 + u1) / 2, gate) < 2.1: continue      # the gate gap
                key = (round(u0[0], 1), round(u0[1], 1))
                if key not in seen:
                    seen.add(key); posts.append(u0)
                # two skins 4 cm apart: a board you see from both sides
                for off in (.02, -.02):
                    m.quad("metal", (u0[0] - d[1] * off, u0[1] + d[0] * off, za - .12),
                           (u1[0] - d[1] * off, u1[1] + d[0] * off, zb - .12),
                           (u1[0] - d[1] * off, u1[1] + d[0] * off, zb + FENCE_H),
                           (u0[0] - d[1] * off, u0[1] + d[0] * off, za + FENCE_H),
                           PANELS[k % 4])
        for v in ring:                                                  # corner posts
            v = np.array(v)
            if math.dist(v, gate) > 2.1: posts.append(v)
        for pt in posts:
            m.tube("metal_dark", [(pt[0], pt[1], ground(*pt) - .1),
                                  (pt[0], pt[1], ground(*pt) + FENCE_H + .1)], .05, 5,
                   color="#4a4f52")
        # two taller gate posts across the gap, and a pipe yard behind them
        gd = np.array([-17, 6]) / math.hypot(17, 6)                      # along the east edge
        for s in (-1, 1):
            gx, gy = gate + gd * s * 2.1
            gz = ground(gx, gy)
            m.tube("metal_dark", [(gx, gy, gz - .1), (gx, gy, gz + FENCE_H + .35)], .06, 6,
                   color="#4a4f52")
        p1, p2 = PIPES
        for k in range(3):
            ox, oy = p1[0] + k * .8, p1[1] + k * .5
            z1, z2 = ground(ox, oy) + .36, ground(ox + 3.0, oy + 2.2) + .36
            m.tube("concrete", [(ox, oy, z1), (ox + 3.0, oy + 2.2, z2)], .34, 8)

    # ---- garden hedges, worn soil path, clothes lines
    for bid in GARDENS:
        b = D.by_id[bid]
        edges = b.get("edges") or []
        cand = [e for e in edges if e.get("road_dist") is not None]
        if not cand: continue
        e = min(cand, key=lambda e: e["road_dist"])
        i = e["i"]; ring = b["ring"]
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        n = np.array(e["normal"], float); n = n / (np.hypot(*n) or 1)
        line = _road_line(e.get("road"))
        if line is None: continue
        tp = nearest_points(Point(*((p + q) / 2)), line)[1]
        if float(np.dot(n, np.array([tp.x, tp.y]) - (p + q) / 2)) < 0: n = -n
        def on_ground(pt):
            return any(g is not None and shapely.covers(g, Point(*pt))
                       for g in (sf.get("yard"), grass))
        ok = None
        for off in (1.8, 2.4, 3.0, 3.6):
            a, bq = p + n * off, q + n * off
            if all(on_ground(pt) for pt in (a, (a + bq) / 2, bq)):
                ok = (a, bq); break
        if ok is None: continue
        a, bq = ok
        L = float(np.hypot(*(bq - a))); d = (bq - a) / L
        g1, g2 = a + d * (L / 2 - HEDGE_GAP / 2), a + d * (L / 2 + HEDGE_GAP / 2)
        for seg in ((a, g1), (g2, bq)):
            pts = np.linspace(seg[0], seg[1], 6)
            kit.hedge(m, pts, [float(ground(*pt)) for pt in pts], HEDGE_H, lod, r)
        # worn soil path from the hedge gap to the front door side
        gap = (g1 + g2) / 2
        end = (p + q) / 2 + n * .35
        dv = end - gap; lv = float(np.hypot(*dv)) or 1
        pv = np.array([-dv[1], dv[0]]) / lv * .65
        ribbon = [gap + pv, gap - pv, end - pv, end + pv]
        m.drape("soil", Polygon(ribbon), .08, 2)
        if bid in CLOTHES_ON:
            t1, t2 = a + d * L * .28 - n * 1.1, a + d * L * .72 - n * 1.1
            z1, z2 = ground(*t1), ground(*t2)
            for pt, zz in ((t1, z1), (t2, z2)):
                m.tube("metal", [(pt[0], pt[1], zz - .1), (pt[0], pt[1], zz + 1.9)], .04, 5)
            mid = (t1 + t2) / 2
            m.tube("metal", [(t1[0], t1[1], z1 + 1.82), (mid[0], mid[1], (z1 + z2) / 2 + 1.66),
                             (t2[0], t2[1], z2 + 1.82)], .012, 4)
            for k, u in ((0, .38), (1, .62)):
                c0 = t1 + (t2 - t1) * u
                cz = z1 + (z2 - z1) * u + 1.66 - .12 * math.sin(math.pi * u)
                cw = d * .55
                m.quad("fabric", (c0[0] - cw[0], c0[1] - cw[1], cz),
                       (c0[0] + cw[0], c0[1] + cw[1], cz),
                       (c0[0] + cw[0] + .06, c0[1] + cw[1] + .04, cz - .85),
                       (c0[0] - cw[0] + .06, c0[1] - cw[1] + .04, cz - .85), CLOTH[k])


# ===============================================================================
#  props
# ===============================================================================
def place(cell):
    r = rng(cell, "c10p")
    for name, x, y, rot in EQUIP:
        if roads.in_lane(x, y, .25): continue
        yield "furniture/" + name, x, y, ground(x, y) + PAD_DZ, rot, 1.0
    for name, x, y, rot in BENCHES:
        if roads.in_lane(x, y, .25): continue
        yield "furniture/" + name, x, y, ground(x, y) + .06, rot + r.uniform(-3, 3), 1.0
    for x, y, rot in PICNICS:
        if roads.in_lane(x, y, .25): continue
        yield "furniture/picnic_table", x, y, ground(x, y) + .06, rot, 1.0