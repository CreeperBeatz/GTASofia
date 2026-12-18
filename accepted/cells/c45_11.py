"""c45_11 - Хristo Smirnenски estate, south of бул. "Корал".

The generic ground already lays the lawns, the pavements and the sand playground; the
panels and the towers come from gen/arch. What a resident adds on top is missing:
worn paved paths from every staircase entrance to the pavement, gravel aprons where
the wall meets a service track, flower beds beside the entrances, a clothes line
behind the two blocks whose backs face the sun, and the playground sets on the sand.

Everything is derived from the map data (outlines, entrances, street edges, tree
points); nothing is placed in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, surfaces, rng
from ks import roads as R

X0, Y0, X1, Y1 = 7200.0, 600.0, 7400.0, 800.0
BOX = sbox(X0, Y0, X1, Y1)
BOX2 = sbox(X0 - 1.8, Y0 - 1.8, X1 + 1.8, Y1 + 1.8)     # what the checker allows
PATH_W = 1.3           # worn path entrance -> pavement
CLOTH = ["#98a1a6", "#a59a86", "#8b7d72", "#7e8388", "#9b968a"]
WOOD, WIRE = "#8a6f52", "#5f6266"
SOFT = ("yard", "grass", "bare", "wood", "flowerbed", "path_unpaved")


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "carriageway", "building", "playground",
              "parking", "pitch", "yard", "grass", "path_unpaved", "flowerbed",
              "bare", "wood", "industrial"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    if c in ("pavement", "path_paved", "cycleway", "steps"): return ground(x, y) + 0.13
    if c in ("yard", "grass", "wood", "playground", "flowerbed", "path_unpaved"): return ground(x, y) + 0.06
    return ground(x, y) + 0.02


def _buildings_near(cell):
    near = sbox(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    g = unary_union([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(near)])
    shapely.prepare(g)
    return g


def _free(hs, pts):
    return all(not hs.contains(Point(p[0], p[1])) for p in pts)


def _doors(cell):
    """(building, door point, along-edge unit, outward normal) per mapped entrance."""
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]; n = len(ring)
        poly = Polygon(ring)
        for e in b.get("entrances") or []:
            i = e.get("edge")
            if i is None or i >= n: continue
            p0 = np.array(ring[i][:2], float); p1 = np.array(ring[(i + 1) % n][:2], float)
            L = float(np.linalg.norm(p1 - p0))
            if L < 1.2: continue
            u = (p1 - p0) / L
            d = min(max(float(e.get("at") or 0.0), 0.4), L - 0.4)
            pd = p0 + u * d
            nr = np.array([u[1], -u[0]])                     # right of travel (ring is ccw)
            if poly.contains(Point(*(pd + nr * 0.3))): nr = -nr
            out.append(dict(b=b, pd=pd, u=u, nr=nr, L=L))
    return out


def _walk(sf, pd, nr, stop_max=18.0):
    """Walk outward until pavement/carriageway; returns distance or None."""
    pav, car = sf.get("pavement"), sf.get("carriageway")
    for s in np.arange(0.3, stop_max + 0.01, 0.25):
        pt = pd + nr * s
        if not BOX2.contains(Point(pt)): return float(s - 0.25)
        p = Point(pt)
        if (pav is not None and pav.contains(p)) or (car is not None and car.contains(p)):
            return float(s - 0.3)
    return None


def _plan(cell):
    """Per entrance: door, path stop, flower bed."""
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    out = []
    for d in _doors(cell):
        r = rng(d["b"]["id"], "walk%d" % len(out))
        stop = _walk(sf, d["pd"], d["nr"])
        if stop is None or stop < 1.2: continue
        bed = None
        c = d["pd"] + d["nr"] * min(stop - 0.6, 3.0) + d["u"] * (1.9 if r.random() < .5 else -1.9)
        if all(_cls(sf, c[0] + dx, c[1] + dy) in SOFT for dx, dy in ((1.1, .5), (-1.1, .5), (1.1, -.5), (-1.1, -.5))):
            bed = (c[0], c[1], math.degrees(math.atan2(d["u"][1], d["u"][0])))
        out.append(dict(d=d, stop=stop, bed=bed))
    return out


def _clothes(cell, plan, maxn=2):
    """Clothes lines behind the blocks whose back is farthest from any street."""
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    cands = {}
    for f in plan:
        b = f["d"]["b"]
        cands.setdefault(b["id"], (b, f))
    out = []
    for bid, (b, f) in sorted(cands.items()):
        be = max((e for e in b["edges"] if e["len"] >= 6 and e["party"] < .5),
                 key=lambda e: e.get("road_dist") or 30, default=None)
        if be is None or (be.get("road_dist") or 0) < 8: continue
        ring = b["ring"]; q0 = np.array(ring[be["i"]][:2], float)
        q1 = np.array(ring[(be["i"] + 1) % len(ring)][:2], float)
        vu = (q1 - q0) / be["len"]; vn = np.array([vu[1], -vu[0]])
        if Polygon(ring).contains(Point(*( (q0 + q1) / 2 + vn * 0.3))): vn = -vn
        cc = (q0 + q1) / 2 + vn * 2.6
        a_pt = cc - vu * 3.2; b_pt = cc + vu * 3.2
        if not (BOX2.contains(Point(a_pt)) and BOX2.contains(Point(b_pt))): continue
        if not _free(hs, [a_pt, cc, b_pt]): continue
        if not all(_cls(sf, p[0], p[1]) in SOFT for p in (a_pt, cc, b_pt)): continue
        out.append((a_pt, b_pt, rng(b["id"], "cloth")))
        if len(out) >= maxn: break
    return out


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    plan = _plan(cell)
    soft = unary_union([sf[k] for k in ("yard", "grass", "bare") if sf.get(k) is not None and not sf[k].is_empty]) \
        if any(sf.get(k) is not None for k in ("yard", "grass", "bare")) else None
    pav = sf.get("pavement")
    # 1. worn paths + concrete slabs at the doors
    for f in plan:
        d = f["d"]; u, nr, pd = d["u"], d["nr"], d["pd"]
        path = LineString([pd + nr * .15, pd + nr * f["stop"]]).buffer(PATH_W / 2, cap_style=2).intersection(BOX2)
        m.drape("paving", path, dz=0.07, step=2, color="#b3aea3")
        c = pd + nr * .8
        slab = Polygon([c + u * a + nr * v for a, v in ((-.9, -.55), (.9, -.55), (.9, .55), (-.9, .55))])
        m.drape("paving_slab", slab, dz=0.08, step=2, color="#c4c0b5")
    # 2. gravel aprons: walls that meet a track or the kerb without a pavement between
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]; n = len(ring)
        for e in b["edges"]:
            rd = e.get("road_dist") or 99
            if not (1.5 < rd < 12) or e["len"] < 6 or e["party"] > .5: continue
            p0 = np.array(ring[e["i"]][:2], float); p1 = np.array(ring[(e["i"] + 1) % n][:2], float)
            L = e["len"]; u = (p1 - p0) / L; nr = np.array(e.get("normal"), float)
            mid = (p0 + p1) / 2
            if nr @ (mid - np.array(b["centre"][:2])) < 0: nr = -nr
            # walk the whole edge outward, collect the free band
            pts = []
            for t in np.arange(0.3, L - 0.3 + 0.01, 0.6):
                base = p0 + u * t
                hit = None
                for s in np.arange(0.4, min(rd + 0.5, 9.0) + 0.01, 0.3):
                    pt = base + nr * s
                    if not BOX2.contains(Point(pt)): hit = s - 0.3; break
                    p = Point(pt)
                    if (pav is not None and pav.contains(p)) or (sf.get("carriageway") is not None and sf["carriageway"].contains(p)):
                        hit = s - 0.3; break
                if hit is not None and hit > 1.0: pts.append((base, base + nr * hit))
            if len(pts) < 3: continue
            band = unary_union([LineString([a, b2]).buffer(1.6, cap_style=2) for a, b2 in pts]).intersection(BOX2)
            if soft is not None: band = band.intersection(soft)
            if band.is_empty or band.area < 6: continue
            m.drape("gravel", band, dz=0.05, step=2, color="#a89f8f")
    # 3. flower beds beside the entrances
    for f in plan:
        if not f["bed"]: continue
        cx, cy, a = f["bed"]
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        def P(al, be): return (cx + al * ca - be * sa, cy + al * sa + be * ca)
        corners = [P(-1.2, -.55), P(1.2, -.55), P(1.2, .55), P(-1.2, .55)]
        if _free(hs, corners):
            m.drape("soil", Polygon(corners), dz=0.08, step=2, color="#8f8563")
    # 4. clothes lines behind the blocks
    for a_pt, b_pt, rr in _clothes(cell, plan):
        for q in (a_pt, b_pt):
            z0 = ground(q[0], q[1]) - .05
            m.tube("wood", [(q[0], q[1], z0), (q[0], q[1], z0 + 2.1)], .05, 4, color=WOOD)
        za, zb = ground(a_pt[0], a_pt[1]) + 1.95, ground(b_pt[0], b_pt[1]) + 1.95
        m.tube("metal_dark", [(a_pt[0], a_pt[1], za), (b_pt[0], b_pt[1], zb)], .012, 4, color=WIRE)
        vu = b_pt - a_pt
        for t, cl in ((.25, rr.choice(CLOTH)), (.6, rr.choice(CLOTH))):
            w0 = a_pt + vu * t
            zt = za + (zb - za) * t
            m.quad("fabric", (w0[0], w0[1], zt), (w0[0] + vu[0] * 1.1, w0[1] + vu[1] * 1.1, zt),
                   (w0[0] + vu[0] * 1.1, w0[1] + vu[1] * 1.1, zt - .65), (w0[0], w0[1], zt - .65), color=cl)


def place(cell):
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    plan = _plan(cell)
    # shrubs in the flower beds
    for f in plan:
        if not f["bed"]: continue
        cx, cy, a = f["bed"]
        rr = rng(f"bed{cx:.0f}{cy:.0f}", "bush")
        for i in range(3):
            x = cx + rr.uniform(-.9, .9); y = cy + rr.uniform(-.4, .4)
            if hs.contains(Point(x, y)): continue
            yield "trees/shrub", x, y, _z(sf, x, y), rr.uniform(0, 360), rr.uniform(.8, 1.3)
    # playground sets on the sand (the sand surface itself is mapped)
    pg = sf.get("playground")
    if pg is not None and not pg.is_empty:
        c = pg.centroid
        rr = rng("c45_11", "play")
        items = ["furniture/swing", "furniture/slide", "furniture/climbing_frame"]
        spots = []
        for _ in range(200):
            x = rr.uniform(c.x - 14, c.x + 14); y = rr.uniform(c.y - 14, c.y + 14)
            if not pg.contains(Point(x, y)) or hs.contains(Point(x, y)) or R.in_lane(x, y): continue
            if any(math.hypot(x - sx, y - sy) < 4.5 for sx, sy in spots): continue
            spots.append((x, y))
            if len(spots) == 3: break
        for name, (x, y) in zip(items, spots):
            yield name, x, y, _z(sf, x, y), rr.uniform(0, 360), 1.0
        # a bench and a bin at the edge of the sand
        for _ in range(60):
            x = rr.uniform(c.x - 16, c.x + 16); y = rr.uniform(c.y - 16, c.y + 16)
            if R.in_lane(x, y) or hs.contains(Point(x, y)): continue
            if _cls(sf, x, y) not in ("yard", "grass", "path_unpaved", "pavement"): continue
            if any(math.hypot(x - sx, y - sy) < 4.0 for sx, sy in spots): continue
            spots.append((x, y))
            if len(spots) == 4:
                yield "furniture/bench", x, y, _z(sf, x, y), rr.uniform(0, 360), 1.0
            elif len(spots) == 5:
                yield "furniture/bin_steel", x, y, _z(sf, x, y), 0, 1.0
                break
    # benches by the bus stop (shelter is generic)
    for p in D.points.get("bus_stop", []):
        if not (X0 <= p["x"] <= X1 and Y0 <= p["y"] <= Y1): continue
        d = p.get("road_dir") or 0
        for s in (-3.2, 3.2):
            x = p["x"] + 2.2 * math.cos(math.radians(d + 90)) + s * math.cos(math.radians(d))
            y = p["y"] + 2.2 * math.sin(math.radians(d + 90)) + s * math.sin(math.radians(d))
            if R.in_lane(x, y) or hs.contains(Point(x, y)): continue
            if _cls(sf, x, y) not in ("pavement", "yard", "grass"): continue
            po = R.push_out(x, y)
            if po is None: continue
            yield "furniture/bench_iron", po[0], po[1], _z(sf, po[0], po[1]), d, 1.0
    # bins + bike rack at two entrances
    n = 0
    for f in plan:
        if n >= 2: break
        d = f["d"]; r = rng(d["b"]["id"], "bin")
        if r.random() >= .5: continue
        x, y = d["pd"] + d["u"] * 1.6 + d["nr"] * 1.1
        if R.in_lane(x, y) or not BOX2.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
        n += 1
    d0 = plan[0]["d"] if plan else None
    if d0 is not None:
        x, y = d0["pd"] + d0["u"] * 3.0 + d0["nr"] * 1.4
        if not R.in_lane(x, y) and BOX2.contains(Point(x, y)) and not hs.contains(Point(x, y)):
            yield "furniture/bike_rack", x, y, _z(sf, x, y), math.degrees(math.atan2(d0["u"][1], d0["u"][0])), 1.0