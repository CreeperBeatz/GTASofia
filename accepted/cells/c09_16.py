"""c09_16 - the Mladezhka Iskra / Osvobozhdenie / Tashkovi livadi quarter of Razsadnik Konyovitsa.
Dense grid of small 1950s-60s houses with gardens, backyards towards the grass and the old
karting ground, a playground at the north corner. This file adds what the generic modules
leave empty: the life in the backyards (clothes lines, fenced vegetable plots, worn dirt paths
from the gate to the door) and the playground equipment of the corner playground (its OSM
record belongs to the cell c09_17 next door, so the shared furniture module never sees it
from this cell)."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

FREE = ("grass", "yard", "wood", "path_unpaved", "bare", "playground", "pitch", "industrial", "flowerbed")
HOUSE = ("house", "detached", "semidetached_house", "bungalow", "residential", "yes")


def _cls(S, x, y):
    for k, g in S.items():
        if g is not None and g.contains(Point(x, y)): return k
    return None


def _free(S, x, y, lane=.6):
    """True where a person or a fence may stand: on open ground, out of the traffic lanes."""
    if R.in_lane(x, y, lane): return False
    return _cls(S, x, y) in FREE


def _behind(b, S, dist):
    """A spot in the back garden: as far from every street-facing side of the building as possible."""
    cx, cy = b.centre
    street = [e for e in (b.edges or []) if (e.get("road_dist") or 99) < 30 and (e.get("party") or 0) < .5]
    best, bs = None, -1e9
    for a in range(0, 360, 15):
        t = math.radians(a)
        x, y = cx + math.cos(t) * dist, cy + math.sin(t) * dist
        if not _free(S, x, y): continue
        s = 99.0
        for e in street:                       # how far behind the street-facing edges the spot lies
            p = b.ring[e["i"]]
            d = (x - p[0]) * e["normal"][0] + (y - p[1]) * e["normal"][1]
            s = min(s, -d)
        if s > bs: bs, best = s, (x, y)
    return best


def _clothes_line(m, x, y, ang, r):
    """Two steel poles with a wire between them and a few cloths: the yard of every house."""
    L = 5.5 + 2.5 * r.random()
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    x0, y0 = x - ca * L / 2, y - sa * L / 2
    x1, y1 = x + ca * L / 2, y + sa * L / 2
    z = ground(x, y)
    for px, py in ((x0, y0), (x1, y1)):
        m.box("metal_dark", (px, py, ground(px, py) + 1.25), (.06, .06, 2.5))
    for i in range(2):                          # the wire sags a little: two shallow runs
        zz = z + 2.32 - .05 * i
        m.box("metal_dark", (x - ca * L / 4, y - sa * L / 4, zz), (L / 2 - .1, .015, .015), rot=ang)
        m.box("metal_dark", (x + ca * L / 4, y + sa * L / 4, zz), (L / 2 - .1, .015, .015), rot=ang)
    CLOTH = ["#d8d4c8", "#b8c4cc", "#c9b8a0", "#a8b0a0", "#d0c4b0", "#8f9aa8"]
    for k in range(r.randrange(2, 5)):
        u = (k + .5) / 4.5 * L - L / 2 + r.uniform(-.4, .4)
        px, py = x + ca * u, y + sa * u
        h = r.uniform(.8, 1.3); w = r.uniform(.5, .9)
        m.box("fabric", (px, py, z + 2.26 - h / 2), (w, .02, h), rot=ang + r.uniform(-6, 6), color=r.choice(CLOTH), bottom=False)


def _garden(m, x, y, w, d, ang, r):
    """A small fenced gradina: pale wood stakes with wire, soil inside, rows of vegetables."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(x + u * ca - v * sa, y + u * sa + v * ca)
           for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    zs = [ground(px, py) for px, py in pts]
    z0 = min(zs)
    m.drape("soil", shapely.Polygon(pts).buffer(-.05), .04, step=2.0)
    n = max(3, round(w / 1.4))
    for i in range(n + 1):                       # stakes along the two long sides
        for side in (-1, 1):
            u = -w / 2 + w * i / n
            px, py = x + u * ca - side * d / 2 * sa, y + u * sa + side * d / 2 * ca
            m.box("wood", (px, py, ground(px, py) + .45), (.07, .07, .9), rot=ang, color="#a8946f")
    m2 = max(3, round(d / 1.6))
    for i in range(m2 + 1):                      # stakes along the short sides
        for side in (-1, 1):
            v = -d / 2 + d * i / m2
            px, py = x + side * w / 2 * ca - v * sa, y + side * w / 2 * sa + v * ca
            m.box("wood", (px, py, ground(px, py) + .45), (.07, .07, .9), rot=ang, color="#a8946f")
    for v in (-d / 2, d / 2):                    # two wires along the long sides
        for h in (.35, .7):
            p0 = (x - w / 2 * ca - v * sa, y - w / 2 * sa + v * ca)
            p1 = (x + w / 2 * ca - v * sa, y + w / 2 * sa + v * ca)
            m.box("metal_dark", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, z0 + h), (w, .012, .012), rot=ang)
    VEG = ["#5d7a3a", "#6b8442", "#4f6e35", "#77904a"]
    for i in range(3):                           # rows of vegetables, a shade different each row
        v = -d / 2 + d * (i + 1) / 4
        px, py = x - v * sa, y + v * sa
        m.box("grass", (px, py, ground(px, py) + .16), (w - .8, .4, .26), rot=ang, color=r.choice(VEG), bottom=False)


