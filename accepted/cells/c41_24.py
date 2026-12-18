"""c41_24 - east part of the Сухата река estate: бл.100 (1971 panel slab), two 6-floor
blocks, two kindergartens, garages and the old house row along Бързия.

Hand-made details on top of the shared ground modules:
  - worn desire-lines (dirt) from every mapped door towards the nearest paved path
  - small worn paving pads in front of the stairwell entrances of the big blocks
  - benches, bins and bike racks at the entrances and kindergartens (place)
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

def _clip(g, box):
    return g.intersection(box) if g is not None and not g.is_empty else g

# ---- colours (all muted) ----------------------------------------------------
SOIL_TINT = ["#cdd2d6", "#c2c7ca", "#d7dadb"]          # dirt tints: worn earth, only slightly cooled
PAD_COL = ["#c9c5ba", "#c2beb4", "#cecabf"]            # worn entrance paving
BLOCKS = ("w166927536", "w315552559", "w315552555")    # the 6-8 floor blocks get entrance pads
KINDERG = ("w1553398475", "w166928740")

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0, "carriageway": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(S, x, y):
    """surface class covering a point, like the props modules do"""
    pt = Point(x, y)
    for k in _BLOCK:
        g = S.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in S.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _doors(b):
    """(x, y, nx, ny) 1.2 m out from the wall for every mapped entrance; ring is CCW."""
    R = b.ring
    out = []
    for en in b.get("entrances") or []:
        i, at = en.get("edge"), en.get("at")
        if i is None or at is None or not isinstance(i, int) or i >= len(R): continue
        p, q = R[i], R[(i + 1) % len(R)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 0.5 or at > L: continue
        t = at / L
        nx, ny = dy / L, -dx / L                        # outward normal of a CCW edge
        out.append((p[0] + dx * t + nx * 1.2, p[1] + dy * t + ny * 1.2, nx, ny))
    return out


def _front(b, paved):
    """the point of the outline closest to the paved network + its outward normal"""
    if paved is None or paved.is_empty: return None
    best, bd = None, 1e18
    R = b.ring
    for i in range(len(R)):
        p, r = R[i], R[(i + 1) % len(R)]
        seg = LineString([p, r])
        d = paved.distance(seg)
        if d < bd:
            bd = d
            w = nearest_points(paved, seg)[1]
            t = nearest_points(seg, paved)[1]
            best = (t.x, t.y, w, d, i)
    if best is None or bd > 60: return None
    x, y, w, d, i = best
    p, r = R[i], R[(i + 1) % len(R)]
    dx, dy = r[0] - p[0], r[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L
    if (w.x - x) * nx + (w.y - y) * ny < 0: nx, ny = -nx, -ny     # normal towards the path
    return x + nx * 1.2, y + ny * 1.2, nx, ny, d


def _desire_lines(m, cell, S, r, box):
    """dirt ribbons from doors to the nearest paved path, stopping at the carriageway"""
    parts = [S.get(k) for k in ("path_paved", "pavement") if S.get(k) is not None]
    parts = [p for p in parts if not p.is_empty]
    if not parts: return
    target = shapely.union_all(parts)
    road = S.get("carriageway")
    for b in D.in_cell("buildings", cell):
        if b.get("kind") in ("warehouse", "garages", "shed", "grandstand"): continue
        doors = _doors(b)
        if not doors:
            f = _front(b, target)
            doors = [(f[0], f[1], f[2], f[3])] if f else []
        for x, y, nx, ny in doors:
            if b["id"] in BLOCKS:
                # cross-path from the stair door out into the yard towards the parking
                ln = 10.0 + 8.0 * r.random()
                rib = LineString([(x, y), (x + nx * ln, y + ny * ln)]).buffer(0.7 + 0.25 * r.random(),
                                                                              cap_style=2, join_style=2)
                if road is not None and not road.is_empty:
                    rib = rib.difference(road.buffer(0.4))
                rib = _clip(rib, box)
                for p in shapely.get_parts(rib):
                    if p.geom_type != "Polygon" or p.area < 0.6: continue
                    m.drape("soil", p, 0.10, 4, r.choice(SOIL_TINT))
            q = nearest_points(Point(x, y), target)[1]
            d = math.hypot(q.x - x, q.y - y)
            if not (2.5 < d < 55): continue
            rib = LineString([(x, y), (q.x, q.y)]).buffer(0.5 + 0.3 * r.random(),
                                                     cap_style=2, join_style=2)
            if road is not None and not road.is_empty:
                rib = rib.difference(road.buffer(0.4))
            rib = _clip(rib, box)
            for p in shapely.get_parts(rib):
                if p.geom_type != "Polygon" or p.area < 0.6: continue
                if not p.intersects(Point(x, y).buffer(1.4)): continue   # only the door half
                m.drape("soil", p, 0.10, 4, r.choice(SOIL_TINT))


def _entrance_pads(m, cell, S, r, box):
    """worn paving pads in front of the stairwell doors of the big blocks"""
    paved = [S.get(k) for k in ("path_paved", "pavement") if S.get(k) is not None]
    paved = [p for p in paved if not p.is_empty]
    have = shapely.union_all(paved) if paved else None
    for b in D.in_cell("buildings", cell):
        if b["id"] not in BLOCKS: continue
        for x, y, nx, ny in _doors(b):
            tx, ty = -ny, nx                            # along the wall
            ring = [(x + tx * u + nx * v, y + ty * u + ny * v)
                    for u, v in ((-1.8, -1.6), (1.8, -1.6), (1.8, 1.2), (-1.8, 1.2))]
            pad = shapely.Polygon(ring)
            if have is not None: pad = pad.difference(have.buffer(0.05))
            pad = _clip(pad, box)
            if pad.is_empty or pad.area < 1.0: continue
            for p in shapely.get_parts(pad):
                if p.geom_type == "Polygon" and p.area > 0.8:
                    m.drape("paving_slab", p, 0.13, 4, r.choice(PAD_COL))


def build(cell, m, lod):
    S = surfaces(cell)
    box = cell_box(cell).buffer(1.5)
    r = rng(cell, "detail")
    if lod == 0:
        _desire_lines(m, cell, S, r, box)
        _entrance_pads(m, cell, S, r, box)
    else:
        _desire_lines(m, cell, S, rng(cell, "detail1"), box)


# ------------------------------------------------------------------ props
def place(cell):
    S = surfaces(cell)
    parts = [S.get(k) for k in ("path_paved", "pavement") if S.get(k) is not None]
    parts = [p for p in parts if not p.is_empty]
    paved = shapely.union_all(parts) if parts else None

    def spot(x, y, want):
        """first standing spot at/around (x, y) on a surface class in `want`, out of lanes"""
        for off in (0.0, 0.6, 1.2, 1.8, 2.4):
            for a in range(0 if off == 0 else 8):
                xx = x + off * math.cos(a * math.pi / 4)
                yy = y + off * math.sin(a * math.pi / 4)
                c = _cls(S, xx, yy)
                if c in want and not RO.in_lane(xx, yy, .25):
                    return xx, yy, float(ground(xx, yy)) + _DZ.get(c, 0.06)
        return None

    for b in D.in_cell("buildings", cell):
        doors = _doors(b)
        if not doors and paved is not None:
            f = _front(b, paved)
            doors = [(f[0], f[1], f[2], f[3])] if f else []
        if not doors: continue
        rb = rng(b["id"], "furn")
        if b["id"] in BLOCKS:
            # benches and bins at every second stairwell, bike racks at two of them
            for k, (x, y, nx, ny) in enumerate(doors):
                rot = math.degrees(math.atan2(ny, nx)) + rb.uniform(-5, 5)
                if k % 2 == 0:
                    s = spot(x + nx * 1.6, y + ny * 1.6, ("pavement", "path_paved", "grass", "yard", "path_unpaved"))
                    if s: yield "furniture/bench_iron", s[0], s[1], s[2], rot, 0.95 + 0.1 * rb.random()
                if k % 3 == 1:
                    s = spot(x + nx * 1.1, y + ny * 1.1, ("pavement", "path_paved", "grass", "yard"))
                    if s: yield "furniture/bin_steel", s[0], s[1], s[2], rot, 1.0
            for k in (1, len(doors) - 2):
                if k < 0 or k >= len(doors): continue
                x, y, nx, ny = doors[k]
                s = spot(x + nx * 2.6, y + ny * 2.6, ("pavement", "path_paved", "grass", "yard"))
                if s: yield "furniture/bike_rack", s[0], s[1], s[2], math.degrees(math.atan2(ny, nx)) + rb.uniform(-8, 8), 1.0
        elif b["id"] in KINDERG:
            # a bench and a bin at the kindergarten gate, facing the yard
            x, y, nx, ny = doors[0]
            s = spot(x + nx * 2.0, y + ny * 2.0, ("pavement", "path_paved", "grass", "yard", "playground"))
            if s:
                yield "furniture/bench", s[0], s[1], s[2], math.degrees(math.atan2(ny, nx)), 1.0
                s2 = spot(x + nx * 3.2, y + ny * 3.2, ("pavement", "path_paved", "grass", "yard"))
                if s2: yield "furniture/bin_steel", s2[0], s2[1], s2[2], 0.0, 1.0
        elif b.get("kind") in ("house", "apartments", "retail", "service"):
            # one bin near the door of the smaller blocks
            x, y, nx, ny = doors[0]
            s = spot(x + nx * 1.2, y + ny * 1.2, ("pavement", "path_paved", "grass", "yard"))
            if s: yield "furniture/bin_steel", s[0], s[1], s[2], 0.0, 1.0