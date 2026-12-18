"""c08_08 - Krasno Selo, streets between bul. Gotse Delchev, Kyustendil, Vorino and Haidushka gora.

What the generic modules leave empty here:
  - the fenced courtyards between the 6-8 storey blocks: worn gravel desire lines where
    people actually walk, clothes lines between the blocks, sandboxes, a couple of benches;
  - the small community garden (leisure=garden at -91,30): raised vegetable beds;
  - wheel stops at the back of the surface car parks.
All placed inside yard components, never in a traffic lane, heights from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import Mesh, Wall, D, ground, rng, surfaces
from ks import roads as RO

# ---- sizes (m) ------------------------------------------------------------------
POLE_H = 2.0          # clothes-line poles
POLE_R = 0.035
WIRE_R = 0.006
LINE_H = 1.8          # wire height
SAND_BOX = (2.6, 2.6, 0.28)     # sandbox w, l, h
BED = (1.2, 2.6, 0.22)          # vegetable bed w, l, h
PATH_W = 1.8          # worn desire line
WHEEL = (1.8, 0.28, 0.12)       # car park wheel stop
LAUNDRY = ["#c8c2b4", "#8fa3b0", "#b0563f", "#d9d2c0", "#5f7465", "#c9b896"]

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "flowerbed": 0.06, "parking": 0.0}


def _lanes(cell):
    """Traffic-lane polygons (drivable roads near this cell), same buffer as the checker."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(bx[0] - 30, bx[1] - 30, bx[2] + 30, bx[3] + 30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    g = shapely.union_all(gs) if gs else None
    if g is not None: shapely.prepare(g)
    return g


def _free(yard, lane, x, y, pad=1.0):
    """Point inside yard and clear of traffic lanes."""
    if not yard.contains(Point(x, y)): return False
    if lane is not None and lane.buffer(pad).intersects(Point(x, y).buffer(0.4)): return False
    return True


def _span_free(comp, hs, lane, a, b):
    """Whole straight run a..b inside the courtyard, out of buildings and lanes."""
    for i in range(9):
        t = i / 8
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        p = Point(x, y)
        if not comp.contains(p): return False
        if hs.contains(p): return False
        if lane is not None and lane.buffer(0.8).contains(p): return False
    return True


