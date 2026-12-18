"""c26_13: the dense co-op quarter between bul. Евлоги and Любен Каравелов.

Hand-made details the data does not carry: worn dirt paths from the yard doors
into the courtyards, mended concrete slabs on the pavements, and the street
furniture the entrances are missing (benches, bins, bike racks)."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces, cell_box

DZ_DIRT = 0.09            # worn path above the terrain (grass lies at 0.06)
DZ_SLAB = 0.16            # repair slab above the pavement (0.13)
BENCH_OFF = 2.3           # metres out from a yard door
DIRT_W = 2.2              # worn path width
DIRT_L = 9.0              # worn path length into the yard


def entrance_xy(b, e):
    """(x, y, outward normal angle) of one recorded entrance."""
    ring = b.ring
    i = e["edge"] % len(ring)
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p0, p1) or 1e-9
    t = min(1.0, max(0.0, e.get("at", L / 2) / L))
    x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
    nx, ny = (p1[1] - p0[1]) / L, -(p1[0] - p0[0]) / L        # CCW ring: outward is (dy, -dx)
    return x, y, math.atan2(ny, nx)


def _free(x, y, houses, lane, x0, y0, x1, y1):
    if not (x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1): return False
    if lane is not None and lane.contains(Point(x, y)): return False
    for h in houses:
        if h.contains(Point(x, y)): return False
    return True


def build(cell, m, lod):
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).bounds
    grass = sf.get("grass"); yard = sf.get("yard"); pav = sf.get("pavement")
    soft = shapely.union_all([g for g in (grass, yard) if g is not None and not g.is_empty]) if (grass is not None or yard is not None) else None
    pavb = pav.buffer(0.25) if pav is not None else None
    step = 4.0 if lod == 0 else 8.0
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "celldirt")
        for e in (b.get("entrances") or []):
            ex, ey, ang = entrance_xy(b, e)
            if soft is None or r.random() < 0.35: continue
            L = DIRT_L * r.uniform(0.6, 1.1)
            a = ang + r.uniform(-0.35, 0.35)
            q = (ex + math.cos(a) * L, ey + math.sin(a) * L)
            strip = LineString([(ex, ey), (q[0], q[1])]).buffer(DIRT_W / 2 * r.uniform(0.8, 1.2), cap_style=2)
            g = strip.intersection(soft)
            if pavb is not None: g = g.difference(pavb)
            if g.is_empty or g.area < 2: continue
            m.drape("soil", g, DZ_DIRT, step, "#8d7f6a" if r.random() < 0.5 else "#94897b")
            # a couple of mended slabs where the dirt meets the pavement
            if lod == 0 and pav is not None and r.random() < 0.6:
                for _ in range(r.randrange(1, 3)):
                    t = r.uniform(0.15, 0.5)
                    sx, sy = ex + math.cos(a) * L * t, ey + math.sin(a) * L * t
                    w, h = r.uniform(0.9, 1.4), r.uniform(0.6, 0.9)
                    ca, sa = math.cos(ang), math.sin(ang)
                    corners = [(sx + u * ca - v * sa, sy + u * sa + v * ca) for u, v in
                               ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
                    zg = [ground(px, py) for px, py in corners]
                    zz = max(zg) + DZ_SLAB
                    if not pav.contains(Point(sx, sy)): continue
                    m.quad("paving_slab", (*corners[0], zz), (*corners[1], zz), (*corners[2], zz), (*corners[3], zz), "#b5b1a6")
    # (lod 1 keeps only the dirt strips: silhouette level)


def place(cell):
    """Benches, bins and bike racks by the yard doors, on the pavement side."""
    from ks import roads as R
    x0, y0, x1, y1 = cell_box(cell).bounds
    sf = surfaces(cell)
    pav = sf.get("pavement")
    houses = [shapely.Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    near = [q for q in R.drivable() if not q["tunnel"] and not q["bridge"]
            and R.line(q).intersects(box(x0 - 30, y0 - 30, x1 + 30, y1 + 30))]
    lane = shapely.union_all([R.line(q).buffer(q["width"] / 2 - 0.1, cap_style=2) for q in near]) if near else None
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "cellprops")
        for e in (b.get("entrances") or []):
            ex, ey, ang = entrance_xy(b, e)
            off = BENCH_OFF + r.uniform(-0.3, 0.9)
            bx, by = ex + math.cos(ang) * off, ey + math.sin(ang) * off
            if not _free(bx, by, houses, lane, x0, y0, x1, y1): continue
            z = ground(bx, by) + (0.13 if pav is not None and pav.contains(Point(bx, by)) else 0.03)
            rot = math.degrees(ang) + (180 if r.random() < 0.5 else 0)   # face the door or the street
            yield "furniture/bench", bx, by, z, rot, 1.0
            if r.random() < 0.55:
                tx, ty = bx + math.cos(ang + 1.2) * 1.8, by + math.sin(ang + 1.2) * 1.8
                if _free(tx, ty, houses, lane, x0, y0, x1, y1):
                    yield "furniture/bin_steel", tx, ty, ground(tx, ty) + 0.03, r.uniform(0, 360), 1.0
            if r.random() < 0.25:
                tx, ty = bx + math.cos(ang - 1.3) * 2.2, by + math.sin(ang - 1.3) * 2.2
                if _free(tx, ty, houses, lane, x0, y0, x1, y1):
                    yield "furniture/bike_rack", tx, ty, ground(tx, ty) + 0.03, math.degrees(ang), 1.0