"""c21_04 (south-west Lozenets): the Градина „Св. Мина“ paths between the James Bourchier
boulevard and Златен рог, the outdoor fitness corner, the Marinela hotel courtyard
(Japanese-garden east side) with its café terrace, and worn gravel paths to the front
doors of the Вискяр планина blocks. Sizes in metres, everything on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c21_04"
CB = sbox(2400.0, -800.0, 2600.0, -600.0)          # cell box x0 y0 x1 y1

# heights above the terrain: grass/yard drapes sit at .06, pavements at .13.
# New paths keep at least 2 cm clear of both.
PAV_DZ = 0.09       # park paths (paving) over grass
GRAV_DZ = 0.085     # courtyard / garden gravel over grass
PAVE_TOUCH = 0.15   # paved paths that meet an existing pavement

# Св. Мина: main path along the garden, spurs to the fitness corner and the playground
PARK_MAIN = [(2485, -668), (2510, -667), (2535, -667), (2560, -666), (2580, -664), (2600, -663)]
FIT_SPUR = [(2540, -667), (2546, -656), (2551, -649)]
PLAY_SPUR = [(2566, -666), (2570, -657), (2572, -651)]
# Marinela courtyard (Japanese-garden east side): gravel north of the café to the terrace,
# a spur to a resting nook with a bench south of it
GARDEN_MAIN = [(2400, -604), (2412, -603), (2428, -602), (2442, -604), (2450, -606)]
GARDEN_SPUR = [(2400, -630), (2412, -631), (2419, -632)]
# fitness machines on the pitch (w1471100748), facing the spur
FITNESS = [(2550.0, -643.0, 200), (2554.5, -646.0, 230)]
# café tables on the terrace paving (w1512987093); third element: parasol
TABLES = [(2452.0, -607.0, 1), (2457.0, -613.0, 0), (2461.5, -620.5, 1), (2467.0, -621.5, 0)]
UMBRELLA = ["#a8523f", "#b7b19f", "#5b7c8a", "#8a7a4a"]


def _paved(m, pts, width, dz, step=2.0):
    """Buffered line laid on the terrain, clipped to the cell box."""
    g = LineString(pts).buffer(width / 2, cap_style=2).intersection(CB)
    if g.is_empty:
        return
    m.drape("paving", g, dz, step)


def _gravel(m, pts, width):
    m.ribbon("gravel", pts, width, lambda xs, ys: ground(xs, ys) + GRAV_DZ)


def _terrace(m):
    """Café tables, parasols and planters on the paved terrace of the garden café."""
    r = rng(CELL, "terrace")
    for x, y, umb in TABLES:
        if R.in_lane(x, y, 0.5):
            continue
        z = ground(x, y) + 0.13
        m.tube("metal_dark", [(x, y, z), (x, y, z + 0.72)], 0.035, 6, "#4a4d4f")
        m.revolve("metal", [(0.05, 0.70), (0.36, 0.72), (0.36, 0.755), (0.05, 0.755)], (x, y, z), 10, "#6a6d6f")
        for a in (r.uniform(0, 180), r.uniform(0, 180) + 150):        # two stools
            sx, sy = x + 0.62 * math.cos(math.radians(a)), y + 0.62 * math.sin(math.radians(a))
            m.box("plastic", (sx, sy, z + 0.22), (0.34, 0.34, 0.44), a,
                  "#7a7d72" if r.random() < .5 else "#8a8378")
        if umb:
            m.tube("metal", [(x, y, z), (x, y, z + 2.45)], 0.03, 6, "#55585a")
            m.revolve("fabric", [(0.02, 2.75), (1.25, 2.35)], (x, y, z), 10, r.choice(UMBRELLA))
    for x, y in ((2450.0, -608.0), (2470.5, -609.0)):                  # planters at the ends
        z = ground(x, y) + 0.13
        m.box("concrete", (x, y, z + 0.25), (0.9, 0.9, 0.5), 20, "#9a958c")
        m.box("soil", (x, y, z + 0.52), (0.78, 0.78, 0.06), 20, "#5a4c3e")


def _courtyards(m):
    """Worn gravel paths from the pavement to the front doors of the small blocks."""
    S = surfaces(CELL)
    keep = ("yard", "grass", "bare")
    forbidden = [Polygon(a["ring"]) for a in D.in_cell("areas", CELL)
                 if a["kind"] in ("landuse=construction", "leisure=park", "leisure=garden",
                                  "amenity=school", "leisure=playground", "amenity=parking",
                                  "leisure=outdoor_seating")]
    roads = [(LineString(r["pts"]), (r.get("width") or 6.0) / 2) for r in D.in_cell("roads", CELL)
             if r.get("kind") in ("residential", "service")]
    blds = [(Polygon(b["ring"], b.get("holes") or ()), b["id"]) for b in D.in_cell("buildings", CELL)]

    def surface_ok(x, y):
        return any(v is not None and not v.is_empty and v.contains(Point(x, y))
                   for k, v in S.items() if k in keep)

    r = rng(CELL, "court")
    starts, n = [], 0
    for p, bid in blds:
        if n >= 6:
            break
        if p.area > 2600:
            continue
        q = p.representative_point()
        best, bd = None, 1e9
        for ln, hw in roads:
            d = p.exterior.distance(ln)
            if d < bd:
                best, bd = ln, d
        if best is None or bd < 4 or bd > 28:
            continue
        a = best.interpolate(best.project(q))
        dx, dy = q.x - a.x, q.y - a.y
        d = math.hypot(dx, dy) or 1.0
        dx, dy = dx / d, dy / d
        start = (a.x + dx * (min(bd, 26) * .35 + 2.2), a.y + dy * (min(bd, 26) * .35 + 2.2))
        end = p.exterior.interpolate(p.exterior.project(Point(start)))
        if not (CB.buffer(-1).contains(Point(start)) and CB.buffer(-1).contains(Point(end))):
            continue
        de = math.hypot(end.x - start[0], end.y - start[1])
        if de < 4 or de > 26:
            continue
        bad = False
        for t in (.25, .5, .75):
            x = start[0] + (end.x - start[0]) * t
            y = start[1] + (end.y - start[1]) * t
            if R.in_lane(x, y, 0.8) or not surface_ok(x, y):
                bad = True
                break
            for other, oid in blds:
                if oid != bid and other.distance(Point(x, y)) < 1.0:
                    bad = True
                    break
            if bad:
                break
            for f in forbidden:
                if f.distance(Point(x, y)) < 0.5:
                    bad = True
                    break
            if bad:
                break
        if bad:
            continue
        if any(math.hypot(sx - start[0], sy - start[1]) < 9 for sx, sy in starts):
            continue
        starts.append(start)
        bend = r.uniform(-2.0, 2.0)
        mid = ((start[0] + end.x) / 2 - dy * bend, (start[1] + end.y) / 2 + dx * bend)
        m.ribbon("gravel", [start, mid, (end.x, end.y)], r.uniform(1.3, 1.7),
                 lambda xs, ys: ground(xs, ys) + GRAV_DZ)
        n += 1


def build(cell, m, lod):
    step = 2 if lod == 0 else 6
    _paved(m, PARK_MAIN, 2.2, PAV_DZ, step)
    _paved(m, FIT_SPUR, 1.4, PAV_DZ, step)
    _paved(m, PLAY_SPUR, 1.4, PAV_DZ, step)
    _gravel(m, GARDEN_MAIN, 1.6)
    _gravel(m, GARDEN_SPUR, 1.3)
    if lod:
        return
    _terrace(m)
    _courtyards(m)


def place(cell):
    for x, y, rot in FITNESS:
        yield "furniture/fitness", x, y, ground(x, y) + 0.06, rot, 1.0
    yield "furniture/bench", 2410.0, -634.0, ground(2410, -634) + 0.06, 90, 1.0
    yield "furniture/bin_steel", 2459.5, -615.0, ground(2459.5, -615) + 0.13, 30, 1.0
