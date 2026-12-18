"""c58_-21 Gorublyane South: villa streets (Ален мак, Боте Бърборков, Лазар Плачков,
Хан Аспарух) of self-built 1-3 floor houses with gardens, a few 3-4 floor apartment
blocks, garages behind and a kindergarten at the west edge.

What the generic modules leave empty here, this file fills (lod 0 only, lod 1 = nothing):
worn dirt paths from every front door to the pavement, flower beds with shrubs at the
facade, clothes lines in the side yards, gravel aprons in front of the garages, the
public garden strip west of Лазар Плачков with a path, benches, picnic tables and a
small playground, waste containers at the kerb and a couple of cars in the garage
courts. Heights always from ground(x, y)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0,
       "carriageway": 0.0, "building": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# the garden strip west of Лазар Плачков and the little park inside it (cell slice)
# starts on the west pavement (x 9826..9828) so it reads as connected to the street
GARDEN_PATH = [(9827.5, -5660.0), (9822.0, -5661.5), (9816.0, -5658.0), (9813.0, -5653.0)]
GARDEN_PATH2 = [(9827.0, -5661.0), (9825.0, -5670.0), (9826.0, -5680.0), (9820.0, -5688.0), (9822.0, -5698.0)]
BENCH_PAD = (9824.0, -5663.5)                                       # paving pad under the lone bench
PLAY = (9813.0, -5653.0)

BENCHES = [(9824.0, -5663.5, 0.0), (9820.5, -5687.0, 90.0), (9835.0, -5738.0, 0.0)]
PICNICS = [(9826.0, -5680.0, 20.0), (9822.5, -5696.5, 110.0)]
CONTAINERS = [(9892.0, -5694.0), (9886.5, -5649.5)]
CARS = [(9881.0, -5689.5), (9877.0, -5622.0), (9832.0, -5601.0)]


def _ctx(cell):
    """surfaces, building mask, z helper: everything the details need to stand safely"""
    S = surfaces(cell)
    blds = [b.poly().buffer(-.3) for b in D.in_cell("buildings", cell)]

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = S.get(k)
            if g is not None and g.covers(pt): return k
        for k, g in S.items():
            if k not in _BLOCK and g is not None and g.covers(pt): return k
        return None

    def z(x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c if c is not None else cls(x, y), .06)

    def free(x, y, gap=.3):
        """not in a traffic lane, not inside a building"""
        if R.in_lane(x, y, gap): return False
        pt = Point(x, y)
        return not any(shapely.covers(b, pt) for b in blds)

    return S, cls, z, free


def _door(b):
    """(point, outward normal) of the front door the house archetype cuts, or None"""
    ed = b.get("entrances") or []
    door = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    e = next((e for e in b["edges"] if e["i"] == door), None)
    if e is None or e["party"] > .5 or e["len"] < 6: return None
    ring = b["ring"]; L = e["len"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (b["area"] - 160) / 120)))))
    if n < 3: return None                                     # no door on this wall
    s = L / n; du = (n // 2) * s + (s - 1.0) / 2
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return (p[0] + dx * du, p[1] + dy * du), tuple(e["normal"])


def _path(m, pts, width, dz, mat="soil", step=2.0):
    m.drape(mat, LineString(pts).buffer(width, cap_style=2, join_style=1), dz, step)


def build(cell, m, lod):
    if lod: return                                              # lod 1: the props carry it
    S, cls, z, free = _ctx(cell)
    bx0, by0, bx1, by1 = D.cells[cell]["bounds"]

    # ---- worn paths: front door -> pavement, and the side paths of the garden
    r = rng(cell, "paths")
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes"): continue
        d = _door(b)
        if not d: continue
        (px, py), (nx, ny) = d
        if e_party(b) > .5: continue
        ex, ey = -ny, nx                                       # along the facade
        pts = [(px + nx * .5, py + ny * .5)]
        t = 1.0
        while t < 26:                                          # stop just before the lane, and at the cell edge
            x, y = px + nx * t, py + ny * t
            if R.in_lane(x, y, .1): break
            if not (bx0 + 1.5 <= x <= bx1 - 1.5 and by0 + 1.5 <= y <= by1 - 1.5): break
            pts.append((x, y)); t += 1.0
        if len(pts) < 3: continue
        _path(m, pts, .42, .02)
        # a flower bed on one side of the door, only where there is room and no lane
        if r.random() < .72:
            lat = 1 if r.random() < .5 else -1
            u0, u1 = lat * 1.3, lat * (1.3 + 3.5 + r.random() * 2.5)
            bed = [(px + nx * 1.5 + ex * u0, py + ny * 1.5 + ey * u0),
                   (px + nx * 1.5 + ex * u1, py + ny * 1.5 + ey * u1),
                   (px + nx * 2.7 + ex * u1, py + ny * 2.7 + ey * u1),
                   (px + nx * 2.7 + ex * u0, py + ny * 2.7 + ey * u0)]
            cx, cy = sum(v[0] for v in bed) / 4, sum(v[1] for v in bed) / 4
            if free(cx, cy, .2) and all(bx0 + .2 <= vx <= bx1 - .2 and by0 + .2 <= vy <= by1 - .2 for vx, vy in bed):
                m.drape("soil", Polygon(bed), .05, 2.0)

    # ---- gravel aprons in front of the garages
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "garage": continue
        e = b.main_edge()
        if not e: continue
        ring = b["ring"]; L = e["len"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]; ex, ey = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        a = [(p[0] + ex * .8 + nx * .3, p[1] + ey * .8 + ny * .3),
             (p[0] + ex * (L - .8) + nx * .3, p[1] + ey * (L - .8) + ny * .3),
             (p[0] + ex * (L - .8) + nx * 4.2, p[1] + ey * (L - .8) + ny * 4.2),
             (p[0] + ex * .8 + nx * 4.2, p[1] + ey * .8 + ny * 4.2)]
        m.drape("gravel", Polygon(a), .0, 2.0)

    # ---- the garden west of Лазар Плачков: path, sand under the playground
    m.drape("paving_slab", LineString(GARDEN_PATH).buffer(1.1, cap_style=2, join_style=1), .10, 2.0, color="#bcb8b0")
    m.drape("paving_slab", Point(BENCH_PAD).buffer(1.9, resolution=12), .12, 2.0, color="#bcb8b0")
    _path(m, GARDEN_PATH2, .6, .02, "soil")
    x, y = PLAY
    ring = [(x + 5.0 * math.cos(a), y + 4.0 * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]]
    m.drape("sand", Polygon(ring), .03, 2.0)

    # ---- clothes lines in the side yards of a few houses
    r2 = rng(cell, "lines")
    n = 0
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes") or n >= 6: continue
        side = [e for e in b["edges"] if not e.get("road") and e["party"] < .5 and e["len"] >= 7]
        if not side or r2.random() < .5: continue
        e = max(side, key=lambda e: e["len"])
        ring = b["ring"]; L = e["len"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]; ex, ey = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        a0 = (p[0] + ex * L * .25 + nx * 3.0, p[1] + ey * L * .25 + ny * 3.0)
        a1 = (p[0] + ex * L * .75 + nx * 3.0, p[1] + ey * L * .75 + ny * 3.0)
        if not (free(*a0, .4) and free(*a1, .4)): continue
        za, zb = ground(*a0), ground(*a1)
        m.tube("metal", [(a0[0], a0[1], za), (a0[0], a0[1], za + 1.5)], .045, 4, "#8d8a84")
        m.tube("metal", [(a1[0], a1[1], zb), (a1[0], a1[1], zb + 1.5)], .045, 4, "#8d8a84")
        m.tube("metal_dark", [(a0[0], a0[1], za + 1.42), (a1[0], a1[1], zb + 1.42)], .012, 4, "#4c4a46")
        n += 1


def e_party(b):
    ed = b.get("entrances") or []
    door = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    e = next((e for e in b["edges"] if e["i"] == door), None)
    return e["party"] if e else 0.0


def place(cell):
    S, cls, z, free = _ctx(cell)
    r = rng(cell, "props")

    # ---- benches, picnic tables, bin and post box by the kindergarten and the garden
    for x, y, rot in BENCHES:
        zb = z(x, y)
        if (x, y) == BENCH_PAD: zb = float(ground(x, y)) + .12       # stands on its paving pad
        if free(x, y): yield "furniture/bench", x, y, zb, rot, 1.0
    for x, y, rot in PICNICS:
        if free(x, y): yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
    for x, y in CONTAINERS:
        if free(x, y, .5):
            ang = r.uniform(0, 180)
            yield "furniture/container", x, y, z(x, y), ang, 1.0
            yield "furniture/container_green", x + 1.7 * math.cos(math.radians(ang + 90)), y + 1.7 * math.sin(math.radians(ang + 90)), z(x, y), ang, 1.0
            for i in range(2):
                bx, by = x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5)
                if free(bx, by): yield "furniture/trashbag", bx, by, z(bx, by), r.uniform(0, 360), r.uniform(.8, 1.1)
    yield "furniture/bin_steel", 9836.0, -5734.0, z(9836.0, -5734.0), 30, 1.0
    yield "furniture/postbox", 9836.5, -5741.0, z(9836.5, -5741.0), 90, 1.0

    # ---- a small playground in the garden
    for name, dx, dy, rot in (("furniture/slide", 0.0, 1.5, 90), ("furniture/swing", -2.5, -1.0, 0), ("furniture/climbing_frame", 2.5, -1.5, 90)):
        x, y = PLAY[0] + dx, PLAY[1] + dy
        if free(x, y, .5): yield name, x, y, z(x, y), rot, 1.0
    for i in range(2):                                          # bollards at the garden path entrance
        x, y = 9827.5, -5659.5 + i * 2.0
        if free(x, y): yield "furniture/bollard", x, y, z(x, y), 0, 1.0

    # ---- shrubs in the flower beds along the facade (positions recomputed here)
    r3 = rng(cell, "beds")
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes"): continue
        d = _door(b)
        if not d: continue
        (px, py), (nx, ny) = d
        ex, ey = -ny, nx
        lat = 1 if r3.random() < .5 else -1
        u0 = lat * (1.6 + r3.random() * .8)
        for k in range(3):
            u = u0 + lat * k * (1.2 + r3.random() * .8)
            x, y = px + nx * 2.1 + ex * u, py + ny * 2.1 + ey * u
            if not free(x, y, .4): continue
            nm = "trees/shrub" if r3.random() < .7 else "trees/shrub_b"
            yield nm, x, y, z(x, y), r3.uniform(0, 360), .55 + r3.random() * .35

    # ---- cars in the garage courts
    for i, (x, y) in enumerate(CARS):
        if not free(x, y, .5): continue
        nm = ("vehicles/punto", "vehicles/wagon", "vehicles/logan")[i % 3]
        yield nm, x, y, z(x, y), r.uniform(0, 360), 1.0