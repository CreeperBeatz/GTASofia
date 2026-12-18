"""c53_-6 — ж.к. Дружба 2, the courtyards between the panel rows (бл. 211-215, 220-223).

The blocks and the streets are the data's; this file only adds what a 40-year-old
estate grows between them: worn desire paths from every staircase door to the nearest
paved path, sand under the two mapped playgrounds, clothes lines strung across the
courtyards, low flower beds at a few block corners, and the furniture that goes with
all of it (benches, bins, picnic tables, bike racks, green transformer cabinets).

build(cell, m, lod): lod 0 full, lod 1 only the desire paths (step 8), lod 2 nothing.
place(cell): props at the mapped playground points and along the paths.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box

CELL = "c53_-6"

PATH_DZ = 0.09          # worn dirt: 3 cm above the grass drape (0.06), no z-fighting
SAND_DZ = 0.10
BED_DZ = 0.12           # soil inside a flower bed
# the three mapped playground points (the third one belongs to the small house
# m2889317233, whose own footprint the point falls inside -> the set goes just south)
PLAY_A = (8849.3, -2655.6)
PLAY_B = (8974.1, -2659.2)
PLAY_C = (8897.0, -2776.5)
# clothes lines: (x0, y0, x1, y1) across open courtyard ground
LINES = [(8838.0, -2668.0, 8847.0, -2669.5),
         (8894.0, -2700.0, 8903.0, -2699.0),
         (8877.0, -2782.0, 8886.0, -2783.0)]
# flower beds: (cx, cy, sx, sy) at block corners facing the courtyards
BEDS = [(8824.5, -2706.0, 3.0, 6.0), (8824.5, -2643.0, 3.0, 5.0),
        (8880.0, -2686.0, 5.0, 3.0), (8904.0, -2644.0, 3.0, 5.0),
        (8936.0, -2742.0, 3.0, 5.0), (8872.0, -2752.0, 3.0, 5.0)]
DZ = {"pavement": 0.13, "path_paved": 0.13, "path_unpaved": 0.02, "cycleway": 0.13,
      "grass": 0.06, "wood": 0.06, "yard": 0.06, "playground": 0.06, "parking": 0.0,
      "bare": 0.0, "industrial": 0.0, "sand": SAND_DZ}


def _enters(f):
    """world points of the building's entrances (edge index + distance along it)"""
    ring = f["ring"]; n = len(ring)
    for e in f.get("entrances") or []:
        i = e["edge"] % n
        p0 = np.array(ring[i], float); p1 = np.array(ring[(i + 1) % n], float)
        d = p1 - p0; L = float(np.hypot(*d)) or 1.0
        yield float(p0[0] + d[0] / L * e["at"]), float(p0[1] + d[1] / L * e["at"])


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "path_unpaved", "parking", "carriageway", "building"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p): return k
    return None


def build(cell, m, lod):
    if cell != CELL or lod > 1: return
    bx = cell_box(cell)
    sf = surfaces(cell)
    step = 2.0 if lod == 0 else 8.0
    r = rng(cell, "desire")

    # ---- worn desire paths: staircase doors that are not already on a path
    tg = shapely.union_all([sf[k] for k in ("path_paved", "path_unpaved", "pavement", "parking") if sf.get(k) is not None])
    shapely.prepare(tg)
    off = shapely.union_all([sf[k] for k in ("carriageway",) if sf.get(k) is not None]) if sf.get("carriageway") is not None else None
    for b in D.in_cell("buildings", cell):
        f = D.by_id[b["id"]]
        for (x, y) in _enters(f):
            p = Point(x, y); q = nearest_points(p, tg)[1]
            dist = math.hypot(x - q.x, y - q.y)
            if dist < 5.5 or dist > 34: continue               # short links are already paved over
            dx, dy = q.x - x, q.y - y; L = math.hypot(dx, dy) or 1.0
            j = r.uniform(-2.2, 2.2)                            # walked, not surveyed
            line = LineString([(x, y), ((x + q.x) / 2 - dy / L * j, (y + q.y) / 2 + dx / L * j), (q.x, q.y)])
            g = line.buffer(r.uniform(0.7, 1.0), cap_style=1).intersection(bx)
            if off is not None: g = g.difference(off)
            if g.is_empty or g.area < 4: continue
            m.drape("soil", g, PATH_DZ, step, "#8a7a63" if r.random() < 0.3 else None)

    if lod > 0: return

    # ---- sand under the two open playgrounds
    for (px, py), rad in ((PLAY_A, 5.5), (PLAY_B, 6.0)):
        ring = [(px + rad * math.cos(a), py + rad * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 15)[:-1]]
        g = Polygon(ring).intersection(bx)
        if not g.is_empty: m.drape("sand", g, SAND_DZ, 2.0)

    # ---- clothes lines: two steel posts, two strands, an occasional sheet
    for (x0, y0, x1, y1) in LINES:
        z0, z1 = float(ground(x0, y0)), float(ground(x1, y1))
        for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
            m.tube("metal_dark", [(px, py, pz - 0.1), (px, py, pz + 2.1)], 0.035, 6, "#6d7377")
        for h in (1.55, 2.0):
            m.tube("metal", [(x0, y0, z0 + h), (x1, y1, z1 + h)], 0.008, 4, "#b9b4a8")
        if r.random() < 0.8:                                    # a sheet or two hanging
            t = r.uniform(0.3, 0.7); sx = x0 + (x1 - x0) * t; sy = y0 + (y1 - y0) * t
            sz = z0 + (z1 - z0) * t + 1.5
            w = r.uniform(0.7, 1.1); hang = r.uniform(0.8, 1.1)
            ang = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
            ox, oy = math.cos(ang) * w / 2, math.sin(ang) * w / 2
            col = r.choice(("#c8c2b2", "#aeb6ba", "#c9b8a8", "#9aa8b0"))
            m.quad("fabric", (sx - ox, sy - oy, sz), (sx + ox, sy + oy, sz), (sx + ox, sy + oy, sz - hang), (sx - ox, sy - oy, sz - hang), col)

    # ---- low flower beds at block corners: brick kerb + soil inside
    for (cx, cy, sx, sy) in BEDS:
        zc = float(ground(cx, cy))
        ring = [(cx - sx / 2, cy - sy / 2), (cx + sx / 2, cy - sy / 2), (cx + sx / 2, cy + sy / 2), (cx - sx / 2, cy + sy / 2)]
        m.prism("brick", ring, zc - 0.12, zc + 0.30, top=False, color="#9a5a44")
        m.drape("soil", Polygon(ring).intersection(bx), BED_DZ + 0.17, 2.0, "#6d5b45")


