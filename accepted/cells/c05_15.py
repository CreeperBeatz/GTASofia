"""c05_15 — the tram depot "Krasna Polyna" and tower 226.

A working yard: waste containers and bags by the workshop, an oil-drum corner,
a cabinet by the office; benches and bins at the two tram stops and at the
tower's door.  Nothing decorative — this side of the boulevard is industry.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box, surfaces, roads

# ---------------------------------------------------------------- helpers (copied, cells are standalone)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}
_WANT = ("pavement", "path_paved", "path_unpaved", "yard", "grass", "playground", "pitch", "industrial", "bare")


def _cls(x, y, sf):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _spot(sf, x, y, want=_WANT):
    if roads.in_lane(x, y, .25): return None
    c = _cls(x, y, sf)
    if c not in want: return None
    return x, y, float(ground(x, y)) + _DZ.get(c, 0.0)


def _around(sf, x, y, want=_WANT, rad=3.0):
    for rr in (rad, rad * .6, rad * 1.6):
        for k in range(8):
            a = math.radians(k * 45 + 22.5)
            s = _spot(sf, x + math.cos(a) * rr, y + math.sin(a) * rr, want)
            if s is not None: return s
    return None


# ---------------------------------------------------------------- build
DRUM = [(0.0, 0.0), (0.29, 0.0), (0.29, 0.42), (0.30, 0.44), (0.29, 0.46), (0.29, 0.86), (0.0, 0.86)]


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    r = rng(cell, "drums")
    # an oil-drum corner by the workshop wall
    for (x, y) in ((-638.5, 1578.0), (-637.4, 1579.6), (-639.1, 1581.0), (-636.6, 1577.2)):
        s = _spot(sf, x, y, ("industrial", "yard", "grass", "bare"))
        if s is None: continue
        col = r.choice(("#5f6a63", "#7d6b55", "#6a7076", "#8a5f4a"))
        m.revolve("metal", DRUM, (s[0], s[1], s[2]), sides=10, color=col, smooth=False)


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)

    def add(name, s, rot=None, scale=1.0):
        if s is None: return
        r = rng(name, round(s[0]), round(s[1]))
        yield "furniture/" + name, s[0], s[1], s[2], rot if rot is not None else r.uniform(0, 360), scale

    # --- workshop: containers, bags, a cabinet
    yield from add("container", _spot(sf, -652, 1580, ("industrial", "yard", "grass", "bare")))
    yield from add("container_green", _spot(sf, -641, 1589, ("industrial", "yard", "grass", "bare")))
    yield from add("trashbag", _spot(sf, -650.6, 1581.6, ("industrial", "yard", "grass", "bare")))
    yield from add("trashbag", _spot(sf, -640.2, 1590.4, ("industrial", "yard", "grass", "bare")))
    yield from add("cabinet", _spot(sf, -649.3, 1577.6, ("industrial", "yard", "grass", "bare")), None, 1.3)

    # --- tram stops: bench + bin (the shelters come from the mapped stops)
    yield from add("bench_iron", _around(sf, -757, 1509, rad=2.6))
    yield from add("bin_steel", _around(sf, -760, 1510, rad=2.2))
    yield from add("bench_iron", _around(sf, -791, 1506, rad=2.6))
    yield from add("bin_steel", _around(sf, -794.5, 1508.5, rad=2.2))

    # --- tower 226: bench and bin by the main door
    b = D.by_id.get("w96942331")
    if b is not None:
        e = b.main_edge()
        ring = b["ring"]; a, c = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        nx, ny = e["normal"]
        rot = math.degrees(math.atan2(-ny, -nx))
        s = None
        for off in (2.2, 3.1, 4.2):
            s = _spot(sf, mx + nx * off - ny * 1.6, my + ny * off + nx * 1.6)
            if s is not None: break
        yield from add("bench_iron", s, rot)
        yield from add("bin_steel", _spot(sf, mx + nx * 2.6 + ny * 1.4, my + ny * 2.6 - nx * 1.4), rot)