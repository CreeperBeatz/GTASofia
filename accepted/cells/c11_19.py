"""Cell c11_19 - old villa quarter west of the centre (region r1_1, "Serdika" label):
1910-1952 plaster villas with tile roofs around the church of Св. ап. Петър и Павел,
1980s panel blocks and the 15-floor Разсадника tower to the north, a football pitch and
pond in the west, park grass and small dirt footpaths.

This file adds only what the map data leaves out:
  - the paved walk from the church gate to the west door (the precinct itself is bare),
  - two worn dirt footpaths through the park west of the houses,
  - clotheslines in three villa yards,
  - park furniture and a few trees on the grass.
All positions were checked to be off the carriageways (R.in_lane) and off building footprints.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as R

# ----------------------------------------------------------------- constants
# the data has a small access drive from the north through the church gate that ends
# at y=2234; this walk only links its end to the west door of the bell tower
CHURCH_WALK = [(576.8, 2233.0), (576.3, 2228.0), (576.0, 2225.0)]
CHURCH_WALK_W = 1.9
PARK_A = [(494.0, 2309.0), (486.0, 2310.5), (480.0, 2312.0), (472.0, 2316.0)]   # to the pitch / info board
PARK_B = [(494.0, 2309.0), (489.0, 2290.0), (486.0, 2270.0), (488.0, 2250.0), (490.0, 2235.0), (489.0, 2224.0)]
PARK_W = 1.6
CLOTHLINES = [(585.0, 2306.0), (548.0, 2334.0), (588.0, 2330.0)]
FABRIC = ["#b9c4cc", "#c9c0b0", "#a9b3a0", "#c4b3b0", "#9fb0bd", "#cbb9a6"]     # muted sheets on the lines


def _strip(pts, width):
    """Flat-capped polygon along a 2D polyline."""
    g = LineString(pts).buffer(width / 2.0, cap_style=2, join_style=1)
    return g


def _clothesline(m, x, y, r, clear):
    """Two posts, three sagging lines and a couple of sheets of laundry.
    Tries directions/lengths until both ends stand clear of buildings and lanes."""
    z = ground(x, y)
    for _ in range(24):
        L = 4.5 + 3.0 * r.random()
        a = r.random() * math.pi
        dx, dy = math.cos(a) * L / 2, math.sin(a) * L / 2
        ok = True
        for px, py in ((x - dx, y - dy), (x, y), (x + dx, y + dy)):
            if R.in_lane(px, py, 0) or clear.contains(Point(px, py)):
                ok = False
                break
        if not ok:
            continue
        p0 = (x - dx, y - dy)
        p1 = (x + dx, y + dy)
        for p in (p0, p1):
            zg = ground(*p)
            m.tube("wood", [(p[0], p[1], zg - 0.05), (p[0], p[1], zg + 1.55)], 0.045, sides=5)
        for h in (1.42, 1.20, 0.98):
            pts = [(p0[0], p0[1], z + h), (x, y, z + h - 0.07), (p1[0], p1[1], z + h)]
            m.tube("metal_dark", pts, 0.008, sides=4, caps=False)
        # sheets hanging from the two upper lines
        for i, h in enumerate((1.42, 1.20)):
            if r.random() < 0.25:
                continue
            t = 0.25 + 0.5 * r.random()
            w = 0.6 + 0.5 * r.random()
            hl = 0.75 + 0.35 * r.random()
            cx, cy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            # perpendicular sway so the sheet is not exactly in the line plane
            nx, ny = -math.sin(a), math.cos(a)
            off = 0.06 * (1 if r.random() < 0.5 else -1)
            col = FABRIC[int(r.random() * len(FABRIC))]
            top = z + h - 0.07 * (1 - abs(2 * t - 1)) * 0.9
            m.quad("fabric",
                   (cx - dx / L * w / 2, cy - dy / L * w / 2, top),
                   (cx + dx / L * w / 2, cy + dy / L * w / 2, top),
                   (cx + dx / L * w / 2 + nx * off, cy + dy / L * w / 2 + ny * off, top - hl),
                   (cx - dx / L * w / 2 + nx * off, cy - dy / L * w / 2 + ny * off, top - hl),
                   color=col)
        return
    # no clear spot found: leave this yard empty


def build(cell, m, lod):
    if lod >= 1:                                               # far away: paths are invisible, nothing to draw
        return
    # paved link from the end of the church access drive to the west door
    m.drape("paving_slab", _strip(CHURCH_WALK, CHURCH_WALK_W), 0.10, step=2)
    # worn dirt footpaths through the park grass
    m.drape("soil", _strip(PARK_A, PARK_W), 0.08, step=2)
    m.drape("soil", _strip(PARK_B, PARK_W), 0.08, step=2)
    # clotheslines in the villa yards between Коньовица and Индже войвода
    r = rng(cell, "clotheslines")
    clear = shapely.union_all([shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]).buffer(0.4)
    for x, y in CLOTHLINES:
        if R.in_lane(x, y, 0):
            continue
        _clothesline(m, x, y, r, clear)


def place(cell):
    g = ground
    z = lambda x, y: g(x, y)
    zp = lambda x, y: g(x, y) + 0.13                           # on pavement
    r = rng(cell, "place")

    # park furniture around the pond and the pitch
    yield "furniture/bench_iron", 487.5, 2223.0, z(487.5, 2223.0), 250, 1.0
    yield "furniture/bench_iron", 492.0, 2227.0, z(492.0, 2227.0), 235, 1.0
    yield "furniture/picnic_table", 494.5, 2221.5, z(494.5, 2221.5), 20, 1.0
    yield "furniture/bench", 474.0, 2313.0, z(474.0, 2313.0), 180, 1.0   # facing the pitch
    yield "furniture/drinking_fountain", 476.5, 2309.5, z(476.5, 2309.5), 180, 1.0
    yield "furniture/info_board", 471.5, 2316.5, z(471.5, 2316.5), 0, 1.0
    yield "furniture/container_green", 469.0, 2306.0, z(469.0, 2306.0), 10, 1.0
    yield "furniture/bench", 441.0, 2258.0, z(441.0, 2258.0), 0, 1.0     # under a tree by the pitch
    yield "furniture/bin_steel", 544.5, 2268.2, z(544.5, 2268.2), 0, 1.0
    yield "furniture/trashbag", 545.3, 2268.8, z(545.3, 2268.8), 0, 1.0
    # benches on the pavement south of the church, facing the street
    yield "furniture/bench", 590.0, 2260.3, zp(590.0, 2260.3), 270, 1.0
    yield "furniture/bench", 596.0, 2259.2, zp(596.0, 2259.2), 270, 1.0
    # park lights along the dirt paths
    yield "lights/lamp_park", 488.0, 2240.0, z(488.0, 2240.0), 0, 1.0
    yield "lights/lamp_park", 481.0, 2262.0, z(481.0, 2262.0), 90, 1.0
    yield "lights/lamp_park", 497.0, 2300.0, z(497.0, 2300.0), 0, 1.0
    # trees the data does not have: willows by the pond, a poplar on the park edge
    yield "trees/willow", 486.0, 2225.5, z(486.0, 2225.5), 0, 1.0
    yield "trees/willow", 452.0, 2222.0, z(452.0, 2222.0), 0, 1.0
    yield "trees/poplar", 497.0, 2285.0, z(497.0, 2285.0), 0, 1.0
    # shrubs planted around the church precinct, off the access drive
    for i, (sx, sy) in enumerate([(590.0, 2248.0), (588.0, 2240.0), (586.0, 2232.0), (592.0, 2242.0), (571.0, 2244.0)]):
        yield "trees/shrub", sx, sy, z(sx, sy), r.random() * 360, 0.9 + 0.3 * r.random()