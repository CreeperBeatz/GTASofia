"""c17_27 - ж.к. Банишора residential core: towers бл.22/24/26 + panels бл.25/27.

Hand-made details: worn dirt paths from every block entrance to the street and a
courtyard link between the towers, a clothes-drying rack in the courtyard, soil
planting beds at two entrances. Props: benches + bins at entrances, picnic tables
by the pitch, waste containers by the sheds.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads, cell_box

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
HOME = ["w166929353", "w166929538", "w166929696", "w166929619", "w166929773"]


class _Site:
    """surface lookup for one cell (same idea as props/furniture.py)"""
    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c or self.cls(x, y), 0.0)


def _roadlines(cell, kinds):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in kinds and len(r.get("pts") or []) > 1:
            out.append(shapely.LineString(r["pts"]))
    return out


def _entrance(bid, roadlines, off=3.5):
    """(point, facing deg) just outside the wall closest to the nearest road."""
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(ring)
    if not poly.exterior.is_ccw:
        ring = ring[::-1]; poly = Polygon(ring)
    c = poly.centroid
    rl = LineString(ring + [ring[0]])
    best, bd = None, 1e18
    for g in roadlines:
        e = nearest_points(rl, g)[1]
        d = e.distance(c)
        if d < bd:
            bd, best = d, e
    if best is None:
        return None
    dx, dy = best.x - c.x, best.y - c.y
    n = math.hypot(dx, dy) or 1.0
    return (best.x + dx / n * off, best.y + dy / n * off), math.degrees(math.atan2(dy, dx)), best


def _worn(m, S, box, p, q, w=1.6):
    """worn dirt ribbon from p to q on the terrain (dz above grass, below pavement),
    clipped to the cell and kept off carriageway, buildings and water"""
    g = LineString([p, q]).buffer(w / 2, cap_style=1, join_style=1)
    for k in ("carriageway", "tram_bed", "water", "building", "cut"):
        s = S.sf.get(k)
        if s is not None and not g.is_empty:
            g = g.difference(s)
    if not g.is_empty:
        g = g.intersection(box)
    if g.is_empty:
        return
    for part in (g.geoms if hasattr(g, "geoms") else [g]):
        if not part.is_empty:
            m.drape("soil", part, 0.09, 4, "#e6dfd2")


def build(cell, m, lod):
    rl = _roadlines(cell, ("residential", "tertiary", "service", "living_street"))
    S = _Site(cell)
    box = cell_box(cell)
    r = rng(cell, "paths")

    # worn paths: every home entrance -> street
    ent = {}
    for bid in HOME:
        e = _entrance(bid, rl)
        if not e:
            continue
        (px, py), ang, q = e
        if S.ok(px, py):
            ent[bid] = (px, py)
            _worn(m, S, box, (px, py), (q.x, q.y), 1.5)
    # courtyard link between the three towers (бл.22 - бл.24 - бл.26)
    t = [ent.get(b) for b in ("w166929353", "w166929538", "w166929696")]
    for a, b in zip(t, t[1:]):
        if a and b and S.ok((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
            _worn(m, S, box, a, b, 1.8)
    # pitch entrance -> nearest street
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "leisure=pitch":
            ring = [tuple(p[:2]) for p in a["ring"]]
            rl2 = LineString(ring + [ring[0]])
            g0, bd, best = None, 1e18, None
            for g in rl:
                e = nearest_points(rl2, g)[1]
                if e.distance(Point(ring[0])) < bd:
                    bd, best, g0 = e.distance(Point(ring[0])), e, g
            if best is not None:
                q = nearest_points(best, g0)[1]
                if S.ok(best.x, best.y):
                    _worn(m, S, box, (best.x, best.y), (q.x, q.y), 1.6)

    if lod > 0:
        return

    # clothes-drying rack in the courtyard between бл.25 and бл.27
    c1 = Point(1742, 3939); c2 = Point(1776, 3878)
    mx, my = (c1.x + c2.x) / 2 + 3, (c1.y + c2.y) / 2 + 2
    if S.ok(mx, my) and not roads.in_lane(mx, my, 1.5) and box.contains(Point(mx, my)):
        z = float(ground(mx, my))
        for sx in (-2, 2):
            for sy in (-1, 1):
                m.box("metal_dark", (mx + sx, my + sy, z + .8), (.07, .07, 1.6), color="#5c6165")
        for hgt in (1.15, 1.4, 1.65):
            m.tube("metal_dark", [(mx - 2, my - 1, z + hgt), (mx + 2, my - 1, z + hgt)], .012, 5, color="#5c6165")
            m.tube("metal_dark", [(mx - 2, my + 1, z + hgt), (mx + 2, my + 1, z + hgt)], .012, 5, color="#5c6165")
        # a few muted clothes on the middle line
        for i, col in enumerate(("#8d99a6", "#b0a08c", "#7d8f7a")):
            u = mx - 1.2 + i * 1.2
            m.tri("fabric", [(u, my - 1, z + 1.38), (u + .55, my - 1, z + 1.38), (u + .28, my - 1, z + .78)], color=col)


_OKCLS = ("pavement", "path_paved", "grass", "yard", "bare", "path_unpaved")


def _wall_spots(S, box, bid, rl):
    """(x, y, facing) for a bench along the wall nearest the road, plus a bin spot
    3 m further along the wall - both clear of lanes, buildings and the cell edge."""
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(ring + [ring[0]])
    c = poly.centroid
    best, bd = None, 1e18
    for g in rl:
        e = nearest_points(poly.boundary, g)[1]
        if e.distance(c) < bd:
            bd, best = e.distance(c), e
    if best is None:
        return []
    nx, ny = best.x - c.x, best.y - c.y
    n = math.hypot(nx, ny) or 1.0
    nx, ny = nx / n, ny / n
    tx, ty = -ny, nx
    spot = None
    for s in (-8, -5, 5, 8):
        for a in (2.0, 3.5, 5.5):
            x, y = best.x + nx * a + tx * s, best.y + ny * a + ty * s
            if not box.contains(Point(x, y)) or S.cls(x, y) not in _OKCLS:
                continue
            if roads.in_lane(x, y, .5) or roads.prop_blocks_lane("furniture/bench", x, y, 0, 1.0):
                continue
            spot = (x, y, math.degrees(math.atan2(ny, nx)))
            break
        if spot:
            break
    if not spot:
        return []
    out = [spot]
    x, y, ang = spot
    bx, by = x + tx * 3, y + ty * 3
    if box.contains(Point(bx, by)) and S.cls(bx, by) in _OKCLS and not roads.in_lane(bx, by, .5):
        out.append((bx, by, ang))
    return out


def place(cell):
    rl = _roadlines(cell, ("residential", "tertiary", "service", "living_street"))
    S = _Site(cell)
    box = cell_box(cell)
    r = rng(cell, "furniture")

    for bid in HOME:
        spots = _wall_spots(S, box, bid, rl)
        if not spots:
            continue
        x, y, ang = spots[0]
        yield "furniture/bench", x, y, S.z(x, y), ang, 1.0
        if len(spots) > 1:
            x, y, _ = spots[1]
            yield "furniture/bin_steel", x, y, S.z(x, y), r.uniform(0, 360), 1.0

    # picnic tables on the grass beside the pitch
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "leisure=pitch" and a["id"] == "w316551740":
            ring = [tuple(p[:2]) for p in a["ring"]]
            poly = Polygon(ring)
            c = poly.centroid
            for k, ang0 in ((0, 0), (1, 90)):
                px = c.x + (9 + k * 3) * math.cos(math.radians(ang0))
                py = c.y + (9 + k * 3) * math.sin(math.radians(ang0))
                if box.contains(Point(px, py)) and S.ok(px, py) and not poly.buffer(1).covers(Point(px, py)) \
                        and not roads.prop_blocks_lane("furniture/picnic_table", px, py, 0, 1.0):
                    yield "furniture/picnic_table", px, py, S.z(px, py), r.uniform(0, 180), 1.0

    # waste containers by the two industrial sheds: ray out from the centroid
    for bid, dirs in (("w395683679", ((1, .3), (.6, 1), (1, -.4))), ("w540525415", ((-1, -.3), (-.6, -1)))):
        b = D.by_id[bid]
        ring = [tuple(p[:2]) for p in b["ring"]]
        poly = Polygon(ring + [ring[0]])
        c = poly.centroid
        p = None
        for dx, dy in dirs:
            inter = poly.boundary.intersection(LineString([(c.x, c.y), (c.x + dx * 80, c.y + dy * 80)]))
            if inter.is_empty:
                continue
            pts = list(inter.geoms) if hasattr(inter, "geoms") else [inter]
            q = max(pts, key=lambda t: t.distance(c))
            n = math.hypot(dx, dy)
            px, py = q.x + dx / n * 3.5, q.y + dy / n * 3.5
            if box.contains(Point(px, py)) and S.ok(px, py) and not roads.prop_blocks_lane("furniture/container", px, py, 90, 1.0):
                p = (px, py)
                break
        if not p:
            continue
        for nm, sx, sy in (("furniture/container", 0, 0), ("furniture/container_green", 0, 2.8)):
            x, y = p[0] + sx, p[1] + sy
            if box.contains(Point(x, y)) and S.ok(x, y) and not roads.prop_blocks_lane(nm, x, y, 90, 1.0):
                yield nm, x, y, S.z(x, y), 90 + r.uniform(-6, 6), 1.0