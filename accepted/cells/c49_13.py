"""c49_13 — Hristo Botev south-west: a self-built one-storey quarter (old village plots
plus 1990s infill), numbered streets, garages and sheds in every yard.

What the generic modules leave empty, filled here:
  place()  benches in the shade of the big garden trees, groups of waste containers and
           loose bins where the truck stops, a couple of fire hydrants, garden tables
           on the bigger plots.
  build()  clotheslines strung in the front strips between the garden fence and the
           house (lod 0 only).

Every height comes from ground(x, y); nothing stands in a traffic lane or inside a
building; everything stays inside the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13,      # paved: props stand on top
      "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06}
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")    # never place on these
YARDISH = ("yard", "grass", "bare", "path_unpaved")                # clotheslines live here
CLOTH = ["#d8d4c8", "#c9ccd2", "#8b95a3", "#a8574a", "#8a9471", "#b0a488", "#767f8a"]
BIN_COL = ["#6d7a72", "#77807a", "#5f6a70"]


def _site(cell):
    sf = surfaces(cell)
    prepared = {}
    for k, g in sf.items():
        if g is not None and not g.is_empty:
            shapely.prepare(g)
            prepared[k] = g
    order = [k for k in BLOCK if k in prepared] + [k for k in prepared if k not in BLOCK]

    def cls(x, y):
        pt = Point(x, y)
        for k in order:
            if shapely.covers(prepared[k], pt):
                return k
        return None

    def z(x, y, c=None):
        return float(ground(x, y)) + DZ.get(c if c is not None else cls(x, y), 0.0)
    return cls, z, sf


def _free(cls, x, y, ok, margin=0.0):
    """Is (x, y) on a surface in `ok` and out of every traffic lane?"""
    if not (cls(x, y) in ok):
        return False
    return not R.in_lane(x, y, margin)


# ================================================================== place()

def place(cell):
    cls, z, sf = _site(cell)
    r = rng(cell, "details")
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2, bx[1] + 2, bx[2] - 2, bx[3] - 2)

    def inside(x, y):
        return box.contains(Point(x, y))

    # ---- benches in the shade of the biggest trees, turned to the nearest street
    trees = sorted([t for t in D.points.get("tree", []) if t["cell"] == cell and t.get("crown", 0) >= 9],
                   key=lambda t: (-t["crown"], t["x"], t["y"]))
    roads = [(LineString(q["pts"][:2]), q) for q in D.in_cell("roads", cell) if len(q["pts"]) > 1]
    nb = 0
    for t in trees:
        if nb >= 8:
            break
        if r.random() < 0.35:
            continue
        best, bd = None, 1e18
        for g, q in roads:
            p = nearest_points(Point(t["x"], t["y"]), g)[1]
            d = math.dist((t["x"], t["y"]), (p.x, p.y))
            if d < bd:
                bd, best = d, (p.x, p.y)
        if best is None or bd < 6:
            continue
        # step 2.5-3.5 m out of the crown towards the street, then keep whatever is free ground
        for dist in (3.0, 2.5, 3.5):
            u = (best[0] - t["x"]) / max(bd, 1e-6); v = (best[1] - t["y"]) / max(bd, 1e-6)
            x, y = t["x"] + u * dist, t["y"] + v * dist
            c = cls(x, y)
            if c in ("pavement", "path_paved", "yard", "grass") and inside(x, y) and not R.in_lane(x, y, 1.0):
                rot = math.degrees(math.atan2(-v, -u))          # +x of the prop points back at the tree? no: face the street
                rot = math.degrees(math.atan2(v, u)) + 180.0
                yield "furniture/bench", x, y, z(x, y, c), rot % 360, 1.0
                nb += 1
                break

    # ---- waste container groups where the municipal truck stops (roadside, on the yard side)
    mains = [(g, q) for g, q in roads if q["kind"] in ("residential", "service")]
    ng = 0
    taken = []                                        # (x, y) of finished groups, keep them apart
    for g, q in mains:
        L = g.length
        for f in (0.18, 0.42, 0.63, 0.85):
            if ng >= 5:
                break
            if r.random() < 0.3:
                continue
            p = g.interpolate(f * L)
            if any(math.dist((p.x, p.y), t) < 30 for t in taken):
                continue
            p2 = g.interpolate(min(L, f * L + 2))
            ang = math.degrees(math.atan2(p2.y - p.y, p2.x - p.x))
            nrm = math.radians(ang + 90)
            off = q["width"] / 2 + 3.6
            for side in (1, -1):
                x, y = p.x + math.cos(nrm) * side * off, p.y + math.sin(nrm) * side * off
                if not inside(x, y) or not _free(cls, x, y, YARDISH, 0.8):
                    continue
                n = 2 + (1 if r.random() < 0.4 else 0)
                for k in range(n):
                    xx, yy = x + math.cos(math.radians(ang)) * (k - (n - 1) / 2) * 1.15, y + math.sin(math.radians(ang)) * (k - (n - 1) / 2) * 1.15
                    if inside(xx, yy) and _free(cls, xx, yy, YARDISH, 0.8):
                        yield r.choice(["furniture/container", "furniture/container_green"]), xx, yy, z(xx, yy, cls(xx, yy)), ang, 1.0
                if r.random() < 0.7:                            # a bag or two left beside the group
                    xx, yy = x + 1.4, y + 0.3
                    if inside(xx, yy) and _free(cls, xx, yy, YARDISH):
                        yield "furniture/trashbag", xx, yy, z(xx, yy, cls(xx, yy)), r.uniform(0, 360), 1.0
                ng += 1
                taken.append((x, y))
                break

    # ---- single steel bins along the two main streets, near the fence line
    for g, q in mains[:2]:
        L = g.length
        for f in (0.1, 0.3, 0.55, 0.78):
            p = g.interpolate(f * L)
            p2 = g.interpolate(min(L, f * L + 2))
            ang = math.degrees(math.atan2(p2.y - p.y, p2.x - p.x))
            nrm = math.radians(ang + 90)
            for side in (1, -1):
                x, y = p.x + math.cos(nrm) * side * (q["width"] / 2 + 2.2), p.y + math.sin(nrm) * side * (q["width"] / 2 + 2.2)
                if inside(x, y) and _free(cls, x, y, ("yard", "grass", "pavement")):
                    yield "furniture/bin_steel", x, y, z(x, y, cls(x, y)), ang, 1.0
                    break

    # ---- fire hydrants near the two street junctions inside the cell
    ends = []
    for g, q in roads:
        for e in (g.coords[0], g.coords[-1]):
            if inside(*e):
                ends.append(e)
    for e in ends[:4]:
        g0 = min(roads, key=lambda gq: gq[0].distance(Point(*e)))
        p = nearest_points(Point(*e), g0[0])[1]
        u = (e[0] - p.x, e[1] - p.y)
        n = math.hypot(*u) or 1
        x, y = e[0] + u[0] / n * 2.0, e[1] + u[1] / n * 2.0
        if inside(x, y) and _free(cls, x, y, ("pavement", "yard", "grass")):
            yield "furniture/hydrant", x, y, z(x, y, cls(x, y)), r.uniform(0, 360), 1.0

    # ---- garden tables on the bigger plots (family lunches, summer evenings)
    big = [b for b in D.in_cell("buildings", cell) if b["area"] >= 140]
    nt = 0
    spots = []
    for b in big:
        if nt >= 3 or r.random() < 0.55:
            continue
        poly = Polygon(b["ring"])
        best = None
        for k, g in sf.items():
            if k not in ("yard", "grass") or g is None:
                continue
            for q in (g.geoms if g.geom_type.startswith("Multi") else [g]):
                if q.geom_type != "Polygon" or q.area < 40 or q.distance(poly) > 6:
                    continue
                c = q.representative_point()
                if best is None or q.area > best[0]:
                    best = (q.area, c.x, c.y)
        if best and any(math.dist((best[1], best[2]), t) < 10 for t in spots):
            continue
        if best and inside(best[1], best[2]) and _free(cls, best[1], best[2], YARDISH):
            yield "furniture/picnic_table", best[1], best[2], z(best[1], best[2], cls(best[1], best[2])), r.uniform(0, 360), 1.0
            spots.append((best[1], best[2]))
            nt += 1


# ================================================================== build()

def _fence_runs(sf, poly, pav):
    """Boundary segments of the yards that touch the pavement side: where the garden fence stands."""
    if sf.get("yard") is None:
        return []
    pb = pav.buffer(0.9) if pav is not None else None
    out = []
    yards = sf["yard"].geoms if sf["yard"].geom_type.startswith("Multi") else [sf["yard"]]
    for y in yards:
        if y.geom_type != "Polygon" or y.area < 40 or y.distance(poly) > 8:
            continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if pb is not None and LineString([p, q]).intersection(pb).length > 1.0:
                    out.append((p, q))
    return out


def build(cell, m, lod):
    if lod:
        return                                                            # far away: nothing extra
    cls, z, sf = _site(cell)
    r = rng(cell, "clothes")
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1)
    pav = sf.get("pavement")
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "yes")]
    n = 0
    for b in houses:
        if n >= 22:
            break
        rr = rng(b["id"], "line")
        if rr.random() > 0.4:
            continue
        e = b.get("edges") or []
        if min([x.get("road_dist", 99) for x in e], default=99) > 26:
            continue
        poly = Polygon(b["ring"])
        runs = _fence_runs(sf, poly, pav)
        if not runs:
            continue
        runs.sort(key=lambda s: -math.dist(*s))
        p0, p1 = runs[0]
        L = math.dist(p0, p1)
        if L < 5:
            continue
        cx = sum(x for x, y in poly.exterior.coords) / len(poly.exterior.coords)
        cy = sum(y for x, y in poly.exterior.coords) / len(poly.exterior.coords)
        # parallel to the fence, pushed 1.4 m from it towards the house
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        nx, ny = -uy, ux
        if (cx - mx) * nx + (cy - my) * ny < 0:
            nx, ny = -nx, -ny
        half = min(3.2, L / 2 - 0.6)
        a = (mx + nx * 1.4 - ux * half, my + ny * 1.4 - uy * half)
        c = (mx + nx * 1.4 + ux * half, my + ny * 1.4 + uy * half)
        # the whole line must stay on free ground, out of lanes and out of the house
        pts = [a, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2), c]
        ok = True
        for x, y in pts:
            if not box.contains(Point(x, y)) or poly.buffer(-0.2).contains(Point(x, y)):
                ok = False; break
            if cls(x, y) not in YARDISH or R.in_lane(x, y, 0.5):
                ok = False; break
        if not ok:
            continue
        n += 1
        za = ground(*a); zc = ground(*c)
        H = 2.25
        for (x, y), zz in ((a, za), (c, zc)):                # two steel posts
            m.box("metal_dark", (x, y, zz + H / 2 - 0.05), (0.05, 0.05, H + 0.1), 0, "#565b5e")
        m.tube("metal_dark", [(a[0], a[1], za + H), (c[0], c[1], zc + H)], 0.012, 4, "#4a4e51")
        k = 2 + int(rr.random() * 3)                          # hanging laundry
        for j in range(k):
            t = (j + 0.5 + rr.uniform(-0.18, 0.18)) / k
            if not (0.06 < t < 0.94):
                continue
            x = a[0] + (c[0] - a[0]) * t; y = a[1] + (c[1] - a[1]) * t
            zz = za + (zc - za) * t + H - 0.08
            w = rr.uniform(0.55, 0.8); h = rr.uniform(0.7, 1.0)
            col = rr.choice(CLOTH)
            m.quad("fabric", (x - ux * w / 2, y - uy * w / 2, zz), (x + ux * w / 2, y + uy * w / 2, zz),
                   (x + ux * w / 2 + nx * 0.04, y + uy * w / 2 + ny * 0.04, zz - h),
                   (x - ux * w / 2 + nx * 0.04, y - uy * w / 2 + ny * 0.04, zz - h), col)