def build(cell, m, lod):
    sf = surfaces(cell)
    lane = _lanes(cell)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(shapely.box(*[D.cells[cell]["bounds"][i] for i in (0, 1, 2, 3)]).buffer(5))])
    shapely.prepare(hs)
    yard = sf.get("yard")
    if yard is None: return
    r = rng(cell, "details")
    comps = shapely.get_parts(yard) if yard.geom_type == "MultiPolygon" else [yard]
    comps = sorted([c for c in comps if c.area > 150], key=lambda c: -c.area)

    if lod >= 1:
        # far away: only the worn paths, few triangles
        for c in comps[:6]:
            _desire_lines(m, c, lane, r, step=8.0)
        return

    # ---- courtyard desire lines -------------------------------------------------
    for c in comps:
        _desire_lines(m, c, lane, r, step=2.0)

    # ---- clothes lines and sandboxes in the big courtyards ----------------------
    n_line = n_sand = 0
    for c in comps:
        if c.area < 400: continue
        inner = c.buffer(-3.0)
        if inner.is_empty: continue
        x0, y0, x1, y1 = inner.bounds
        # clothes line: two poles across the shorter side of the courtyard
        for _ in range(8):
            if n_line >= 6: break
            ang = r.uniform(0, math.pi)
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            L = min(9.0, math.sqrt(c.area) * 0.5)
            a = (cx - math.cos(ang) * L / 2, cy - math.sin(ang) * L / 2)
            b = (cx + math.cos(ang) * L / 2, cy + math.sin(ang) * L / 2)
            if not (_free(c, lane, *a, 1.0) and _free(c, lane, *b, 1.0)): continue
            if not _span_free(c, hs, lane, a, b): continue
            n_line += 1
            _clothes_line(m, a, b, r)
            break
        # sandbox: centre kept half a diagonal (1.9 m) clear of buildings and yard edge
        if n_sand < 3 and c.area > 600 and r.random() < 0.7:
            for _ in range(6):
                x, y = r.uniform(x0, x1), r.uniform(y0, y1)
                p = Point(x, y)
                if _free(c, lane, x, y, 1.6) and not hs.buffer(2.0).contains(p) and c.buffer(-2.0).contains(p):
                    n_sand += 1
                    _sandbox(m, x, y, r.uniform(0, 90))
                    break

    # ---- community garden: raised beds ------------------------------------------
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=garden": continue
        g = Polygon(a["ring"])
        x0, y0, x1, y1 = g.bounds
        rg = rng(a["id"], "garden")
        # two rows of beds along the long side
        along_x = (x1 - x0) >= (y1 - y0)
        w, l, h = BED
        rows = 2 if along_x else 2
        for i in range(rows):
            for j in range(4):
                if along_x:
                    bx, by = x0 + 1.2 + j * (l + 0.9), y0 + 1.0 + i * (w + 0.8)
                    rot = 0.0
                else:
                    bx, by = x0 + 1.0 + i * (w + 0.8), y0 + 1.2 + j * (l + 0.9)
                    rot = 90.0
                if not g.contains(Point(bx, by)): continue
                z = ground(bx, by)
                m.box("wood", (bx, by, z + h / 2 + 0.02), (l if rot == 0 else w, w if rot == 0 else l, h), rot=rot,
                      color=["#8a6f52", "#7c6248", "#93765a"][rg.randrange(3)])
                m.box("soil", (bx, by, z + h + 0.03), (l - 0.15 if rot == 0 else w - 0.15, w - 0.15 if rot == 0 else l - 0.15, 0.04), rot=rot, color="#4a3a2c")

    # ---- wheel stops at the car parks -------------------------------------------
    park = sf.get("parking")
    if park is not None:
        ps = shapely.get_parts(park) if park.geom_type == "MultiPolygon" else [park]
        rg = rng(cell, "wheel")
        for p in ps:
            if p.area < 20: continue
            x0, y0, x1, y1 = p.bounds
            # stops along the longer side, one per 3 m
            if (x1 - x0) >= (y1 - y0):
                n = max(1, int((x1 - x0) / 3.2))
                for i in range(n):
                    x, y = x0 + (i + 0.5) * (x1 - x0) / n, y0 + 0.8
                    if lane is not None and lane.contains(Point(x, y)): continue
                    m.box("concrete", (x, y, ground(x, y) + WHEEL[2] / 2), (WHEEL[0], WHEEL[1], WHEEL[2]), rot=0,
                          color="#b9b4a6" if rg.random() < 0.5 else "#a8a49a")
            else:
                n = max(1, int((y1 - y0) / 3.2))
                for i in range(n):
                    x, y = x0 + 0.8, y0 + (i + 0.5) * (y1 - y0) / n
                    if lane is not None and lane.contains(Point(x, y)): continue
                    m.box("concrete", (x, y, ground(x, y) + WHEEL[2] / 2), (WHEEL[1], WHEEL[0], WHEEL[2]), rot=0, color="#b0aca0")


def _desire_lines(m, comp, lane, r, step):
    """Two worn gravel strips crossing a courtyard, avoiding traffic lanes."""
    if comp.area < 300: return
    x0, y0, x1, y1 = comp.bounds
    diag = math.hypot(x1 - x0, y1 - y0)
    for k in range(2):
        a = comp.exterior.interpolate(r.uniform(0.05, 0.45), normalized=True)
        b = comp.exterior.interpolate(r.uniform(0.55, 0.95), normalized=True)
        a, b = Point(a), Point(b)
        line = LineString([a, b])
        part = line.intersection(comp.buffer(-1.2))
        if part.is_empty: continue
        segs = shapely.get_parts(part) if part.geom_type in ("MultiLineString", "GeometryCollection") else [part]
        for s in segs:
            if s.geom_type != "LineString" or s.length < 6: continue
            mid = s.interpolate(0.5, normalized=True)
            if lane is not None and lane.buffer(0.5).distance(mid) < 1.0: continue
            strip = s.buffer(PATH_W / 2, cap_style=2)
            m.drape("gravel", strip, dz=0.02, step=step, color="#b7ac97")


