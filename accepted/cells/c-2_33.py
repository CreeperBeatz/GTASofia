"""Cell c-2_33 (Lyulin 8, blocks 881/882) - the ground between the buildings.

What the shared modules leave empty here: the worn footpaths the residents of the
9-storey zigzag slab cut from their nine staircases across the yard to the car
parks, the gravel aprons in front of the garage co-op, the path from the playground
to the west car park, front gardens of the village-house row on the east edge with
wire fences and clothes lines, benches under the trees and a transformer cabinet.
All of it on grass / yard / bare, never in a traffic lane.

lod 0 only; lod >= 1 returns nothing.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-2_33"
BLOCK = "w26672607"
ALLOW = ("grass", "yard", "bare")
PATH_DZ = 0.10          # the terrain's own yard patches stand at +8 cm, so worn ground must clear them
GARAGES = ("w26668922", "w26669719", "w26668925")
EAST_HOUSES = ("w317594700", "w1244074269", "w1244074268", "m1798525177")
WEST_HOUSES = ("m1780725104", "m1783725144", "m1785025168")
GRAVEL_TINTS = ("#dcd8d0", "#c8c4bc", "#b8b4ac")   # the same worn tones gen/ground/paths.py uses


class _Site:
    """Cell ground the owner's geometry may stand on."""

    def __init__(self, cell):
        self.b = sbox(*cell_box(cell).bounds)
        sf = surfaces(cell)
        self.allow = shapely.union_all([g for k, g in sf.items() if k in ALLOW])
        shapely.prepare(self.allow)
        shapely.prepare(self.b)

    def ok(self, x, y, margin=.3):
        if not self.b.contains(Point(x, y)) or not self.allow.contains(Point(x, y)):
            return False
        return not R.in_lane(x, y, margin)

    def on(self, g):
        """Clip a geometry to the cell and to the open ground."""
        return shapely.intersection(shapely.intersection(g, self.b), self.allow)


def _path(m, site, pts, w=2.0):
    g = site.on(LineString(pts).buffer(w / 2, cap_style=2, join_style=2))
    if g.is_empty or g.area < 2:
        return
    r = rng(pts[0][0], pts[0][1], "path")
    for q in (g.geoms if g.geom_type.startswith("Multi") else [g]):
        if q.geom_type == "Polygon" and q.area > 2:
            m.drape("gravel", q, PATH_DZ, 2.0, r.choice(GRAVEL_TINTS))


def _stair_paths(m, site):
    """One worn strip linking the staircases of block 881, pushed 2.6 m off the facade."""
    b = D.by_id[BLOCK]
    pts = []
    for e in b["entrances"]:
        i = e["edge"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        L = math.dist(p, q) or 1
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = b["edges"][i]["normal"]
        pts.append((p[0] + d[0] * e["at"] + n[0] * 2.6, p[1] + d[1] * e["at"] + n[1] * 2.6))
    if len(pts) < 2:
        return
    # nearest-neighbour chain so the strip follows the facade instead of zigzagging across it
    chain, left = [pts[0]], pts[1:]
    while left:
        last = chain[-1]
        nxt = min(left, key=lambda p: math.dist(p, last))
        chain.append(nxt)
        left.remove(nxt)
    _path(m, site, chain, 1.8)
    # and a branch from the middle of the strip to the big car park on the north-east
    park = [a for a in D.in_cell("areas", CELL) if a["kind"] == "amenity=parking" and Polygon(a["ring"]).centroid.x > -2070]
    if park:
        tx, ty = Polygon(park[0]["ring"]).centroid.coords[0]
        mid = min(chain, key=lambda p: math.dist(p, (tx, ty)))
        _path(m, site, [mid, ((mid[0] + tx) / 2, (mid[1] + ty) / 2), (tx, ty)], 1.8)


def _fence(m, pts, h=1.05, step=2.6):
    """Low wire fence with steel posts: a garden edge, not a wall."""
    line = LineString(pts)
    n = max(2, int(line.length / step))
    prev = None
    for i in range(n + 1):
        p = line.interpolate(line.length * i / n)
        x, y = p.x, p.y
        if not _SITE.ok(x, y, .2):
            prev = None
            continue
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + h)], .028, 5)
        if prev:
            for zz in (h - .1, .62):
                m.tube("metal_dark", [(prev[0], prev[1], prev[2] + zz), (x, y, z + zz)], .01, 4)
        prev = (x, y, z)


