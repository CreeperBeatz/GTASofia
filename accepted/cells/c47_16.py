"""c47_16 — the old village that Hristo Botev swallowed: one-storey lime-wash houses
with tile and sheet-metal roofs, yards behind low fences, unpaved lanes (526-та,
Единение) and the asphalt of Mimi Balkanska along the south.

What the shared modules leave empty here is the yard life: worn dirt paths from the
lane gate to the front door, clothes lines, tilled beds and shrubs, wood piles,
low wire/wood fences on the road side of the yards (barriers only fences the
pavement side), gravel drives to the sheds and garages, fruit trees and spruces
in the gardens, and a bench at the 507-ма bus stop. Everything stands on the real
surfaces: never in a lane, never inside a building, heights from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, kit
from ks.build import arch_of

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
       "bare": .06, "flowerbed": .06, "wood": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]      # faded village paint
_WIRE = "#7d8388"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, bare ground, minus the roads)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _long_edge(poly):
    """the longest side of the minimum rotated rectangle: (mx, my, angle_rad, length)"""
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _seg(free, x0, y0, x1, y1):
    """the segment if every point on it (sampled every 0.6 m) may stand on free ground,
    else a shorter centred piece, else None"""
    L = math.hypot(x1 - x0, y1 - y0)
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):                                  # a few pieces of laundry
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):                                                # log ends on the front
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r):
    """one tilled bed: ridges of soil, the shrubs on it come as props from place()"""
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):                                  # low rows of sprouts
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.4, p.y - .5, p.x + 1.4, p.y + .5))
        if q.is_empty: continue
        pt = q.representative_point()
        m.box("grass", (pt.x, pt.y, ground(pt.x, pt.y) + .16), (2.2, .35, .14), rot=r.uniform(0, 180), color="#7d9464")


def _wire_fence(m, x0, y0, x1, y1, r):
    """low village fence: wood posts every 2.5 m, two bars of wire or one plank rail"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.0
    n = max(2, round(L / 2.5))
    plank = r.random() < .4
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .08, r.choice(_FENCE))
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    if plank:
        for vv in (h - .12, h * .5):
            m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .04, .12), rot=a, color=r.choice(_FENCE))
    else:
        for vv in (h - .1, h * .62, h * .3):
            m.tube("metal_dark", [[x0, y0, zm + vv], [x1, y1, zm + vv]], .012, 4, _WIRE)


def _path(m, line, r):
    """worn dirt path: a stripped of soil/gravel where people really walk"""
    g = line.buffer(.55, cap_style=2).intersection(_FREE[0])
    if g.is_empty or g.area < 6: return
    mat = "gravel" if r.random() < .45 else "soil"
    for q in _polys(g):
        if q.area > 5: m.drape(mat, q, .10, 1.6, "#e6e0d2" if mat == "gravel" else "#ddd6c8")


_FREE = None


def build(cell, m, lod):
    if lod > 0: return
    global _FREE
    sf, free = _site(cell)
    _FREE = (free,)
    roads = [LineString(r["pts"]).buffer(r.get("width", 6) / 2, cap_style=2)
             for r in D.in_cell("roads", cell) if r["kind"] in ("residential", "service", "unclassified") and len(r["pts"]) > 1]
    roadg = shapely.union_all(roads) if roads else Point(1e7, 1e7)
    shapely.prepare(roadg)

    for b in D.in_cell("buildings", cell):
        a = arch_of(b)
        if a == "utility":                                          # shed or garage: gravel drive to it
            g = LineString([b.centre, nearest_points(Point(*b.centre), roadg)[1]]).buffer(1.5, cap_style=2).intersection(free)
            if not g.is_empty:
                for q in _polys(g):
                    if q.area > 8: m.drape("gravel", q, .10, 2.0, "#dcd6c8")
            continue
        if a != "house": continue
        zone = b.poly().buffer(9).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()

        # ---- worn path: from the lane side to the front door (or the middle of the house side)
        ed = b.get("entrances") or []
        if ed:
            e0 = ed[0]; ring = b.ring
            i = e0["edge"] % len(ring)
            door = Point(ring[i])
        else:
            door = Point(b.centre)
        near = nearest_points(door, roadg)[1]
        if near is not None and math.dist((door.x, door.y), (near.x, near.y)) > 4:
            L0 = math.dist((near.x, near.y), (door.x, door.y))
            ux, uy = (door.x - near.x) / L0, (door.y - near.y) / L0
            st = None
            for t in [i * .03 for i in range(34)]:                       # first step of free ground behind the lane
                px, py = near.x + ux * L0 * t, near.y + uy * L0 * t
                if free.contains(Point(px, py)):
                    st = (px, py); break
            if st:
                en = (door.x - ux * .9, door.y - uy * .9)                # stop in front of the door
                s = _seg(free, st[0], st[1], en[0], en[1])
                if s: _path(m, LineString([s[:2], s[2:]]), r)

        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .5 and L > 7:                               # clothes line across the yard
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .42:                                        # tilled bed
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .4:                                         # wood pile by the house side
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .35:                                        # low fence on the road side of the yard
            # the longest yard edge that faces the road and is not already fenced by barriers
            bds = yard.boundary
            cands = []
            for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
                if bl.geom_type != "LineString" or bl.length < 4: continue
                mid = bl.interpolate(.5)
                if shapely.distance(mid, roadg) < 6 and shapely.distance(mid, (sf.get("pavement") or shapely.Polygon()).buffer(1.2)) > 1.5:
                    cands.append(bl)
            if cands:
                bl = max(cands, key=lambda g: g.length)
                p, q = bl.coords[0], bl.coords[-1]
                s = _seg(free, p[0], p[1], q[0], q[1])
                if s: _wire_fence(m, *s, r)


