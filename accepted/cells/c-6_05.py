"""c-6_05: the Ovcha Kupel tower group and the village edge of Монтевидео / Букет / Боряна.

The generic modules leave the tower courtyards as bare grass with mud patches. Here:
paved walks from every tower entrance to the service street, a small paved plaza at the
entrance, benches and a grey power cabinet by each block, a small playground between the
two 13-storey blocks, and shrubs / fruit trees in the old houses' front gardens.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

TOWERS = ("w167325854", "w167325962", "w167325537", "w167325528")
VILLAGE = ("w631974230", "w414726217", "w414726227", "w176770287", "w312685884",
           "w176770289", "w176770293", "w174758687", "w1307060328", "w1307060331")
PLAYGROUND = (-2874.0, -496.0)

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "grass": .06, "yard": .06, "bare": .06, "wood": .06, "industrial": .06,
      "playground": .06, "pitch": .06, "flowerbed": .06}
HARD = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "cycleway", "steps")


def _free(sf, g):
    for k in HARD:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    return g


def _big(g, a=2.0):
    ps = [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.is_valid and p.area >= a]
    return shapely.MultiPolygon(ps) if len(ps) != 1 else ps[0]


def _strip(p, n, L, w):
    nx, ny = n
    s = (-ny, nx)
    a = (p[0] + s[0] * w / 2, p[1] + s[1] * w / 2)
    b = (p[0] - s[0] * w / 2, p[1] - s[1] * w / 2)
    c = (p[0] + nx * L - s[0] * w / 2, p[1] + ny * L - s[1] * w / 2)
    d = (p[0] + nx * L + s[0] * w / 2, p[1] + ny * L + s[1] * w / 2)
    return Polygon([a, b, c, d])


def _entrance(b, e):
    for en in (b.get("entrances") or []):
        if en.get("edge") == e:
            p, q = b["ring"][e], b["ring"][(e + 1) % len(b["ring"])]
            t = en.get("at", 0)
            L = math.dist(p, q) or 1
            return (p[0] + (q[0] - p[0]) * t / L, p[1] + (q[1] - p[1]) * t / L)
    p, q = b["ring"][e], b["ring"][(e + 1) % len(b["ring"])]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)


def _clear(sf, x, y):
    p = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return False
    return True


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1)
    r = rng(cell, "court")
    for bid in TOWERS:
        b = D.by_id[bid]
        e = b.main_edge()
        p = _entrance(b, e["i"])
        n = e["normal"]
        # walk towards the street until a car lane, max 45 m
        L = 6.0
        while L < 45 and not R.in_lane(p[0] + n[0] * L, p[1] + n[1] * L, .3):
            L += 3
        walk = _free(sf, _strip(p, n, L + 1, 3.4)) & box
        walk = _big(walk)
        if not walk.is_empty:
            m.drape("paving", walk, .13, 2, "#b6b2aa")
        plaza = _free(sf, Point(p).buffer(7.0, 12)) & box
        plaza = _big(plaza, 4)
        if not plaza.is_empty:
            m.drape("paving_slab", plaza, .135, 2, "#c2beb4")


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1)
    for bid in TOWERS:
        b = D.by_id[bid]
        e = b.main_edge()
        p = _entrance(b, e["i"])
        n = e["normal"]
        ang = math.degrees(math.atan2(n[1], n[0]))
        s = (-n[1], n[0])
        for k in (-3.2, 3.2):
            x, y = p[0] + s[0] * k + n[0] * 2.6, p[1] + s[1] * k + n[1] * 2.6
            if R.in_lane(x, y, .3) or not _clear(sf, x, y):
                continue
            yield "furniture/bench_iron", x, y, ground(x, y) + .13, ang + 90, 1.0
        x, y = p[0] + s[0] * 5.5 + n[0] * 1.2, p[1] + s[1] * 5.5 + n[1] * 1.2
        if not R.in_lane(x, y, .3) and _clear(sf, x, y):
            yield "furniture/cabinet", x, y, ground(x, y), ang, 1.0
        for k in (-6.5, 6.5):                                                # thuja flanking the entrance
            x, y = p[0] + s[0] * k + n[0] * 4.0, p[1] + s[1] * k + n[1] * 4.0
            if not R.in_lane(x, y, .3) and _clear(sf, x, y):
                yield "trees/thuja", x, y, ground(x, y) + .06, ang, 1.1
    # small playground between the two 13-storey blocks
    x, y = PLAYGROUND
    if not R.in_lane(x, y, .5):
        yield "furniture/slide", x, y, ground(x, y) + .06, 20, 1.0
        yield "furniture/swing", x + 6, y + 2, ground(x + 6, y + 2) + .06, 110, 1.0
        yield "furniture/climbing_frame", x + 3, y + 7, ground(x + 3, y + 7) + .06, 0, 1.0
        yield "furniture/bench_iron", x + 1, y + 10, ground(x + 1, y + 10) + .06, 0, 1.0
    # front gardens of the old village houses
    r = rng(cell, "garden")
    for bid in VILLAGE:
        b = D.by_id.get(bid)
        if not b:
            continue
        e = b.main_edge()
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        n = e["normal"]
        L = math.dist(p, q)
        for k in range(3):
            t = r.uniform(.2, .8)
            x, y = p[0] + (q[0] - p[0]) * t + n[0] * r.uniform(2.5, 5.0), p[1] + (q[1] - p[1]) * t + n[1] * r.uniform(2.5, 5.0)
            if R.in_lane(x, y, .3) or not box.contains(Point(x, y)):
                continue
            if not _clear(sf, x, y):
                continue
            yield r.choice(["trees/shrub", "trees/shrub", "trees/fruit", "trees/thuja"]), x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.3)