def _clothes(m, x, y, rot, L=5.0, h=2.2):
    """Two steel posts and a wire between them, a sheet or two on it."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ax, ay, bx, by = x, y, x + c * L, y + s * L
    if not (_SITE.ok(ax, ay, .4) and _SITE.ok(bx, by, .4)):
        return
    for px, py in ((ax, ay), (bx, by)):
        m.tube("metal", [(px, py, ground(px, py)), (px, py, ground(px, py) + h)], .035, 5)
    za, zb = ground(ax, ay) + h, ground(bx, by) + h
    m.tube("metal_dark", [(ax, ay, za), (bx, by, zb)], .008, 4)
    r = rng(x, y, "cloth")
    for t in (.3, .55):
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        pz = za + (zb - za) * t
        w = .9 + r.random() * .5
        m.quad("fabric", (px - c * w / 2, py - s * w / 2, pz), (px + c * w / 2, py + s * w / 2, pz),
               (px + c * w / 2, py + s * w / 2, pz - 1.1), (px - c * w / 2, py - s * w / 2, pz - 1.1),
               r.choice(["#c8c2b4", "#a8b0b8", "#b9a898"]))


def _tp(m, x, y, rot=0):
    """Transformer cabinet: a grey-green box with a door, on a concrete pad."""
    z = ground(x, y)
    m.drape("concrete", sbox(x - 1.6, y - 1.2, x + 1.6, y + 1.2), .10, 2.0)
    m.box("metal", (x, y, z + 1.15), (2.0, 1.2, 2.2), rot, "#8f9791")
    m.box("metal_dark", (x, y, z + 1.05), (1.5, 1.26, 1.7), rot, "#7c847e")


def _bench_spots(site):
    """Benches under trees beside the places people sit: both car parks, playground, garages."""
    anchors = [(-2167, 5050, 30), (-2170, 5120, 30), (-2070, 5130, 30), (-2098, 5058, 20)]
    out, r = [], rng(CELL, "bench")
    for ax, ay, rad in anchors:
        ts = [p for p in D.points["tree"] if p.get("cell") == CELL and math.dist((p["x"], p["y"]), (ax, ay)) < rad]
        for p in ts:
            if len(out) >= 6:
                break
            d = math.dist((p["x"], p["y"]), (ax, ay)) or 1
            bx, by = p["x"] + (ax - p["x"]) / d * 2.4, p["y"] + (ay - p["y"]) / d * 2.4
            if not site.ok(bx, by, .5) or any(math.dist((bx, by), o[:2]) < 6 for o in out):
                continue
            out.append((bx, by, math.degrees(math.atan2(ay - by, ax - bx)), r.random() < .4))
    return out


_SITE = None


def build(cell, m, lod):
    global _SITE
    if lod > 0:
        return
    site = _SITE = _Site(cell)

    # ---- worn paths of the slab, of the garage co-op and of the playground
    _stair_paths(m, site)
    _path(m, site, [(-2167, 5058), (-2169, 5070), (-2170, 5079)])
    _path(m, site, [(-2098, 5050), (-2094, 5036), (-2090, 5022)], 1.6)
    _path(m, site, [(-2016, 5136), (-2040, 5132), (-2062, 5128)], 1.6)

    # ---- gravel aprons in front of the garage co-op
    for gid in GARAGES:
        g = site.on(D.by_id[gid].poly().buffer(2.2))
        if not g.is_empty and g.area > 4:
            gx, gy = g.representative_point().coords[0]
            m.drape("gravel", g, PATH_DZ, 2.0, rng(gx, gy, "apron").choice(GRAVEL_TINTS))

    # ---- front gardens of the house rows: wire fence + clothes lines
    for hid in EAST_HOUSES:
        x, y = D.by_id[hid].centre
        fx = x - 5.5
        if site.ok(fx, y, .4):
            _fence(m, [(fx, y - 4.5), (fx, y + 4.5)])
            _clothes(m, x - 2.6, y, 90)
    for hid in WEST_HOUSES:
        x, y = D.by_id[hid].centre
        _clothes(m, x + 3.0, y + 2.0, 60)

    # ---- transformer cabinet between the garages and the slab
    for cx, cy in ((-2110, 5062), (-2085, 5074), (-2116, 5055)):
        if site.ok(cx, cy):
            _tp(m, cx, cy, 20)
            break


def place(cell):
    site = _Site(cell)
    for x, y, rot, bin_ in _bench_spots(site):
        yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1.0
        if bin_:
            yield "furniture/bin_steel", x + 1.3 * math.cos(math.radians(rot + 90)), y + 1.3 * math.sin(math.radians(rot + 90)), ground(x, y) + .06, 0, 1.0
