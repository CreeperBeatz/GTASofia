"""c-2_37: Obelya fringe. Obelyavska shose cuts diagonally across the cell; north of
it the warehouse yard and the "Metroredepo Obelya" depot behind its perimeter fence,
south of it the roadside shops and grass. Worn dirt roads in the yard, refuse
containers by the docks, lamps along the highway."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import ground, rng
from ks import roads as RO
from ks.data import D

B = box(-2200, 5800, -2000, 6000)
FENCE_COL = "#777c7b"

# south boundary of the depot landuse, clipped to this cell; the depot access road
# crosses it, so the fence leaves a gap wherever a road runs through
DEPOT_LINE = [(-2182.5, 6000), (-2131, 5958), (-2110, 5986), (-2104, 5980), (-2000, 5901)]
SHOSE = LineString([(-2200, 6000), (-2180, 5988), (-2083, 5911), (-2030, 5870),
                    (-1980, 5840), (-1949, 5824), (-1918, 5807)])


def _path(m, pts, w, dz=.06, step=4):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(B)
    if g.is_empty: return
    m.drape("soil", g, dz, step=step)      # soil texture keeps its natural dusty colour


def _depot_fence(m, r):
    line = LineString(DEPOT_LINE)
    houses = [b.poly() for b in D.buildings if b.poly().intersects(line.buffer(4))]
    for h in houses: shapely.prepare(h)
    lane = shapely.union_all([RO.line(x).buffer(x["width"] / 2 - .1, cap_style=2)
                              for x in RO.drivable() if not x.get("tunnel") and not x.get("bridge")
                              and RO.line(x).intersects(B.buffer(30))] or [shapely.Point(1e9, 1e9)])
    shapely.prepare(lane)

    def clear(t):
        return not lane.contains(t)

    s, n_bay = 0.0, 3.0
    while s < line.length - .1:
        s1 = min(s + n_bay, line.length)
        p, q = line.interpolate(s), line.interpolate(s1)
        mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
        mid = Point(mx, my)
        skip = not (clear(p) and clear(mid) and clear(q))   # gap wherever a road crosses
        in_house = any(h.contains(mid) for h in houses)
        if not skip and not in_house:
            z0, z1 = ground(mx, my) + .35, ground(mx, my) + 2.0
            a = (p.x, p.y, z0); b = (q.x, q.y, z0); c = (q.x, q.y, z1); d = (p.x, p.y, z1)
            m.quad("metal", a, b, c, d, FENCE_COL)                       # panel, both faces
            m.quad("metal", d, c, b, a, FENCE_COL)
            m.tube("metal_dark", [(p.x, p.y, z0), (q.x, q.y, z0)], .03, 4)   # top rail
        if not skip and clear(q) and not any(h.contains(Point(q.x, q.y)) for h in houses):
            m.box("concrete", (q.x, q.y, ground(q.x, q.y) + 1.1), (.11, .11, 2.2), 0, "#8d8f8c", bottom=False)
        s = s1
    # plinth in 6 m pieces, leaving the same gaps and avoiding any building
    for i in range(int(line.length / 6) + 1):
        s0, s1 = i * 6.0, min((i + 1) * 6.0, line.length)
        if s0 >= line.length: break
        p, q = line.interpolate(s0), line.interpolate(s1)
        mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
        if not (clear(p) and clear(Point(mx, my)) and clear(q)): continue
        if any(h.contains(Point(mx, my)) for h in houses): continue
        ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
        m.box("concrete", (mx, my, ground(mx, my) + .15), (p.distance(q) + .05, .26, .35), ang, "#9a968c", bottom=False)
    # the gate spot is left as a plain fence gap (the access road crosses here)


def build(cell, m, lod):
    r = rng(cell, "details")
    # ---- worn dirt roads in the yard (north of the highway)
    _path(m, [(-2034, 5880), (-2034, 5895), (-2034, 5908)], 3.0)     # from the highway edge
    _path(m, [(-2036, 5884), (-2058, 5901), (-2080, 5919), (-2100, 5931), (-2112, 5940)], 2.5)   # west to the sheds
    _path(m, [(-2096, 5916), (-2140, 5938), (-2168, 5944)], 2.5)     # to the big warehouse dock
    if lod >= 1:
        return
    _depot_fence(m, r)


def place(cell):
    g = ground
    # refuse by the docks and the scrap corner
    yield "furniture/container", -2073, 5934, g(-2073, 5934), 90, 1.0
    yield "furniture/container", -2076, 5931.5, g(-2076, 5931.5), 90, 1.0
    yield "furniture/trashbag", -2074.5, 5931, g(-2074.5, 5931), 0, 1.0
    yield "furniture/container_green", -2145, 5940, g(-2145, 5940), 0, 1.0
    yield "furniture/container", -2192, 5896, g(-2192, 5896), 30, 1.0
    yield "furniture/trashbag", -2190, 5894, g(-2190, 5894), 0, 1.0
    yield "furniture/trashbag", -2193.5, 5894.5, g(-2193.5, 5894.5), 0, 1.0
    # bins / bench at the roadside shops south of the highway
    yield "furniture/bin_steel", -2035, 5807, g(-2035, 5807), 0, 1.0
    yield "furniture/bin_steel", -2016.5, 5854.5, g(-2016.5, 5854.5), 0, 1.0
    yield "furniture/bench", -2014, 5855, g(-2014, 5855), 270, 1.0
    # parked cars at the sheds and the warehouse
    yield "vehicles/ducato", -2040, 5906, g(-2040, 5906), 30, 1.0
    yield "vehicles/hatch", -2112, 5916, g(-2112, 5916), 250, 1.0
    yield "vehicles/logan", -2158, 5925, g(-2158, 5925), 85, 1.0
    yield "vehicles/saloon", -2103.5, 5933.5, g(-2103.5, 5933.5), 100, 1.0
    # lamps along Obelyavska shose, south side, 5 m off the carriageway
    for x, y in [(-2146.2, 5954.4), (-2123, 5936), (-2092, 5912), (-2060, 5887), (-2028, 5863)]:
        yield "lights/lamp_conc", x, y, g(x, y), 0, 1.0