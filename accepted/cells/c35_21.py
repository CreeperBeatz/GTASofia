"""c35_21 - zh.k. Suhata reka north-west edge: 2009 slabs 208/209, the 214 towers,
Yana Mall and Billa on bul. Vladimir Vazov, kiosks and the metro entrances.

What the shared modules leave empty here, seen in the street renders:
  * the stairwell entrances of бл. 208 (six) and бл. 209 (three) open straight
    onto grass: concrete door pads and worn dirt walks out towards the street;
  * the two kiosks on the boulevard and the Billa service yard have no apron
    and no bin: paved pads in front, bins beside them;
  * nothing to sit on along the whole boulevard: benches by the metro entrance
    and at the Yana Mall frontage.
Vending machines are mapped (5238, 2791/2793) but no prop module builds them;
left out on purpose rather than faked. Sizes in metres, positions from D.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c35_21"
CB = sbox(5200.4, 2600.4, 5399.6, 2799.6)   # cell box, a little inside: no geometry may leave it
SLABS = ("w166929131", "w166929137")        # бл. 208 and бл. 209, mapped entrances
KIOSKS = ("w1036544921", "w1036544922")     # pavilions on bul. Vladimir Vazov
BILLA = "w166921765"
METRO = ((5271.0, 2799.0), (5252.0, 2789.0))

PAD_W, PAD_D = 2.6, 1.7                     # stair door pad
WALK_W, WALK_DZ = 1.2, 0.09                 # worn dirt walk
APRON_DZ = 0.15

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

BENCHES = (("bench_iron", 5268.6, 2796.2, 90.0),      # west of metro entrance 2
           ("bench_iron", 5274.0, 2796.6, -80.0),     # east of it, faces the square
           ("bench", 5208.5, 2742.0, 90.0),           # Yana Mall, residential side
           ("bench", 5219.5, 2741.0, 90.0))
BINS = (("bin_steel", 5247.4, 2782.6),                # kiosk 1 front
        ("bin_steel", 5260.4, 2790.4),                # kiosk 2 front
        ("bin_steel", 5272.8, 2797.4),                # metro square
        ("bin_stone", 5324.0, 2672.5),                # Billa, service side
        ("bin_stone", 5326.5, 2672.5))


def _ent(b, e):
    """mapped entrance: position + outward normal"""
    r = b["ring"]; i = e["edge"]; p, q = r[i], r[(i + 1) % len(r)]
    L = math.dist(p, q) or 1.0
    t = min(max(e.get("at", 0.0), 0.0), L) / L
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    cx, cy = b["centre"]
    if nx * (cx - x) + ny * (cy - y) < 0:
        nx, ny = -nx, -ny
    return x, y, nx, ny


def _edge_pn(b, i):
    r = b["ring"]; p, q = r[i], r[(i + 1) % len(r)]
    L = math.dist(p, q) or 1.0
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    cx, cy = b["centre"]
    if nx * (cx - mx) + ny * (cy - my) < 0:
        nx, ny = -nx, -ny
    return mx, my, nx, ny


def _pad(m, mat, x, y, w, d, ang, dz):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    poly = Polygon([(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
                    ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])
    poly = poly.intersection(CB)
    if poly.is_empty:
        return
    m.drape(mat, poly, dz, step=2.0)


def _strip(m, mat, x, y, nx, ny, length, width, dz):
    px, py = -ny, nx
    x2, y2 = x + nx * length, y + ny * length
    poly = Polygon([(x + px * width / 2, y + py * width / 2), (x2 + px * width / 2, y2 + py * width / 2),
                    (x2 - px * width / 2, y2 - py * width / 2), (x - px * width / 2, y - py * width / 2)])
    poly = poly.intersection(CB)
    if poly.is_empty:
        return
    m.drape(mat, poly, dz, step=2.0)


def build(cell, m, lod):
    if lod > 0:
        return
    # --- stair pads and worn walks, бл. 208 / 209
    for bid in SLABS:
        b = D.by_id[bid]
        for e in b.get("entrances", []):
            x, y, nx, ny = _ent(b, e)
            ang = math.degrees(math.atan2(ny, nx))
            _pad(m, "concrete", x + nx * 1.1, y + ny * 1.1, PAD_D, PAD_W, ang, 0.15)
            r = rng(bid + e.get("kind", "") + str(e.get("at", 0)), "walk")
            _strip(m, "soil", x + nx * 2.0, y + ny * 2.0, nx, ny, r.uniform(4.0, 8.0), WALK_W, WALK_DZ)

    # --- paved apron in front of the two kiosks
    for bid in KIOSKS:
        b = D.by_id[bid]
        e = min((e for e in b["edges"] if e.get("road_dist") and e.get("road_dist") < 12),
                key=lambda e: e["road_dist"], default=None)
        if e is None:
            continue
        mx, my, nx, ny = _edge_pn(b, e["i"])
        ang = math.degrees(math.atan2(ny, nx))
        _pad(m, "paving", mx + nx * 1.6, my + ny * 1.6, 4.5, 2.2, ang, APRON_DZ)

    # --- concrete pad at the Billa service door (edge with the shortest road_dist)
    b = D.by_id[BILLA]
    e = min((e for e in b["edges"] if e.get("road") and e.get("party", 0) < .6),
            key=lambda e: e["road_dist"], default=None)
    if e is not None:
        mx, my, nx, ny = _edge_pn(b, e["i"])
        ang = math.degrees(math.atan2(ny, nx))
        _pad(m, "concrete", mx + nx * 1.5, my + ny * 1.5, 6.0, 2.6, ang, 0.15)


def place(cell):
    S = surfaces(cell)
    foot = [Polygon(b["ring"]) for b in D.buildings if b.get("cell") == cell]

    def free(x, y, clr=.3):
        p = Point(x, y)
        if any(g.covers(p) for g in foot) or R.in_lane(x, y, clr):
            return False
        pt = Point(x, y)
        for k in _BLOCK:
            g = S.get(k)
            if g is not None and shapely.covers(g, pt):
                return False
        return True

    def z_on(x, y):
        pt = Point(x, y)
        c = None
        for k, g in S.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                c = k
                break
        return float(ground(x, y)) + _DZ.get(c, 0.06)

    for kind, x, y, rot in BENCHES:
        if not free(x, y, .35):
            continue
        rb = rng(x, y, "cellbench")
        yield "furniture/" + kind, x, y, z_on(x, y), rot + rb.uniform(-4, 4), .95 + .1 * rb.random()
    for kind, x, y in BINS:
        if not free(x, y, .3):
            continue
        yield "furniture/" + kind, x, y, z_on(x, y), rng(x, y, "cellbin").uniform(0, 360), 1.0