"""c-11_08 - villa suburb north-east of Gorna banya (ul. Zhambitsa, Planinitsa, Ural, Nikolai Hrelkov).

What the generic modules leave empty here: the private yards. This cell is 1-3 floor houses with
garages and sheds behind, so the place reads as: worn concrete-slab paths from each front door to
the pavement, gravel drive strips to the garages, clothes lines strung across the yards, small
fenced vegetable plots with soil beds, a concrete forecourt with bollards in front of the corner
shop on Ural, and a few benches and bins by the street trees.

All geometry stays inside the cell box, out of the traffic lanes, and draped on ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-11_08"
PATH_HW = .55          # half width of the worn door path (1.1 m wide)
PATH_DZ = .085         # drapes 2.5 cm above the yard / grass surface (dz .06)
DRIVE_HW = .45         # half width of the gravel drive to a garage
DRIVE_DZ = .08
SOIL_DZ = .16          # soil beds drapes 10 cm above the lawn (.06): no z-fight fringe
FENCE_H = .95          # low wire fence around the vegetable plot
CLOTHES_H = 1.75
CLOTH = ["#d8d4c8", "#c8d0d8", "#b06a5a", "#8a9a8c", "#c9b795", "#77808c"]   # sun-faded sheets
WOOD = ["#8a7458", "#7a6650", "#94805f"]
WIRE = ["#57534c", "#666058", "#4d4a45"]                 # galvanized wire goes dark in sun, never white


def _house(b):
    """Houses people walk up to: not the garages and sheds."""
    if b["kind"] in ("house", "apartments"): return True
    return b["kind"] == "yes" and (b.get("levels") or 1) >= 2 and b["area"] >= 60


def _outbuilding(b):
    return b["kind"] in ("garage", "shed") or (b["kind"] == "utility" and b["area"] < 110)


def _cls_of(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _road_near(roads, x, y):
    """(point, line) of the nearest road centre line."""
    best, bd = None, 1e18
    pt = Point(x, y)
    for g in roads:
        q = nearest_points(pt, g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q, g)
    return best


def _edge_mid(b):
    """(midpoint, outward normal, road name) of the edge facing the nearest street."""
    e = min((e for e in b["edges"] if e.get("road")), key=lambda e: e.get("road_dist", 99), default=None)
    if e is None: return None
    ring = b["ring"]; p, q = np.array(ring[e["i"]][:2]), np.array(ring[(e["i"] + 1) % len(ring)][:2])
    n = np.array(e["normal"], dtype=float)
    return (p + q) / 2, n, e["road"]


def build(cell, m, lod):
    if lod: return                                                   # lod 1: nothing, the yards read fine from far
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-.4)
    bs = D.in_cell("buildings", cell)
    BBUF = shapely.union_all([Polygon(b["ring"]) for b in bs]).buffer(.25)
    YG = shapely.union_all([sf[k] for k in ("yard", "grass") if sf.get(k) is not None and not sf[k].is_empty])
    EXCL = shapely.union_all([sf[k] for k in ("pavement", "carriageway") if sf.get(k) is not None and not sf[k].is_empty])
    roads = [LineString(r["pts"]) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    paths = []                                                       # worn strips, kept so other things avoid them

    # ---- worn slab paths: front door -> pavement ---------------------------------------
    for b in bs:
        if not _house(b): continue
        r = rng(b["id"], "cellpath")
        if r.random() > .72: continue                                # some doors open onto the drive instead
        em = _edge_mid(b)
        if em is None: continue
        p0, n, _ = em
        q, ln = _road_near(roads, *p0)
        d = np.array([q.x - p0[0], q.y - p0[1]], dtype=float)
        L = float(np.hypot(*d))
        if L < 2 or L > 40: continue
        u = d / L
        pts = [tuple(np.array(p0) + n * .2)]
        for t in np.arange(.8, min(L - .5, 32), .7):
            p = np.array(p0) + n * .2 + u * t
            if not box.contains(Point(p)): break
            if _cls_of(sf, p[0], p[1]) in ("pavement", "carriageway"): break
            pts.append(tuple(p))
        if len(pts) < 2: continue
        strip = LineString(pts).buffer(PATH_HW, cap_style=2).intersection(YG).difference(BBUF).difference(EXCL).intersection(box)
        for g in shapely.get_parts(strip) if strip.geom_type.startswith("Multi") else ([strip] if not strip.is_empty else []):
            if g.geom_type != "Polygon" or g.area < 1.2: continue
            paths.append(g)
            m.drape("paving_slab", g, PATH_DZ, 2.0, r.choice(["#c9c5ba", "#c2beb4", "#d0ccc2", "#bcb8ae"]))

    # ---- gravel drives: garage / shed -> street ----------------------------------------
    for b in bs:
        if not _outbuilding(b): continue
        r = rng(b["id"], "celldrive")
        if r.random() > .55: continue
        em = _edge_mid(b)
        if em is None: continue
        p0, n, _ = em
        q, ln = _road_near(roads, *p0)
        d = np.array([q.x - p0[0], q.y - p0[1]], dtype=float)
        L = float(np.hypot(*d))
        if L < 2.5 or L > 45: continue
        u = d / L
        pts = [tuple(np.array(p0) + n * .2)]
        for t in np.arange(.8, L - 1.0, .8):
            p = np.array(p0) + n * .2 + u * t
            if not box.contains(Point(p)): break
            if _cls_of(sf, p[0], p[1]) in ("pavement", "carriageway"): break
            pts.append(tuple(p))
        if len(pts) < 2: continue
        strip = LineString(pts).buffer(DRIVE_HW, cap_style=2).intersection(YG).difference(BBUF).difference(EXCL).intersection(box)
        for g in shapely.get_parts(strip) if strip.geom_type.startswith("Multi") else ([strip] if not strip.is_empty else []):
            if g.geom_type != "Polygon" or g.area < 1.5: continue
            m.drape("gravel", g, DRIVE_DZ, 2.0, r.choice(["#b3a894", "#a89d8a", "#bcaf9e"]))

    # ---- yard furniture: clothes lines and little fenced vegetable plots ---------------
    taken = shapely.union_all(paths) if paths else None
    for b in bs:
        if not _house(b): continue
        r = rng(b["id"], "cellyard")
        em = _edge_mid(b)
        if em is None: continue
        p0 = np.array(em[0]) + np.array(em[1]) * .3
        part = min(shapely.get_parts(YG), key=lambda g: g.distance(Point(p0))) if not YG.is_empty else None
        if part is None or part.area < 25: continue
        inner = part.buffer(-1.2)
        if inner.is_empty or inner.area < 12: continue
        if taken is not None: inner = inner.difference(taken.buffer(.3))
        c = np.array(inner.representative_point().coords[0])          # guaranteed inside the free yard
        rr = shapely.minimum_rotated_rectangle(inner)
        cc = list(rr.exterior.coords)[:-1]
        e = [math.dist(cc[i], cc[(i + 1) % 4]) for i in range(4)]
        i0 = 0 if e[0] >= e[1] else 1
        if min(e[0], e[1]) < 3.6: continue                            # narrow front-yard sliver: nothing fits here
        ang = math.atan2(cc[(i0 + 1) % 4][1] - cc[i0][1], cc[(i0 + 1) % 4][0] - cc[i0][0])
        ux, uy = math.cos(ang), math.sin(ang)
        vx, vy = -uy, ux
        roll = r.random()
        line_ok = roll < .34 and min(e[i0], e[(i0 + 1) % 4]) > 5
        a = bpt = None
        if line_ok:
            # ---- clothes line across the wider direction of the plot
            half = 0.0
            for f in (.38, .3, .22, .15):
                h2 = min(3.2, e[(i0 + 1) % 4] * f)
                a2 = (c[0] - ux * h2, c[1] - uy * h2)
                b2 = (c[0] + ux * h2, c[1] + uy * h2)
                if (inner.buffer(-.3).covers(Point(*a2)) and inner.buffer(-.3).covers(Point(*b2))
                        and inner.buffer(-.3).covers(Point((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2))):
                    a, bpt, half = a2, b2, h2; break
            if not half: line_ok = False                               # no room for a line: fall through to the plot
        if line_ok:
            za, zb = ground(*a), ground(*bpt)
            wc = r.choice(WOOD)
            for p, z in ((a, za), (bpt, zb)):
                m.box("wood", (p[0], p[1], z + 1.0), (.08, .08, 2.0), math.degrees(ang), wc)
            m.tube("metal_dark", [(a[0], a[1], za + CLOTHES_H), (bpt[0], bpt[1], zb + CLOTHES_H)], .012, 4, r.choice(WIRE))
            ncl = max(2, int(half * 2 / 1.3))
            for k in range(ncl):
                t = (k + .5) / ncl
                x = a[0] + (bpt[0] - a[0]) * t; y = a[1] + (bpt[1] - a[1]) * t
                z = za + (zb - za) * t + CLOTHES_H - .06
                wdt, hgt = .55 + r.random() * .3, .8 + r.random() * .35
                m.quad("fabric", (x - ux * wdt / 2, y - uy * wdt / 2, z), (x + ux * wdt / 2, y + uy * wdt / 2, z),
                       (x + ux * wdt / 2 - .06, y + uy * wdt / 2 - .06, z - hgt), (x - ux * wdt / 2 - .06, y - uy * wdt / 2 - .06, z - hgt),
                       r.choice(CLOTH))
        elif roll < .62:
            # ---- small fenced vegetable plot in one corner of the yard
            gw = min(4.5 + r.random() * 2, e[i0] - 3.0)               # plot fits with 1.5 m of lawn around it
            gh = min(3.5 + r.random() * 1.5, e[(i0 + 1) % 4] - 3.0)
            if gw < 3.0 or gh < 2.5: continue
            cx = c[0] + (ux if r.random() < .5 else -ux) * max(0, e[i0] / 2 - gw / 2 - 1.5)
            cy = c[1] + (uy if r.random() < .5 else -uy) * max(0, e[(i0 + 1) % 4] / 2 - gh / 2 - 1.5)
            corners = [(cx + ux * sx * gw / 2 + vx * sy * gh / 2, cy + uy * sx * gw / 2 + vy * sy * gh / 2)
                       for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if not all(box.contains(Point(p)) and inner.buffer(.2).covers(Point(p)) for p in corners): continue
            zs = [ground(*p) for p in corners]
            wc = r.choice(WOOD)
            gate = r.randrange(4)                                        # one side stays open as the gate
            for si in range(4):
                p, q2 = corners[si], corners[(si + 1) % 4]
                z0 = zs[si]; Lg = math.dist(p, q2)
                npost = max(2, round(Lg / 1.7))
                for k in range(npost + 1):
                    if si and k == 0: continue                                 # corner post belongs to the previous run
                    if si == gate and k in (npost // 2,): continue
                    t = k / npost
                    x = p[0] + (q2[0] - p[0]) * t; y = p[1] + (q2[1] - p[1]) * t
                    hh = FENCE_H + r.uniform(-.07, .13)                        # stakes are never all the same height
                    m.box("wood", (x, y, ground(x, y) + hh / 2 - .06), (.06, .06, hh + .1),
                          math.degrees(ang) + r.uniform(-3, 3), wc)
                if si == gate: continue
                wc2 = r.choice(WIRE)
                for hgt in (.45, FENCE_H - .08):
                    m.tube("metal_dark", [(p[0], p[1], z0 + hgt), (q2[0], q2[1], zs[(si + 1) % 4] + hgt)], .009, 4, wc2)
            poly = Polygon(corners)
            for g in shapely.get_parts(poly.intersection(inner)) if poly.intersection(inner).geom_type.startswith("Multi") else [poly.intersection(inner)]:
                if g.geom_type != "Polygon" or g.area < 2: continue
                m.drape("soil", g, SOIL_DZ - .06, 2.0, "#6a5644")        # dark tilled beds
                gg = g.buffer(-.5)
                if not gg.is_empty and gg.area > 1.5:                    # a row of cabbages / beans, one tint
                    tint = r.choice(["#7a8a5a", "#6f8455", "#8a9464"])
                    for gg2 in (shapely.get_parts(gg) if gg.geom_type.startswith("Multi") else [gg]):
                        if gg2.geom_type != "Polygon": continue
                        m.drape("grass", gg2, SOIL_DZ + .12, 2.0, tint)       # the row itself, one tint
                        x0, y0, x1, y1 = gg2.bounds
                        for _ in range(min(40, int(gg2.area * 2))):           # leaf clumps on top, never a flat carpet
                            bx, by = r.uniform(x0, x1), r.uniform(y0, y1)
                            if not gg2.contains(Point(bx, by)): continue
                            bw = .3 + r.random() * .25
                            m.box("grass", (bx, by, ground(bx, by) + SOIL_DZ + .13), (bw, bw, .14),
                                  r.uniform(0, 90), r.choice(["#7a8a5a", "#6f8455", "#8a9464", "#687c4e"]))


def place(cell):
    """Benches and bins by the street trees, bollards in front of the corner shop on Ural."""
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-.6)
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    roads = [LineString(r["pts"]) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]

    def zof(x, y):
        c = _cls_of(sf, x, y)
        return float(ground(x, y)) + (.13 if c in ("pavement", "path_paved") else .06 if c in ("grass", "yard") else 0.0)

    def freexy(x, y):
        if not box.contains(Point(x, y)): return None
        if _cls_of(sf, x, y) in ("carriageway", "building", "water", None): return None
        if R.in_lane(x, y, .25): return None
        return x, y

    # benches under 3 street trees beside a pavement
    r = rng(CELL, "benches")
    cands = [p for p in trees if _cls_of(sf, p["x"], p["y"]) in ("grass", "yard")]
    placed = 0
    for p in r.sample(cands, min(len(cands), 14)) if len(cands) else []:
        if placed >= 3: break
        q, ln = _road_near(roads, p["x"], p["y"])
        if q is None: continue
        d = np.array([p["x"] - q.x, p["y"] - q.y]); L = float(np.hypot(*d))
        if L < .5: continue
        u = d / L
        x, y = p["x"] + u[0] * 1.4, p["y"] + u[1] * 1.4             # 1.4 m from the trunk toward the street
        spot = freexy(x, y)
        if spot is None: continue
        x, y = spot
        rot = math.degrees(math.atan2(q.y - y, q.x - x)) + 90        # bench faces the street
        yield "furniture/bench", x, y, zof(x, y), rot, 1.0
        placed += 1

    # two steel bins: one by the corner shop on Ural, one mid-block on Nikolai Hrelkov
    def near_free(x, y):
        for rad in (0, .6, 1.2, 1.8, 2.4, 3.2):
            for k in range(8 if rad else 1):
                a = k * math.pi / 4
                xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
                s = freexy(xx, yy)
                if s: return s
        return None
    for x, y in ((-3977.5, 15.5), (-3896.0, 62.0)):
        spot = near_free(x, y)
        if spot is None: continue
        x, y = float(spot[0]), float(spot[1])
        yield "furniture/bin_steel", x, y, zof(x, y), rng(x, y, "binrot").uniform(0, 360), 1.0

    # bollards across the shop forecourt on Ural (in front of w175071318)
    shop = D.by_id.get("w175071318") if hasattr(D, "by_id") else next(b for b in D.in_cell("buildings", cell) if b["id"] == "w175071318")
    em = _edge_mid(shop)
    if em is not None:
        p0, n, _ = em
        q, ln = _road_near(roads, *p0)
        u = np.array([q.x - p0[0], q.y - p0[1]], dtype=float); u /= np.hypot(*u)
        px, py = -u[1], u[0]
        for t in (-4.5, 0, 4.5):
            x, y = p0[0] + n[0] * 2.6 + u[0] * t, p0[1] + n[1] * 2.6 + u[1] * t
            spot = freexy(x, y)
            if spot: yield "furniture/bollard", float(spot[0]), float(spot[1]), zof(*spot), 0.0, 1.0