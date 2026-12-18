"""c55_-16: ж.к. Горубляне estate, middle part. Small 2-3 storey blocks (бл. 18-27) with
wide grass courts, the two panel blocks (бл. 43/44) to the north, warehouses and the
garage row to the west. Gravel footpaths from the doors to the pavement, clipped hedges
in front of some blocks, benches / bins / bike racks by the entrances, extra bench and
bin at the two bus stops, waste containers by the warehouses, a few courtyard trees.
All geometry inside the cell box, nothing in the traffic lanes."""
import math
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

SMALL_KINDS = ("apartments", "residential", "yes")
UNPAVE = "#d9d3c4"          # light gravel tint, matches ground/paths


def _small(cell):
    return [b for b in D.buildings if b["cell"] == cell and b["area"] <= 400
            and b["levels"] <= 3 and b["kind"] in SMALL_KINDS]


def _door(b):
    """Door position (x, y) and outward unit normal of the main edge, like arch/fallback."""
    e = b.main_edge(); ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    nx, ny = e["normal"]; L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    return mx, my, nx, ny, tx, ty, L


def _z(x, y, pave):
    return ground(x, y) + (0.13 if pave.contains(Point(x, y)) else 0.06)


def build(cell, m, lod):
    if lod: return                                    # cell details are close-up only
    bx = cell_box(cell)
    sf = surfaces(cell)
    pick = lambda *ks: unary_union([sf[k] for k in ks if k in sf]) if any(k in sf for k in ks) else None
    pave = pick("pavement", "path_paved")
    road = pick("carriageway")
    others = [b.poly() for b in D.buildings if b["cell"] == cell]
    for b in _small(cell):
        r = rng(b.id, "cell")
        mx, my, nx, ny, tx, ty, L = _door(b)
        # --- gravel path from the door out to the pavement (stops at the carriageway)
        pts = [(mx + nx * .9, my + ny * .9)]
        for s in range(2, 30):                        # 0.7 m steps, max ~20 m
            x, y = mx + nx * (.9 + .7 * s), my + ny * (.9 + .7 * s)
            pt = Point(x, y)
            if not bx.contains(pt) or any(o.contains(pt) for o in others): break
            if pave and pave.contains(pt): pts.append((x, y)); break
            if road and road.contains(pt): break
            pts.append((x, y))
        if len(pts) >= 5:
            g = LineString(pts).buffer(.65, cap_style=2, join_style=2).intersection(bx)
            if not g.is_empty: m.drape("gravel", g, .04, 2.0, UNPAVE)
        # --- clipped hedge across the front, gap at the door
        if r.random() < .55:
            off = 3.4
            hx, hy = mx + nx * off, my + ny * off
            if not (road and road.contains(Point(hx, hy))) and not (pave and pave.contains(Point(hx, hy))) \
               and bx.contains(Point(hx, hy)):
                for sgn in (1, -1):
                    a = (mx + tx * sgn * 1.6 + nx * off, my + ty * sgn * 1.6 + ny * off)
                    e = (mx + tx * sgn * (L / 2 - 1.2) + nx * off, my + ty * sgn * (L / 2 - 1.2) + ny * off)
                    if not bx.contains(Point(*e)) or any(o.contains(Point(*a)) or o.contains(Point(*e)) for o in others): continue
                    mid = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
                    kit.hedge(m, [a, mid, e], [ground(*p) + .06 for p in (a, mid, e)], 1.1, 0, rng(b.id, "hedge"), half=.42)


def place(cell):
    bx = cell_box(cell)
    sf = surfaces(cell)
    pick = lambda *ks: unary_union([sf[k] for k in ks if k in sf]) if any(k in sf for k in ks) else None
    pave = pick("pavement", "path_paved")
    road = pick("carriageway")
    others = [b.poly() for b in D.buildings if b["cell"] == cell]
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    NOM = {"maple": 12.7, "lime": 16.2, "fruit": 5.5, "ash_b": 13.0}
    for b in _small(cell):
        r = rng(b.id, "props")
        mx, my, nx, ny, tx, ty, L = _door(b)
        rot = math.degrees(math.atan2(ny, nx))
        free = lambda x, y, gap=.8: (bx.contains(Point(x, y)) and not R.in_lane(x, y, gap)
                                     and not any(o.buffer(.5).contains(Point(x, y)) for o in others))
        # bench and bin beside the door, bike rack a little along the wall
        for lat, kind in ((2.2, "bench"), (-2.6, "bin_steel"), (4.5, "bike_rack")):
            if r.random() > (.7 if kind == "bench" else .5): continue
            x, y = mx + nx * 2.2 + tx * lat, my + ny * 2.2 + ty * lat
            if not free(x, y): continue
            yield "furniture/" + kind, x, y, _z(x, y, pave), rot + (90 if kind == "bike_rack" else 0), 1.0
        # one extra courtyard tree where none is mapped
        if r.random() < .5:
            for _ in range(6):
                lat = r.uniform(-8, 8); dist = r.uniform(4, 9)
                x, y = mx + nx * dist + tx * lat, my + ny * dist + ty * lat
                if not free(x, y, 1.2) or (road and road.contains(Point(x, y))): continue
                if any(math.hypot(x - u, y - v) < 7.5 for u, v in trees): continue
                n = r.choice(["maple", "ash_b", "fruit", "lime"])
                h = r.uniform(6.5, 10.5) if n != "fruit" else r.uniform(4.0, 5.5)
                yield "trees/" + n, x, y, ground(x, y) + .06, r.uniform(0, 360), h / NOM[n]
                break
    # bench and bin beside each bus stop (бл. 43)
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        a = math.radians(p.get("road_dir", 0) + 90)
        for da, kind in ((2.0, "bench"), (-2.0, "bin_steel")):
            x, y = p["x"] + math.cos(a) * da, p["y"] + math.sin(a) * da
            if bx.contains(Point(x, y)) and not R.in_lane(x, y, .8) and not any(o.buffer(.5).contains(Point(x, y)) for o in others):
                yield "furniture/" + kind, x, y, _z(x, y, pave), math.degrees(a) + 180, 1.0
    # waste containers by the warehouses and the garage row
    for x, y, rot in ((9236, -4780, 200), (9257, -4762, 160), (9249, -4732, 115)):
        if bx.contains(Point(x, y)) and not R.in_lane(x, y, 1.0) and not any(o.buffer(.6).contains(Point(x, y)) for o in others):
            yield "furniture/container_green", x, y, ground(x, y) + .06, rot, 1.0