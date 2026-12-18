"""c39_-1 - zh. k. Mladost 1, blocks 97-99 (Darvenitsa north): the courtyards between the slabs.

What the generic modules leave empty here, and this file adds:
  - worn desire-lines (soil / gravel) from every staircase door to the nearest pavement,
    clipped where a road or another building stands in the way;
  - a concrete apron under every mapped entrance;
  - the playground the data marks with a point (sand bed, kerb, worn patches) - the
    equipment itself is placed as props below;
  - seats, bins and bike racks by the doors and around the playground.

Heights: grass 0.06, yard apron 0.08, pavement 0.13 above terrain. Paths here sit at
0.10 so they read over the grass and stop 3 cm under the pavement edge (no z-fighting).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c39_-1"
PATH_DZ = 0.10           # worn paths over grass / yard
PAD_DZ = 0.10            # concrete apron under a door
SAND_DZ = 0.09           # playground bed over the grass
PATH_W = 2.0             # desire-line width
GRAVEL_TINTS = ("#dcd8d0", "#c8c4bc", "#b8b4ac")
SOIL_TINTS = ("#cfc8bc", "#c2bbae")
SAND_TINTS = ("#e4e7e6", "#dae0df", "#d1d8d7")
CONCRETE = "#a09c94"
PLAY = (6039.35, -1721.77)          # D.points playground
PLAY_ANG = math.radians(37.7)       # along the slab blocks (SW-NE)
PLAY_RX, PLAY_RY = 8.0, 5.5


def _geoms(cell):
    """Paved areas to connect to; hard areas and buildings to avoid."""
    sf = surfaces(cell)
    got = lambda k: sf.get(k)
    pave = unary_union([q for q in map(got, ("pavement", "path_paved", "path_unpaved", "steps"))
                        if q is not None and not q.is_empty])
    hard = unary_union([q for q in map(got, ("carriageway", "tram_bed", "water", "cut"))
                        if q is not None and not q.is_empty])
    near = cell_box(cell).buffer(30)
    bld = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)])
    return pave, hard, bld


def _cls(x, y, sf):
    """Surface class at a point (None if nothing covers it)."""
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _doors(cell):
    """(building id, wall point x y, outward normal, wall direction) for every mapped entrance."""
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]
        for en in b.get("entrances") or []:
            i = en.get("edge")
            if i is None or i >= len(ring): continue
            p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
            d = q - p; L = float(np.hypot(*d))
            if L < 1e-6: continue
            d /= L
            t = min(max((en.get("at") or L / 2) / L, 0.05), 0.95)
            c = p + d * L * t
            n = np.array([d[1], -d[0]])            # CCW ring: this points out
            out.append((b["id"], float(c[0]), float(c[1]), float(n[0]), float(n[1]), float(d[0]), float(d[1])))
    return out


def _play_ring(cx, cy, rx, ry, ang, n=24):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
             cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
            for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]


def build(cell, m, lod):
    sf = surfaces(cell)
    pave, hard, bld = _geoms(cell)
    r = rng(cell, "paths")

    # ---- desire-lines: every door to the nearest pavement ----------------------
    for bid, x, y, nx, ny, dx, dy in _doors(cell):
        door = Point(x + nx * 1.2, y + ny * 1.2)
        if pave.is_empty: break
        q = nearest_points(door, pave)[1]
        dist = door.distance(q)
        if not (5.0 < dist < 80.0): continue
        rr = rng(bid, "path", round(x, 1), round(y, 1))
        mat = "gravel" if rr.random() < 0.6 else "soil"
        tint = rr.choice(GRAVEL_TINTS if mat == "gravel" else SOIL_TINTS)
        # a slight bend in the middle: real desire-lines are never ruled straight
        mx, my = (door.x + q.x) / 2, (door.y + q.y) / 2
        bend = rr.uniform(-1.6, 1.6)
        mid = Point(mx - ny * bend, my + nx * bend)
        line = LineString([(door.x, door.y), (mid.x, mid.y), (q.x, q.y)])
        poly = line.buffer(PATH_W / 2, cap_style=1, join_style=1)
        poly = poly.difference(hard).difference(bld.buffer(0.4)).intersection(cell_box(cell).buffer(1.0))
        for part in shapely.get_parts(poly):
            if part.geom_type != "Polygon" or part.area < 1.2: continue
            m.drape(mat, part, PATH_DZ, 4, tint)

    # ---- concrete apron under every door ---------------------------------------
    cb = cell_box(cell).buffer(1.0)
    for bid, x, y, nx, ny, dx, dy in _doors(cell):
        pts = [(x - dx * 1.6, y - dy * 1.6), (x + dx * 1.6, y + dy * 1.6),
               (x + dx * 1.6 + nx * 2.0, y + dy * 1.6 + ny * 2.0), (x - dx * 1.6 + nx * 2.0, y - dy * 1.6 + ny * 2.0)]
        poly = Polygon(pts).intersection(cb)
        if poly.is_empty or hard.intersects(poly.centroid): continue
        for part in shapely.get_parts(poly):
            if part.geom_type == "Polygon" and part.area > 0.5:
                m.polygon("concrete", list(part.exterior.coords)[:-1],
                          z=lambda xs, ys: ground(xs, ys) + PAD_DZ, color=CONCRETE)

    # ---- the playground the data marks ------------------------------------------
    if not hard.contains(Point(*PLAY)):
        cx, cy = PLAY
        bed = Polygon(_play_ring(cx, cy, PLAY_RX, PLAY_RY, PLAY_ANG))
        bed = bed.difference(hard).difference(bld.buffer(0.3))
        rr = rng(cell, "play")
        m.drape("sand", bed, SAND_DZ, 4, rr.choice(SAND_TINTS))
        biggest = max(shapely.get_parts(bed), key=lambda g: g.area) if bed.geom_type != "Polygon" else bed
        if lod == 0 and biggest.geom_type == "Polygon":
            m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .16), (-.06, .16)], list(biggest.exterior.coords),
                    closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
            # worn sand where the kids run, a shade cooler
            for k, (ox, oy, s) in enumerate(((-2.0, 0.5, 4.5), (2.5, -1.0, 3.5))):
                p = Polygon(_play_ring(cx + ox, cy + oy, s, s * .7, PLAY_ANG, 14)).intersection(bed)
                if p.area > 6: m.drape("sand", p, SAND_DZ + .025, 6, SAND_TINTS[(k + 1) % 3])
        # a short worn track from the bed to the nearest pavement
        if not pave.is_empty:
            edge = nearest_points(Point(cx, cy), pave)[1]
            q = nearest_points(bed.representative_point(), pave)[1]
            if 4.0 < bed.representative_point().distance(pave) < 60.0:
                line = LineString([(q.x, q.y), (edge.x, edge.y)])
                poly = line.buffer(0.9).difference(hard).difference(bld.buffer(0.4))
                for part in shapely.get_parts(poly):
                    if part.geom_type == "Polygon" and part.area > 1.0:
                        m.drape("soil", part, PATH_DZ, 4, "#c8c4bc")


def place(cell):
    """Seats, bins, bike racks and the playground set."""
    sf = surfaces(cell)
    pave, hard, bld = _geoms(cell)
    box = cell_box(cell)
    out = []

    def zAt(x, y):
        c = _cls(x, y, sf)
        return float(ground(x, y)) + (0.13 if c in ("pavement", "path_paved", "steps", "cycleway") else 0.06)

    def ok(x, y):
        return (box.buffer(-2).contains(Point(x, y)) and not RO.in_lane(x, y)
                and not shapely.contains(bld, Point(x, y)))

    def put(name, x, y, rot, scale=1.0):
        if not ok(x, y): return
        out.append((name, round(float(x), 2), round(float(y), 2), round(zAt(x, y), 2), round(float(rot), 1), scale))

    ca, sa = math.cos(PLAY_ANG), math.sin(PLAY_ANG)
    def play_pt(u, v):
        return PLAY[0] + u * ca - v * sa, PLAY[1] + u * sa + v * ca

    # ---- playground set (the data marks one; the furniture module only fills
    #      mapped playground areas, so this one would otherwise stay empty) ------
    x, y = play_pt(-3.2, 0.6); put("furniture/swing", x, y, math.degrees(PLAY_ANG) + 90)
    x, y = play_pt(3.0, -0.8); put("furniture/slide", x, y, math.degrees(PLAY_ANG) + 180)
    x, y = play_pt(0.4, 2.6); put("furniture/climbing_frame", x, y, math.degrees(PLAY_ANG))
    x, y = play_pt(-0.6, -2.8); put("furniture/spring_rider", x, y, math.degrees(PLAY_ANG) + 90)
    for u, v in ((-6.0, -2.2), (1.5, 4.0)):                       # parents' seats at the edge
        x, y = play_pt(u, v)
        put("furniture/bench", x, y, math.degrees(math.atan2(PLAY[1] - y, PLAY[0] - x)))
    put("furniture/bin_steel", *play_pt(-5.2, -3.4), math.degrees(PLAY_ANG))

    # ---- seats and bins by the doors -------------------------------------------
    doors = _doors(cell)
    by = {}
    for d in doors: by.setdefault(d[0], []).append(d)
    for bid, lst in by.items():
        rr = rng(cell, "seats", bid)
        # two doors get a bench each, set back along the wall so no parked car lands on it
        picks = rr.sample(range(len(lst)), min(2, len(lst)))
        for i in picks:
            _, x, y, nx, ny, dx, dy = lst[i]
            side = rr.choice((-1, 1))
            bx, byy = x + dx * side * 5.5 + nx * 3.2, y + dy * side * 5.5 + ny * 3.2
            put("furniture/bench", bx, byy, math.degrees(math.atan2(y - byy, x - bx)) + 180)
            put("furniture/bin_steel", bx + dx * 1.6, byy + dy * 1.6, 0)
        # a bike rack by the middle door of the long slabs
        if bid.startswith("w1661123") and len(lst) > 3:
            _, x, y, nx, ny, dx, dy = lst[len(lst) // 2]
            put("furniture/bike_rack", x + nx * 2.6 + dx * 3.0, y + ny * 2.6 + dy * 3.0,
                math.degrees(math.atan2(dy, dx)))

    # ---- the school gate: racks and seats --------------------------------------
    for bid, x, y, nx, ny, dx, dy in doors:
        if bid != "w166112188": continue
        put("furniture/bike_rack", x + nx * 3.0 + dx * 4.0, y + ny * 3.0 + dy * 4.0, math.degrees(math.atan2(dy, dx)))
        put("furniture/bike_rack", x + nx * 3.0 - dx * 4.0, y + ny * 3.0 - dy * 4.0, math.degrees(math.atan2(dy, dx)))
        for s in (-1, 1):
            bx, byy = x + dx * s * 7.0 + nx * 2.4, y + dy * s * 7.0 + ny * 2.4
            put("furniture/bench_iron", bx, byy, math.degrees(math.atan2(y - byy, x - bx)) + 180)

    # ---- one more bin beside the mapped container group -------------------------
    for p in D.points.get("waste_disposal", []):
        if p["cell"] == cell:
            put("furniture/bin_steel", p["x"] + 2.2, p["y"] + 1.4, 0)
    return out