def _path(m, p0, p1, w=1.1):
    """A worn dirt path where people really walk: from the gate to the door."""
    n = max(2, int(math.dist(p0, p1) / 2.5) + 1)
    pts = [(p0[0] + (p1[0] - p0[0]) * i / (n - 1), p0[1] + (p1[1] - p0[1]) * i / (n - 1)) for i in range(n)]
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + .035)


def build(cell, m, lod):
    if lod > 0: return                            # lod 1: the yards read from far away, nothing extra needed
    S = surfaces(cell)
    r = rng(cell, "yards")
    houses = [b for b in D.in_cell("buildings", cell)
              if b.kind in HOUSE and (b.levels or 1) <= 3 and (b.name or "").find("garage") < 0]
    used = []
    for b in houses:
        rr = rng(b.id, "yard")
        if rr.random() > .6: continue
        d0 = max(b.box) / 2 + 2.4                       # clear of the footprint itself
        spot = _behind(b, S, d0 + 2.0 * rr.random())
        if spot is None: continue
        x, y = spot
        if any(math.dist((x, y), u) < 4.5 for u in used): continue
        a = math.degrees(math.atan2(b.centre[1] - y, b.centre[0] - x)) + 90 + rr.uniform(-12, 12)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        if rr.random() < .6:
            L = 5.5 + 2.5 * rr.random()                 # both poles and the cloth must stay clear
            if not all(_free(S, x + s * L / 2 * ca, y + s * L / 2 * sa) for s in (-1, 1)): continue
            used.append((x, y))
            _clothes_line(m, x, y, a, rr)
        else:
            w = 4.5 + 2 * rr.random(); d = 3.0 + 1.2 * rr.random()
            corners = [(x + u * w / 2 * ca - v * d / 2 * sa, y + u * w / 2 * sa + v * d / 2 * ca)
                       for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if not all(_free(S, *c) for c in corners): continue
            used.append((x, y))
            _garden(m, x, y, w, d, a, rr)
        if rr.random() < .5:                      # the worn path from the gate to the door
            cx, cy = b.centre
            d = math.dist((cx, cy), (x, y))
            if d > 2:
                g = (x + (cx - x) / d * min(d - 1.5, 4), y + (cy - y) / d * min(d - 1.5, 4))
                if _free(S, *g): _path(m, (x, y), g)


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "place")
    # ---- the corner playground: its record sits in c09_17, the shared module misses it here
    pg = S.get("playground")
    if pg is not None and not pg.is_empty:
        inner = pg.intersection(shapely.box(*D.cells[cell]["bounds"])).buffer(-1.8)
        spots = []
        if not inner.is_empty:
            x0, y0, x1, y1 = inner.bounds
            yy = y0 + 1.3
            while yy < y1:
                xx = x0 + 1.3
                while xx < x1:
                    if inner.contains(Point(xx, yy)): spots.append((xx + r.uniform(-.7, .7), yy + r.uniform(-.7, .7)))
                    xx += 2.6
                yy += 2.6
        spots = [s for s in spots if _cls(S, *s) in FREE]
        r.shuffle(spots)
        kit = ["swing", "slide", "climbing_frame", "seesaw", "spring_rider"]
        for i, (nm, (x, y)) in enumerate(zip(kit, spots[:len(kit)])):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, r.uniform(0, 360), .95 if i else 1.0
        # a bench or two at the edge of the playground, facing it
        x0, y0, x1, y1 = pg.bounds
        for t in (.25, .7):
            bx, by = x0 + (x1 - x0) * t, y0 - 1.0
            if _free(S, bx, by, .3) and _cls(S, bx, by) in ("grass", "yard", "bare"):
                yield "furniture/bench", bx, by, float(ground(bx, by)) + .06, 180.0, 1.0