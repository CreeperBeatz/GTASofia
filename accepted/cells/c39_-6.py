"""Cell c39_-6 — Darvenitsa South, Sofia (бл. 18-43, Дървеница).

The one playground is mapped as a POINT, not an AREA, so the furniture module
finds nothing here: this cell lays the sand pad itself, spreads the set over it,
and adds the small things a panel estate has around its stairs — worn soil
paths from the staircase doors, benches and bins where the yard has room.
Standalone: no imports from other cell files.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, roads

# ---- the mapped playground point (6093.84, -2681.18), inside a yard strip -----
PLAY = (6093.84, -2681.18)

# buildings with mapped staircase entrances; "42A" has only a 2 m yard before the
# service road, so it gets the worn path but no furniture
_IDS = {"42A": "w166111723", "42": "w166111724", "43": "w166111754",
        "21": "w166111097", "28": "w166111330"}

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "bare": 0.06}
_SOIL = 0.118          # worn path: above the dry-grass tints the areas module
                       # lays on grass (up to .115), so nothing paints over it
_SAND = 0.125          # playground sand, same rule; equipment stands on it


class _Site:
    """surface lookup for one cell (same rules as gen/props/furniture.py)"""
    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def z(self, x, y, c):
        return float(ground(x, y)) + _DZ.get(c, 0.0)


def _doors(cell):
    """staircase entrances as (x, y, outward nx, ny); 'at' is metres along the edge"""
    out = {}
    for k, bid in _IDS.items():
        b = next(b for b in D.in_cell("buildings", cell) if b["id"] == bid)
        ring = list(b.poly().exterior.coords)[:-1]
        ds = []
        for e in b.get("entrances") or []:
            i = e["edge"]; p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q); t = min(1.0, e["at"] / L)
            x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            nx, ny = b["edges"][i]["normal"]
            ds.append((x, y, nx, ny))
        out[k] = ds
    return out


def _lane(cell):
    """traffic-lane union exactly as ks check builds it, for clipping the paths"""
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    return shapely.union_all([roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in roads.drivable()
                              if not r["tunnel"] and not r["bridge"]
                              and roads.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])


def _pad(cell):
    """the playground ground: the yard strip the mapped point sits in, plus the two
    grass patches it touches (the point is at their junction); the furniture module
    skips it all — there is no leisure=playground AREA record. Clipped off any
    pavement, step or carriageway that reaches into it."""
    pt = Point(*PLAY)
    yard = None
    for k in ("yard", "grass", "bare"):
        g = surfaces(cell).get(k)
        if g is None: continue
        for q in (g.geoms if g.geom_type != "Polygon" else [g]):
            if q.geom_type == "Polygon" and q.covers(pt) and (yard is None or q.area > yard.area):
                yard = q
        if yard is not None: break
    if yard is None: return None
    near = []
    g = surfaces(cell).get("grass")
    for q in (g.geoms if g is not None and g.geom_type != "Polygon" else [g] if g is not None else []):
        if q.geom_type == "Polygon" and q.distance(pt) < 6: near.append(q)
    base = shapely.union_all([yard, *near])
    # close the narrow notch between the yard hook and the grass patches so the
    # sand reads as one area, then inset it from every edge
    pad = base.buffer(3.0, join_style=1).buffer(-2.2).buffer(-1.2)
    hard = [surfaces(cell).get(k) for k in ("pavement", "path_paved", "steps", "carriageway", "path_unpaved")]
    hard = shapely.union_all([h for h in hard if h is not None]) if any(hard) else shapely.Point(1e7, 1e7)
    return pad.difference(hard.buffer(0.4))


def _spots(poly, rad, n, sep, r):
    """n well-spread points at least rad inside poly (copy of furniture's helper)"""
    for rr in (rad, rad * 0.55, rad * 0.25):
        inner = poly.buffer(-rr)
        if inner.is_empty: continue
        x0, y0, x1, y1 = inner.bounds
        step = max(0.7, min(2.0, (x1 - x0) / 10))
        cand = []
        yy = y0 + step / 2
        while yy <= y1:
            xx = x0 + step / 2
            while xx <= x1:
                if inner.contains(Point(xx, yy)): cand.append((xx, yy))
                xx += step
            yy += step
        r.shuffle(cand)
        out = []
        for p in cand:
            if all(math.dist(p, q) > sep for q in out): out.append(p)
            if len(out) == n: break
        if out: return out
    return []


def _mbr_angle(poly):
    """angle (deg) of the long side of the minimum rotated rectangle"""
    co = list(poly.minimum_rotated_rectangle.exterior.coords)
    best, ba = -1, 0.0
    for i in range(len(co) - 1):
        d = math.hypot(co[i + 1][0] - co[i][0], co[i + 1][1] - co[i][1])
        if d > best:
            best = d; ba = math.degrees(math.atan2(co[i + 1][1] - co[i][1], co[i + 1][0] - co[i][0]))
    return ba


# ===============================================================================
#  ground details
# ===============================================================================
_PATH_LEN = {"42A": 2.6, "42": 9.0, "43": 7.0, "28": 6.5}     # metres out from the door


def build(cell, m, lod):
    if lod >= 2: return
    pad = _pad(cell)
    if pad is not None and pad.area > 40:
        m.drape("sand", pad, dz=_SAND, step=2 if lod == 0 else 4)
    if lod >= 1: return

    # worn soil paths: from every staircase door across the yard to the street
    lane = _lane(cell)
    doors = _doors(cell)
    bps = [b.poly() for b in D.in_cell("buildings", cell)]
    for k in ("42A", "42", "43", "28"):
        for (x, y, nx, ny) in doors[k]:
            r = rng(x, y, "worn")
            L = _PATH_LEN[k] * r.uniform(0.8, 1.2)
            w = r.uniform(1.0, 1.4)
            tx, ty = -ny, nx
            strip = Polygon([(x + nx * a + tx * s * w / 2, y + ny * a + ty * s * w / 2)
                             for a, s in ((0.25, -1), (L, -1), (L, 1), (0.25, 1))])
            strip = strip.difference(lane)
            for bp in bps:
                if bp.intersects(strip): strip = strip.difference(bp)
            for g in (strip.geoms if strip.geom_type == "MultiPolygon" else [strip]):
                if g.geom_type == "Polygon" and g.area > 1.0:
                    m.drape("soil", g, dz=_SOIL, step=2)


# ===============================================================================
#  props
# ===============================================================================
def place(cell):
    S = _Site(cell)
    for item in _place(cell):
        nm, x, y, z, rot, k = item
        if roads.in_lane(x, y, .25):                    # nothing stands in a traffic lane
            q = roads.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
            z = S.z(x, y, S.cls(x, y))
        if not roads.prop_blocks_lane(nm, x, y, rot, k):
            yield nm, x, y, z, rot, k


def _place(cell):
    S = _Site(cell)

    # ---- the playground: a set for ~165 m2 (swing, slide, climbing frame,
    #      seesaw, spring rider), all standing on the sand pad
    pad = _pad(cell)
    if pad is not None:
        if pad.area >= 100:
            r = rng(PLAY[0], PLAY[1], "play")
            items = ["swing", "slide", "climbing_frame", "seesaw", "spring_rider"]
            ang = _mbr_angle(pad)
            for nm, (x, y) in zip(items, _spots(pad, 1.7, len(items), 3.0, r)):
                if not S.ok(x, y) or roads.in_lane(x, y, .25): continue
                rot = ang + (180 if r.random() < 0.5 else 0)
                if nm == "slide":                       # the chute must not run off the sand
                    fits = [rr for rr in (rot, rot + 180) if pad.buffer(-0.3).contains(
                        Point(x + math.cos(math.radians(rr)) * 2.2,
                              y + math.sin(math.radians(rr)) * 2.2))]
                    if fits: rot = fits[0]
                yield "furniture/" + nm, x, y, float(ground(x, y)) + _SAND, rot, 1.0

    # ---- benches and bins by the staircase entrances that have room
    doors = _doors(cell)
    for k in ("42", "43", "21", "28"):
        for i, (x, y, nx, ny) in enumerate(doors[k]):
            rb = rng(x, y, "door")
            tx, ty = -ny, nx
            bx, by = x + nx * 2.6, y + ny * 2.6         # bench faces away from the facade
            if S.ok(bx, by) and not roads.in_lane(bx, by, .25):
                nm = "furniture/bench_iron" if rb.random() < .35 else "furniture/bench"
                yield nm, bx, by, S.z(bx, by, S.cls(bx, by)), \
                    math.degrees(math.atan2(ny, nx)) + rb.uniform(-5, 5), 0.95 + 0.1 * rb.random()
            if rb.random() < .7:                        # bin beside the stairs, not on them
                s = 1.9 if i % 2 == 0 else -1.9
                cx, cy = x + nx * 1.0 + tx * s, y + ny * 1.0 + ty * s
                if S.ok(cx, cy) and not roads.in_lane(cx, cy, .25):
                    yield "furniture/bin_steel", cx, cy, S.z(cx, cy, S.cls(cx, cy)), \
                        rb.uniform(0, 360), 1.0

    # ---- bike racks on the pavement near two of the entrances
    for key, di in (("21", 0), ("43", 1)):
        x, y, nx, ny = doors[key][di]
        rr = rng(x, y, "bike")
        tx, ty = -ny, nx
        for off in (2.0, 2.6, 3.2):
            cx, cy = x + nx * off + tx * 2.2, y + ny * off + ty * 2.2
            c = S.cls(cx, cy)
            if c in ("pavement", "path_paved") and not roads.in_lane(cx, cy, .25):
                yield "furniture/bike_rack", cx, cy, S.z(cx, cy, c), \
                    math.degrees(math.atan2(ny, nx)) + rr.uniform(-4, 4), 1.0
                break