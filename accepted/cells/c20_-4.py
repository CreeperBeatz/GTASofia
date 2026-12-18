"""Cell c20_-4: the Vitosha metro corner of bul. Cherni Vrah / Filip Kutev.

What the shared modules leave empty and this file fills:
  - the little plaza with the mapped fountain (amenity=fountain) by the metro
    entrances: paved square, stone basin, water, bench ring
  - a roadside billboard on the grass by the panel block (no brand: plain panel)
  - the worn courtyard between the panel block and the old houses of
    Cherni Vrah 57: gravel footpath, benches, a clothes line
  - street furniture the data names: bin at the bus stop, ticket cabinets by
    the metro, info board at the station mouth
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

WALK = ("grass", "yard", "bare", "industrial", "path_unpaved")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(p):
            return k
    return None


def _on_walk(sf, x, y):
    return not R.in_lane(x, y) and _cls(sf, x, y) in WALK


def _worn(m, sf, pts, w=1.5):
    """gravel footpath over the ground people actually walk on"""
    ok = [p for p in pts if _on_walk(sf, *p)]
    if len(ok) < 2:
        return
    line = LineString(ok).buffer(w / 2, cap_style=1, join_style=1)
    m.drape("gravel", line, 0.09, step=2.0, color="#a49c8e")     # dark tint: worn gravel, not pale dust


def _area_poly(cell, kind):
    out = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == kind:
            pts = a.get("ring") or a.get("pts")
            if pts:
                out.append(Polygon(pts))
    return out


def _fountain(m, cx, cy, z):
    """stone basin 3.4 m radius, water inside, a jet in the middle"""
    m.revolve("stone", [(0.0, 0.0), (3.4, 0.0), (3.4, 0.72), (3.05, 0.72), (3.05, 0.16), (0.0, 0.16)],
              (cx, cy, z), sides=16, color="#b7b0a2")
    ring = [(cx + 3.0 * math.cos(a), cy + 3.0 * math.sin(a)) for a in
            [i * math.pi / 8 for i in range(16)]]
    m.polygon("water", ring, z + 0.62, color="#547482")          # high enough to see over the rim
    m.revolve("stone", [(0.0, 0.0), (0.5, 0.0), (0.35, 0.5), (0.12, 0.9), (0.0, 0.9)],
              (cx, cy, z + 0.16), sides=10, color="#c4bdae")
    m.tube("water", [(cx, cy, z + 1.0), (cx, cy, z + 2.1)], 0.035, 5, "#7d95a0")


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "plaza")
    sf = surfaces(cell)
    # ---- fountain plaza -------------------------------------------------
    for poly in _area_poly(cell, "amenity=fountain"):
        c = poly.centroid
        m.drape("paving", poly, 0.13, step=2.0, color="#c9c4ba")
        if lod == 0:
            _fountain(m, c.x, c.y, ground(c.x, c.y) + 0.13)
    # ---- billboard on the grass by the panel block ----------------------
    bx, by = 2285.0, -2324.0
    if _on_walk(sf, bx, by):
        bz = ground(bx, by)
        for sx in (-2.3, 2.3):
            m.tube("metal_dark", [(bx + sx, by, bz), (bx + sx, by, bz + 2.8)], 0.09, 6, "#6d6a64")
        m.box("flat", (bx, by, bz + 3.8), (5.6, 0.16, 2.2), 0.0, "#8d8878")
        m.box("flat", (bx, by - 0.10, bz + 3.8), (5.2, 0.02, 1.8), 0.0, "#b3ac9c")
        # faded poster on the board: two dull blocks, no brand
        m.box("flat", (bx - 1.35, by - 0.12, bz + 3.95), (2.3, 0.02, 1.4), 0.0, "#6e7d84")
        m.box("flat", (bx + 1.55, by - 0.12, bz + 3.45), (1.7, 0.02, 0.8), 0.0, "#8d6a52")
    # ---- courtyard: worn paths, clothes line ----------------------------
    _worn(m, sf, [(2297, -2331), (2291, -2327), (2287, -2322), (2286, -2317)])
    _worn(m, sf, [(2291, -2327), (2288, -2333), (2285, -2338), (2284, -2343)])
    if lod == 0:
        x0, y0, x1, y1 = 2289.0, -2329.0, 2295.0, -2326.0
        if _on_walk(sf, x0, y0) and _on_walk(sf, x1, y1):
            z0, z1 = ground(x0, y0), ground(x1, y1)
            for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
                m.tube("wood", [(px, py, pz), (px, py, pz + 2.25)], 0.05, 6, "#8a6f52")
            m.tube("metal_dark", [(x0, y0, z0 + 2.2), (x1, y1, z1 + 2.2)], 0.012, 4, "#5f5c56")
            cols = ["#bdb9ae", "#77828c", "#9d7b62"]
            for i, t in enumerate((0.25, 0.5, 0.75)):
                px = x0 + (x1 - x0) * t
                py = y0 + (y1 - y0) * t
                pz = z0 + (z1 - z0) * t + 2.18
                m.box("fabric", (px, py, pz - 0.35), (0.55, 0.02, 0.7), 0.0, cols[i])


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    # benches around the fountain
    for poly in _area_poly(cell, "amenity=fountain"):
        c = poly.centroid
        for ang in (45, 135, 225, 315):
            a = math.radians(ang)
            x = c.x + 5.6 * math.cos(a)
            y = c.y + 5.6 * math.sin(a)
            if _on_walk(sf, x, y):
                yield "furniture/bench", x, y, ground(x, y) + 0.06, math.degrees(a) + 180, 1.0
    # courtyard benches
    for x, y in ((2289.5, -2324.5), (2286.5, -2330.0)):
        if _on_walk(sf, x, y):
            yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0
    # benches and a bin on the retail front square
    for x, y in ((2304.0, -2221.0), (2309.0, -2219.5), (2314.0, -2221.0)):
        if not R.in_lane(x, y) and _cls(sf, x, y) in ("pavement", "path_paved"):
            yield "furniture/bench", x, y, ground(x, y) + 0.13, r.uniform(0, 360), 1.0
    if not R.in_lane(2306.5, -2218.0) and _cls(sf, 2306.5, -2218.0) in ("pavement", "path_paved"):
        yield "furniture/bin_steel", 2306.5, -2218.0, ground(2306.5, -2218.0) + 0.13, r.uniform(0, 360), 1.0
    # bin at the bus stop that has one
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell or (p.get("tags") or {}).get("bin") != "yes":
            continue
        x, y = p["x"] - 1.5, p["y"] + 1.2
        x, y = R.push_out(x, y)
        k = _cls(sf, x, y)
        if k in ("pavement", "path_paved"):
            yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, r.uniform(0, 360), 1.0
    # ticket cabinets by the metro mouths
    if _on_walk(sf, 2270.0, -2225.5):
        yield "furniture/cabinet_s", 2270.0, -2225.5, ground(2270, -2225.5) + 0.06, 90, 1.0
    # info board at the station mouth
    for x, y in ((2230.5, -2276.0), (2271.5, -2262.0)):
        if _on_walk(sf, x, y):
            yield "furniture/info_board", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0