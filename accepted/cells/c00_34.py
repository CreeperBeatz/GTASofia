"""Cell c00_34: the old village (mahala) between Ростов, Вълчо Георгиев and Дружба.

One-storey houses from the 1920s-1970s with big garden plots, garage cooperatives,
sheds and a shared green with the mapped trees. What the generic modules leave empty
here, because the map has no paths or fences:

- worn dirt paths from the street edge to every front door (the only "pavement"
  most of these houses ever had),
- concrete drive aprons from the road to the garage doors,
- desire lines across the big shared green between the diagonal streets,
- a few clothes lines in the back yards,
- benches under the old trees of the green (place()).

Everything follows ground(x, y); nothing in a traffic lane, nothing inside a building.
lod 0 only (a few thousand triangles); lod 1 gets nothing.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = .14               # above the worn-grass drapes of areas.py (.09-.115) and the apron (.08)
DRIVE_DZ = .082
SOIL_TINTS = ("#c2b291", "#b9a98a", "#c8b99b")
GRAVEL_TINTS = ("#d0cabd", "#c6c0b3")
CONCRETE = "#b6b2a9"
ROAD_KINDS = ("residential", "service", "unclassified", "tertiary", "living_street", "pedestrian")


def _roads():
    out = []
    for q in D.roads:
        if q["kind"] in ROAD_KINDS and not q.get("tunnel"):
            out.append(LineString([p[:2] for p in q["pts"]]))
    return out


def _allowed(sf, bld):
    """Ground a person may walk on: yards, grass, bare soil + a 1 m ring around each
    building (so the path reaches the wall over the concrete apron)."""
    parts = [sf[k] for k in ("yard", "grass", "bare", "industrial") if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(parts) if parts else shapely.Polygon()
    if bld is not None and not bld.is_empty:
        g = shapely.union_all([g, bld.difference(bld.buffer(-1.0))])
    return g


def _clip(line, allowed):
    """The parts of a line that stay on walkable ground; longest piece first."""
    hit = line.intersection(allowed)
    segs = [q for q in getattr(hit, "geoms", [hit]) if q.geom_type == "LineString" and q.length > 2.0]
    segs.sort(key=lambda q: -q.length)
    return segs


def _shade(hexc, f):
    v = [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in v)


def _ribbon_path(m, seg, w, mat, tint, dz, r, jitter=.45, allowed=None):
    """A worn path: 2-3 overlapping ribbons of slightly different width and tone, so the
    edge is irregular and the surface mottled instead of one flat strip of tape.
    Every sub-ribbon stays on walkable ground (allowed), never inside a building."""
    pts = np.array([list(seg.interpolate(t).coords[0]) for t in np.arange(0, seg.length + .01, 2.0)])
    n = None
    if len(pts) > 2:                                  # a worn path is never straight
        d = np.gradient(pts, axis=0); n = np.column_stack([-d[:, 1], d[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        off = np.zeros(len(pts))
        off[1:-1] = [r.uniform(-jitter, jitter) for _ in range(len(pts) - 2)]
        pts = pts + n * off[:, None]
    z = lambda x, y: ground(x, y) + dz
    for k in range(3):
        ww = w * r.uniform(.38, .55)
        pk = pts
        if n is not None:
            off_k = (k - 1) * w * .30 + r.uniform(-.08, .08)
            pk = pts + n * off_k
        if allowed is not None:
            pieces = _clip(LineString(pk), allowed)
            if not pieces or pieces[0].length < .5 * LineString(pk).length: continue
            pk = np.array(pieces[0].coords)
        if len(pk) < 2: continue
        m.ribbon(mat, [tuple(p) for p in pk], ww, z, color=_shade(tint, (.90, 1.0, 1.08)[k] * r.uniform(.97, 1.03)))


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "details")
    sf = surfaces(cell)
    bld = sf.get("building")
    allowed = _allowed(sf, bld)
    cb = cell_box(cell)
    roads = _roads()
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "yes")]
    garages = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("garage", "garages")]

    def edge_point(b, out=0.45):
        """A point just outside the wall at the middle of the street-facing edge."""
        e = b.main_edge()
        if not e: return None
        ring = b["ring"]; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
        n = np.asarray(e["normal"], dtype=float)
        return mid + n * out, mid, n

    # ---- worn paths to every front door
    for b in houses:
        ep = edge_point(b)
        if ep is None: continue
        door, mid, n = ep
        if not R.in_lane(door[0], door[1], 0):
            near = min(roads, key=lambda L: L.distance(Point(mid))) if roads else None
            if near is not None and near.distance(Point(mid)) < 70:
                t = near.interpolate(near.project(Point(mid)))
                seg = _clip(LineString([tuple(door), (t.x, t.y)]), allowed)
                if seg:
                    s = seg[0]
                    if s.length > 2.5:
                        mat, tint = ("soil", r.choice(SOIL_TINTS)) if r.random() < .65 else ("gravel", r.choice(GRAVEL_TINTS))
                        _ribbon_path(m, s, 1.0 + r.random() * .3, mat, tint, PATH_DZ, r, allowed=allowed)

    # ---- concrete drives to the garage doors
    for b in garages:
        ep = edge_point(b, .5)
        if ep is None: continue
        door, mid, n = ep
        near = min(roads, key=lambda L: L.distance(Point(mid))) if roads else None
        if near is None or near.distance(Point(mid)) > 45: continue
        t = near.interpolate(near.project(Point(mid)))
        seg = _clip(LineString([tuple(door), (t.x, t.y)]), allowed)
        for s in seg[:1]:
            if s.length > 2.0:
                _ribbon_path(m, s, 2.4 + r.random() * .5, "concrete", CONCRETE, DRIVE_DZ, r, jitter=.25, allowed=allowed)

    # ---- desire lines from the street edges to the middle of the shared green
    grass = sf.get("grass")
    if grass is not None and not grass.is_empty:
        big = max(getattr(grass, "geoms", [grass]), key=lambda g: g.area)
        c0 = tuple(np.round(np.array(big.centroid.coords[0]), 2))
        stops = []
        for L in roads:
            for t in np.arange(0, L.length, 12.0):
                p = L.interpolate(t)
                if 20 < math.dist((p.x, p.y), c0) < 85 and cb.distance(Point(p)) < 30:
                    stops.append((round(p.x, 2), round(p.y, 2)))
        drawn = 0
        for s0 in stops[::3][:14]:                     # ~36 m apart along each street
            # aim at a spot near the middle, spread sideways so the lines do not merge into one bundle
            d = np.array(c0) - np.array(s0); L = np.linalg.norm(d); d /= L
            tgt = tuple(np.round(np.array(c0) + np.array([-d[1], d[0]]) * r.uniform(-9, 9), 2))
            for s in _clip(LineString([s0, tgt]), grass.buffer(-1.0))[:1]:
                if s.length > 9 and drawn < 6:
                    _ribbon_path(m, s, 1.15 + r.random() * .3, "soil", r.choice(SOIL_TINTS), PATH_DZ, r, jitter=.3, allowed=allowed)
                    drawn += 1

    # ---- clothes lines in a few back yards
    for b in r.sample(houses, min(8, len(houses))):
        ep = edge_point(b)
        if ep is None: continue
        door, mid, n = ep
        c = np.asarray(Polygon(b["ring"]).centroid.coords[0])
        back = c - n * (math.dist(mid, c) + 3.2)          # behind the house, away from the street
        if not cb.contains(Point(back).buffer(3)): continue
        if R.in_lane(back[0], back[1], 1.0): continue
        if bld is not None and bld.contains(Point(back)): continue
        e = b.main_edge(); ring = b["ring"]; i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        d = np.array([q[0] - p[0], q[1] - p[1]]); d /= max(np.linalg.norm(d), 1e-9)
        zg = ground(back[0], back[1])
        a = back - d * 2.1; bpt = back + d * 2.1
        for q2 in (a, bpt):
            if bld is not None and bld.contains(Point(q2)): continue
            m.box("wood", (q2[0], q2[1], zg + 1.05), (.07, .07, 2.1), color="#8b765e")
        za, zb = ground(*a), ground(*bpt)
        top = [(a[0], a[1], za + 2.0), ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2, min(za, zb) + 1.82), (bpt[0], bpt[1], zb + 2.0)]
        m.tube("metal_dark", top, .012, sides=4, caps=False)


def place(cell):
    """Benches under the old trees of the shared green."""
    r = rng(cell, "benches")
    sf = surfaces(cell)
    grass = sf.get("grass")
    if grass is None or grass.is_empty: return
    big = max(getattr(grass, "geoms", [grass]), key=lambda g: g.area)
    if big.area < 600: return
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and big.contains(Point(p["x"], p["y"]))]
    houses = [Polygon(b["ring"]).buffer(4) for b in D.in_cell("buildings", cell)]
    n = 0
    for t in trees:
        if n >= 4: break
        x, y = t["x"], t["y"]
        if any(h.contains(Point(x, y)) for h in houses): continue
        if R.in_lane(x, y, 1.5): continue
        a = r.uniform(0, 2 * math.pi)
        bx, by = x + math.cos(a) * 2.2, y + math.sin(a) * 2.2
        if not big.contains(Point(bx, by)) or R.in_lane(bx, by, 1.0): continue
        if any(h.contains(Point(bx, by)) for h in houses): continue
        n += 1
        yield "furniture/bench", round(bx, 2), round(by, 2), round(ground(bx, by) + .04, 2), \
            round(math.degrees(math.atan2(y - by, x - bx)), 1), 1.0