def place(cell):
    """benches, bins, picnic tables, bike racks, transformer cabinets and the
    playground sets at the three mapped playground points"""
    if cell != CELL: return
    sf = surfaces(cell)
    r = rng(cell, "props")

    def z_at(x, y):
        return float(ground(x, y)) + DZ.get(_cls(sf, x, y) or "", 0.06)

    # ---- playground sets (furniture only auto-places mapped playground AREAS;
    #      these three are points, so the sets come from here)
    for (px, py), items, rad, a0, a1 in ((PLAY_A, ("slide", "swing", "spring_rider"), 3.2, 0.0, 2 * math.pi),
                                         (PLAY_B, ("swing", "slide", "climbing_frame"), 3.6, 0.0, 2 * math.pi),
                                         (PLAY_C, ("spring_rider", "slide"), 2.4, math.pi * 1.1, math.pi * 1.9)):
        for nm in items:
            a = r.uniform(a0, a1)
            x, y = px + rad * math.cos(a), py + rad * math.sin(a)
            if _cls(sf, x, y) in ("building", "carriageway", None): continue
            yield "furniture/" + nm, x, y, z_at(x, y), r.uniform(0, 360), 0.85 if (px, py) == PLAY_C else 1.0
        for k in range(2):                                      # a bench for the watchers
            a = r.uniform(0, 2 * math.pi)
            x, y = px + (rad + 2.6) * math.cos(a), py + (rad + 2.6) * math.sin(a)
            if _cls(sf, x, y) in ("building", "carriageway", None): continue
            yield "furniture/bench", x, y, z_at(x, y), math.degrees(math.atan2(py - y, px - x)) + r.uniform(-8, 8), 1.0

    # ---- benches along the walked routes, facing the path they stand beside
    tg = shapely.union_all([sf[k] for k in ("path_paved", "path_unpaved", "pavement") if sf.get(k) is not None])
    shapely.prepare(tg)
    for (ax, ay) in ((8849, -2661), (8861, -2646), (8900, -2664), (8884, -2702),
                     (8960, -2668), (8893, -2775), (8846, -2788), (8940, -2750)):
        q = nearest_points(Point(ax, ay), tg)[1]
        dx, dy = q.x - ax, q.y - ay; L = math.hypot(dx, dy) or 1.0
        x, y = ax + dx / L * min(1.6, L * 0.4), ay + dy / L * min(1.6, L * 0.4)
        c = _cls(sf, x, y)
        if c in ("building", "carriageway", "parking", None): continue
        nm = "furniture/bench_iron" if r.random() < 0.45 else "furniture/bench"
        yield nm, x, y, z_at(x, y), math.degrees(math.atan2(dy, dx)) + r.uniform(-6, 6), 0.94 + 0.12 * r.random()

    # ---- bins beside the busiest corners
    for (x, y) in ((8852, -2652), (8971, -2655), (8890, -2700), (8900, -2779), (8843, -2786)):
        c = _cls(sf, x, y)
        if c in ("building", "carriageway", None): continue
        yield "furniture/bin_steel", x, y, z_at(x, y), r.uniform(0, 360), 1.0

    # ---- picnic tables by the playgrounds
    for (x, y) in ((8856, -2649), (8967, -2653)):
        if _cls(sf, x, y) in ("building", "carriageway", None): continue
        yield "furniture/picnic_table", x, y, z_at(x, y), r.uniform(0, 180), 1.0

    # ---- bike racks beside staircase doors
    for (x, y) in ((8823.5, -2699), (8903.5, -2667), (8939.5, -2751), (8868.5, -2789)):
        c = _cls(sf, x, y)
        if c in ("building", "carriageway", None): continue
        yield "furniture/bike_rack", x, y, z_at(x, y), r.uniform(0, 180), 1.0

    # ---- green transformer cabinets in the courtyards (every estate has them)
    for (x, y) in ((8827.0, -2694.0), (8906.0, -2690.0), (8945.0, -2748.0)):
        c = _cls(sf, x, y)
        if c in ("building", "carriageway", None): continue
        yield "furniture/cabinet_s", x, y, z_at(x, y), r.uniform(0, 360), 1.0