def _clothes_line(m, a, b, r):
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + POLE_H)], POLE_R, 6, "#5a5c5e")
    n = 12
    pts = []
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + LINE_H - 0.12 * math.sin(math.pi * t)   # sags a little
        pts.append((x, y, z))
    m.tube("metal_dark", pts, WIRE_R, 4, "#3c3e40")
    # a few pieces of laundry on the line
    for _ in range(r.randrange(2, 5)):
        t = r.uniform(0.15, 0.85)
        i = int(t * n)
        i = min(max(i, 1), n - 1)
        x, y, z = pts[i]
        w = r.uniform(0.5, 0.9); h = r.uniform(0.6, 1.1)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        m.quad("fabric", (x - w / 2 * math.cos(ang), y - w / 2 * math.sin(ang), z),
               (x + w / 2 * math.cos(ang), y + w / 2 * math.sin(ang), z),
               (x + w / 2 * math.cos(ang), y + w / 2 * math.sin(ang), z - h),
               (x - w / 2 * math.cos(ang), y - w / 2 * math.sin(ang), z - h),
               color=LAUNDRY[r.randrange(len(LAUNDRY))])


def _sandbox(m, x, y, rot):
    w, l, h = SAND_BOX
    z = ground(x, y)
    m.box("wood", (x, y, z + h / 2), (w, l, h), rot=rot, color="#8a6f52")
    m.box("sand", (x, y, z + h - 0.02), (w - 0.16, l - 0.16, 0.10), rot=rot, color="#cbb98f")


def place(cell):
    """Benches under courtyard trees, picnic tables by the garden, a few bins by the garages."""
    sf = surfaces(cell)
    lane = _lanes(cell)
    yard = sf.get("yard")
    r = rng(cell, "place")
    out = []

    def z_at(x, y):
        pt = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway", "steps", "path_unpaved", "grass", "yard", "wood", "parking"):
            g = sf.get(k)
            if g is not None and g.contains(pt):
                return ground(x, y) + _DZ.get(k, 0.0)
        return ground(x, y) + 0.06

    def ok(x, y):
        if lane is not None and lane.contains(Point(x, y)): return False
        for b in D.buildings:
            if b.cell == cell and b.poly().buffer(-.3).covers(Point(x, y)): return False
        return True

    # benches under trees that stand in the courtyards
    if yard is not None:
        trees = [p for p in D.points.get("tree", ()) if p["cell"] == cell and yard.contains(Point(p["x"], p["y"]))]
        r.shuffle(trees)
        placed = 0
        for t in trees:
            if placed >= 10: break
            x, y = t["x"], t["y"]
            ang = r.uniform(0, 2 * math.pi)
            bx, by = x + 1.9 * math.cos(ang), y + 1.9 * math.sin(ang)
            if not yard.contains(Point(bx, by)) or not ok(bx, by): continue
            out.append(("furniture/bench", bx, by, z_at(bx, by), math.degrees(ang) + 90.0 + r.uniform(-8, 8), 1.0))
            placed += 1

    # picnic table in the community garden
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=garden": continue
        g = Polygon(a["ring"])
        pt = g.representative_point()
        if ok(pt.x, pt.y):
            out.append(("furniture/picnic_table", pt.x, pt.y, z_at(pt.x, pt.y), r.uniform(0, 180), 1.0))

    return out