def place(cell):
    sf, free = _site(cell)
    out = []
    r_cell = rng(cell, "garden")
    for b in D.in_cell("buildings", cell):
        if arch_of(b) != "house": continue
        r = rng(b.id, "plant")
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        # a fruit tree or a spruce somewhere in the garden, away from the house and the lane
        for _ in range(4):
            p = yard.representative_point()
            q = yard.intersection(sbox(p.x - 2.5, p.y - 2.5, p.x + 2.5, p.y + 2.5))
            if q.is_empty: continue
            pt = q.representative_point()
            if not free.contains(pt): continue
            if _cls(sf, pt.x, pt.y) not in ("yard", "grass", "bare"): continue
            if r.random() < .55:
                out.append(("trees/fruit", pt.x, pt.y, ground(pt.x, pt.y) + .06, r.uniform(0, 360), r.uniform(.8, 1.25)))
            else:
                out.append(("trees/" + r.choice(["thuja", "spruce_b", "shrub"]), pt.x, pt.y, ground(pt.x, pt.y) + .06, r.uniform(0, 360), r.uniform(.7, 1.1)))
            break
        if r.random() < .45:                                          # a couple of shrubs by the beds
            cx, cy = yard.centroid.x, yard.centroid.y
            for _ in range(2):
                for _ in range(4):
                    px, py = cx + r.uniform(-4.5, 4.5), cy + r.uniform(-3.5, 3.5)
                    if free.contains(Point(px, py)) and _cls(sf, px, py) in ("yard", "grass", "bare"):
                        out.append(("trees/shrub", px, py, ground(px, py) + .06, r.uniform(0, 360), r.uniform(.45, .7)))
                        break
        if r.random() < .3:                                         # a shrub hedge along one yard edge
            bl = max((bl for bl in (yard.boundary.geoms if yard.boundary.geom_type == "MultiLineString" else [yard.boundary])
                      if getattr(bl, "geom_type", "") == "LineString"), key=lambda g: g.length, default=None)
            if bl is not None and bl.length > 6:
                for t in (.3, .55, .8):
                    p = bl.interpolate(t)
                    vx, vy = b.centre[0] - p.x, b.centre[1] - p.y
                    nl = math.hypot(vx, vy) or 1.0
                    p2 = Point(p.x + vx / nl * 1.2, p.y + vy / nl * 1.2)
                    if free.contains(p2):
                        out.append(("trees/shrub", p2.x, p2.y, ground(p2.x, p2.y) + .06, r.uniform(0, 360), r.uniform(.6, .9)))
    # bench at the 507-ма bus stop, on the pavement facing the road
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        ang = math.radians(p.get("road_dir") or 0)
        px, py = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
        for side in (1, -1):
            for off in (1.6, 2.2, 2.8, 3.4):
                xx, yy = x + px * off * side, y + py * off * side
                if _cls(sf, xx, yy) in ("pavement", "path_paved"):
                    out.append(("furniture/bench", xx, yy, ground(xx, yy) + .13, math.degrees(ang) + 90, 1.0))
                    break
            else:
                continue
            break
    return out
