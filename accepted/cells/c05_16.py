"""c05_16 — Krasno Polyna: the 1970s panel estates (bl. 29/30/31, 206/207),
the school with its gym and pitches, the garages, the kiosk and the playground.

build(): gravel entrance paths from every mapped staircase door to the street,
         so the big blocks do not float on bare grass.
place(): benches and bins by the doors and the bus stop, the playground
         (swing, slide, climbing frame, seesaw), a picnic table by the gym,
         waste containers by the garages.  The map has no amenity points here,
         so everything that a street needs is placed by hand.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union, nearest_points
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
    """(x, y, z) where a prop may stand (right surface class, out of the lanes), else None."""
    if roads.in_lane(x, y, .25): return None
    c = _cls(x, y, sf)
    if c not in want: return None
    return x, y, float(ground(x, y)) + _DZ.get(c, 0.0)


def _around(sf, x, y, want=_WANT, rad=3.0):
    """First free spot on a ring of directions around (x, y)."""
    for rr in (rad, rad * .6, rad * 1.6):
        for k in range(8):
            a = math.radians(k * 45 + 22.5)
            s = _spot(sf, x + math.cos(a) * rr, y + math.sin(a) * rr, want)
            if s is not None: return s
    return None


def _enters(b):
    """Mapped doors: [(x, y, nx, ny)] with the outward normal of that wall."""
    out = []
    ring = b["ring"]; n = len(ring)
    for e in (b.get("entrances") or []):
        rec = b["edges"][e["edge"]]
        a, c = ring[rec["i"]], ring[(rec["i"] + 1) % n]
        L = math.dist(a, c) or 1.0
        t = min(max(e.get("at", L / 2), 0.0), L) / L
        x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
        nx, ny = rec["normal"]
        out.append((x, y, nx, ny))
    return out


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    box = cell_box(cell)
    road = unary_union([LineString(r["pts"]) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1])
    tb = sf.get("tram_bed")
    keep = box.difference(road.buffer(.35))
    if tb is not None and not tb.is_empty: keep = keep.difference(tb.buffer(.3))
    pv = sf.get("pavement")
    if pv is not None and not pv.is_empty: keep = keep.difference(pv.buffer(.15))   # the walk ends at the pavement
    hp = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    keep = keep.difference(hp.buffer(.25))

    def path(px, py, nx, ny):
        _, q = nearest_points(Point(px, py), road)
        seg = LineString([(px, py), (q.x, q.y)])
        g = seg.buffer(1.15, cap_style=2).intersection(keep)
        if g.is_empty or g.area < 2: return
        m.drape("gravel", g, .09, 2.0)          # above the grass/yard drape (0.06), below nothing

    # the five panel blocks: a gravel walk from every staircase door
    for bid in ("w96942328", "w96942334", "w96942335", "w167325506", "w167325507"):
        b = D.by_id.get(bid)
        if b is None: continue
        for (x, y, nx, ny) in _enters(b):
            path(x + nx * .4, y + ny * .4, nx, ny)

    # the school: one walk from its main door to the street
    b = D.by_id.get("w96942352")
    if b is not None:
        e = b.main_edge()
        ring = b["ring"]; a, c = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        nx, ny = e["normal"]
        path(mx + nx * .4, my + ny * .4, nx, ny)


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)

    def add(name, s, rot=None, scale=1.0):
        if s is None: return None
        r = rng(name, round(s[0]), round(s[1]))
        yield "furniture/" + name, s[0], s[1], s[2], rot if rot is not None else r.uniform(0, 360), scale

    # --- panel block doors: an iron bench or a bin just outside, on the pavement
    for bid in ("w96942328", "w96942334", "w96942335", "w167325506", "w167325507"):
        b = D.by_id.get(bid)
        if b is None: continue
        r = rng(bid, "doorprops")
        for (x, y, nx, ny) in _enters(b):
            rot = math.degrees(math.atan2(-ny, -nx))          # face the door
            s = None
            for off in (2.0, 2.9, 3.8):
                s = _spot(sf, x + nx * off, y + ny * off)
                if s is not None: break
            if s is None:
                s = _around(sf, x + nx * 2.5, y + ny * 2.5)
            if s is None: continue
            yield from add(r.choice(("bench_iron", "bin_steel", "bench_iron", "bin_steel")), s, rot)
            if r.random() < .4:
                s2 = _spot(sf, s[0] + nx * 1.2, s[1] + ny * 1.2)
                yield from add("bin_steel" if r.random() < .5 else "bench_iron_flat", s2, rot)

    # --- school main door and the gym
    for bid, kinds in (("w96942352", ("bench_iron", "bin_steel")), ("w96942340", ("bench_iron",))):
        b = D.by_id.get(bid)
        if b is None: continue
        e = b.main_edge()
        ring = b["ring"]; a, c = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        nx, ny = e["normal"]
        rot = math.degrees(math.atan2(-ny, -nx))
        for k, kind in enumerate(kinds):
            s = None
            for off in (2.2, 3.1, 4.2):
                side = (k - .5) * 2.5
                s = _spot(sf, mx + nx * off - ny * side, my + ny * off + nx * side)
                if s is not None: break
            yield from add(kind, s, rot)

    # --- bus stop by the kiosk: bench and bin on the pavement side
    yield from add("bench_iron", _around(sf, -624, 1692, rad=3.2))
    yield from add("bin_steel", _around(sf, -622.6, 1690.8, rad=2.4))
    # --- kiosk "Sport Toto": one bin
    yield from add("bin_steel", _around(sf, -632, 1703, rad=2.2))

    # --- playground by m112: swing, slide, climbing frame, seesaw
    yield from add("swing", _spot(sf, -767, 1617, ("yard", "grass", "playground")), 200)
    yield from add("slide", _spot(sf, -766, 1620.5, ("yard", "grass", "playground")), 20)
    yield from add("climbing_frame", _spot(sf, -769.5, 1618.5, ("yard", "grass", "playground")), 110)
    yield from add("seesaw", _spot(sf, -768.2, 1621.8, ("yard", "grass", "playground")), 65)

    # --- picnic table and a bench by the gym / pitches
    yield from add("picnic_table", _spot(sf, -676, 1770, ("yard", "grass")))
    yield from add("bench", _spot(sf, -643, 1752, ("yard", "grass", "pavement")))

    # --- garages: waste containers and bags
    yield from add("container", _spot(sf, -713, 1689, ("grass", "yard", "bare", "industrial")))
    for cx, cy in ((-711.3, 1690.6), (-712.6, 1691.6), (-710.4, 1689.4), (-714.6, 1691.0)):
        s = _spot(sf, cx, cy, ("grass", "yard", "bare", "industrial"))
        if s is not None:
            yield from add("container_green", s)
            break
    yield from add("trashbag", _spot(sf, -712.2, 1687.6, ("grass", "yard", "bare", "industrial")))
    yield from add("trashbag", _spot(sf, -714.4, 1687.9, ("grass", "yard", "bare", "industrial")))