"""c55_-1: the old mahala off the Kanala track - one-storey houses of 1930-96 in
their gardens, and the two new blocks of Tirana at the cell edge. The ground
modules leave the yards as bare dirt; here: worn earth paths from the gates of
the houses to the track (the ruts people actually walk), fruit trees in five
gardens, a bench under the trees at the mouth of the village and a bin by the
track. Garden fences and the trees themselves are placed by the shared modules."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "flowerbed": .06, "yard": .06, "industrial": .02, "bare": .0, "parking": .0}

# the village cluster: one-storey houses north of the scrub, east of the wood
_VILLAGE = (9318.0, -1748.0, 9400.0, -1600.0)


def _site(cell):
    sf = surfaces(cell)
    blocks = [b.poly() for b in D.buildings if b.cell == cell]
    lanes = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .2, cap_style=2)
             for r in D.in_cell("roads", cell) if r["kind"] in ("service", "secondary", "primary",
                                                                "residential", "unclassified", "pedestrian", "track")]

    def cls(x, y):
        p = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, p): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, p): return k
        return None

    def ok(x, y):
        c = cls(x, y)
        if c is None or c in _BLOCK or R.in_lane(x, y, .35): return False
        p = Point(x, y)
        return not any(shapely.covers(b, p) for b in blocks)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y) or "", 0.0)

    return cls, ok, z, blocks, lanes


def _tracks(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("track", "residential"):
            out.append((LineString([p[:2] for p in r["pts"]]), r["width"]))
    return out


def build(cell, m, lod):
    if lod > 1: return
    cls, ok, z, blocks, lanes = _site(cell)
    tracks = _tracks(cell)
    r = rng(cell, "c55")

    # ---- worn earth from the gate of each village house to the track
    n = 0
    for b in D.buildings:
        if b.cell != cell or (b.levels or 0) > 2: continue
        cx, cy = b.centre
        if not (_VILLAGE[0] < cx < _VILLAGE[2] and _VILLAGE[1] < cy < _VILLAGE[3]): continue
        best = None
        for line, w in tracks:
            d = line.distance(Point(cx, cy))
            if best is None or d < best[0]: best = (d, line, w)
        if best is None or best[0] > 40: continue
        d, line, w = best
        gx, gy = line.interpolate(line.project(Point(cx, cy))).coords[0]      # nearest point on the track
        vx, vy = cx - gx, cy - gy
        L = math.hypot(vx, vy) or 1.0
        vx, vy = vx / L, vy / L
        ring = list(b.ring)
        start = min(ring, key=lambda p: (p[0] - gx) ** 2 + (p[1] - gy) ** 2)   # gate corner towards the track
        end = (gx + vx * (w / 2 + .7), gy + vy * (w / 2 + .7))
        path = LineString([start, end]).buffer(.85, cap_style=2, join_style=2)
        for g in list(blocks) + lanes:
            path = path.difference(g)
        path = shapely.union_all([p for p in getattr(path, "geoms", [path])
                                  if p.geom_type == "Polygon" and p.area > .8])
        if path.is_empty: continue
        m.drape("gravel", path, dz=.075, step=1.4, color="#ab9e86")
        n += 1
        if n >= 10: break

    # ---- a worn shortcut across the green at the mouth of the village
    p = LineString([(9352, -1712), (9338, -1706), (9326, -1700)]).buffer(1.0, cap_style=2, join_style=2)
    for g in list(blocks) + lanes:
        p = p.difference(g)
    p = shapely.union_all([q for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1])
    if not p.is_empty:
        m.drape("gravel", p, dz=.08, step=1.6, color="#b0a48c")


def place(cell):
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "prop")

    def put(name, x, y, rot, scale=1.0):
        if not ok(x, y):
            found = None
            for rad in (1.5, 3.0, 4.5):
                for k in range(8):
                    a = math.radians(k * 45)
                    xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
                    if ok(xx, yy): found = (xx, yy); break
                if found: break
            if not found:
                q = R.push_out(x, y, .6)
                if q is None or not ok(*q): return
                found = q
            x, y = found
        yield name, x, y, z(x, y) + .02, rot, scale

    # fruit trees in the gardens (the old mahala keeps them even as the blocks close in)
    houses = [b for b in D.buildings if b.cell == cell and b.kind in ("house", "yes")
              and (b.levels or 0) <= 2 and _VILLAGE[0] < b.centre[0] < _VILLAGE[2] and _VILLAGE[1] < b.centre[1] < _VILLAGE[3]]
    k = 0
    for b in houses:
        if k >= 5: break
        cx, cy = b.centre
        ox, oy = r.uniform(5, 9), r.uniform(5, 9)
        if r.random() < .5: ox = -ox
        if r.random() < .5: oy = -oy
        if ok(cx + ox, cy + oy):
            yield "trees/fruit", cx + ox, cy + oy, z(cx + ox, cy + oy) + .02, r.uniform(0, 360), .8 + .3 * r.random()
            k += 1

    # bench under the trees at the mouth of the village, bin where the track bends
    for (x, y, rot) in ((9330, -1703, 65),):
        yield from put("furniture/bench_iron", x, y, rot + r.uniform(-6, 6), .95)
    for (x, y) in ((9353, -1711),):
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360))