"""c49_02 - the panel-slab estate: six long point blocks around two playgrounds
and a car park. The shared modules lay the paving and the parking bays; this file
adds what feet and cars leave behind: the worn gravel tracks from every staircase
to the playgrounds, the parking and the bus stops, and a bench or two at the sand.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- what a worn track looks like here -----------------------------------------
GRAVEL = ("#c9c4ba", "#bfbab0", "#b5b0a6", "#ccc7bd")   # dry gravel, dust on top
GRAVEL_DZ = .125        # above every dry-grass patch the ground module lays (.115 max)
TRACK_W = (1.3, 1.8)    # width of a beaten track between two knees
TRACK_R = 62.0          # nobody walks further than this to a destination
PER_DEST = 3            # at most this many tracks wear into one spot

# surface heights above terrain, as in the ground modules
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "playground": .06, "pitch": .06, "flowerbed": .06,
       "grass": .06, "wood": .06, "yard": .06, "bare": .06, "industrial": .06,
       "parking": 0.0}
_ORDER = ("building", "carriageway", "parking", "path_paved", "pavement", "cycleway",
          "steps", "playground", "pitch", "path_unpaved", "water", "wood", "grass",
          "flowerbed", "yard", "bare", "industrial")


def _union(sf, *keys):
    gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _cls(x, y, sf):
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def _z(x, y, sf):
    return ground(x, y) + _DZ.get(_cls(x, y, sf) or "grass", .06)


def _enters(b, off=.55):
    """Door points of a building, pushed `off` metres out of the wall."""
    out, ring = [], b["ring"]
    for e in b.get("entrances") or []:
        i = int(e.get("edge", 0))
        p, q = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        t = min(max(float(e.get("at", 0.0)), 0.0), L)
        ed = (b.get("edges") or [{}] * len(ring))[min(i, len(b.get("edges") or []) - 1)]
        nx, ny = ed.get("normal") or (dy / L, -dx / L)
        out.append((p[0] + dx * t / L + nx * off, p[1] + dy * t / L + ny * off, nx, ny))
    return out


def _lines(g):
    if g.is_empty: return []
    gs = g.geoms if hasattr(g, "geoms") else [g]
    return [q for q in gs if q.geom_type == "LineString"]


def _worn(s, r, w):
    """A ragged-edged worn strip along a line: the width breathes +-35 cm so the
    edges are not a ruler line."""
    n = max(2, int(s.length / 2.0))
    pts = [s.interpolate(i / n, normalized=True) for i in range(n + 1)]
    left, right = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n)]
        dx, dy = b.x - a.x, b.y - a.y
        L = math.hypot(dx, dy) or 1.0
        half = w / 2 * (1.0 + r.uniform(-.35, .35))
        left.append((p.x - dy / L * half, p.y + dx / L * half))
        right.append((p.x + dy / L * half, p.y - dx / L * half))
    return Polygon(left + right[::-1])


def _tracks(m, cell, doors, dests, r):
    """Worn gravel tracks from doors to the courtyard destinations. The paved
    network is subtracted first: a track only exists where feet left the paving."""
    sf = surfaces(cell)
    bx = cell_box(cell)
    paved = _union(sf, "path_paved", "pavement")
    forb = _union(sf, "building", "carriageway", "parking", "playground", "pitch",
                  "water", "pavement", "path_paved", "path_unpaved", "steps",
                  "yard", "industrial")
    used = {}
    for (x0, y0, *_ ) in doors:
        for d, tx, ty in sorted((math.hypot(tx - x0, ty - y0), tx, ty) for tx, ty in dests):
            if d > TRACK_R or d < 6: continue
            if used.get((tx, ty), 0) >= PER_DEST: continue
            line = LineString([(x0, y0), (tx, ty)])
            seg = _lines(line.difference(paved)) if not paved.is_empty else [line]
            made = 0
            for s in seg:
                if s.length < 4: continue
                dx, dy = s.coords[-1][0] - s.coords[0][0], s.coords[-1][1] - s.coords[0][1]
                L = math.hypot(dx, dy) or 1.0
                j = r.uniform(-.10, .10) * L
                mx, my = (s.coords[0][0] + s.coords[-1][0]) / 2, (s.coords[0][1] + s.coords[-1][1]) / 2
                path = LineString([s.coords[0], (mx - dy / L * j, my + dx / L * j), s.coords[-1]])
                g = _worn(path, r, r.uniform(*TRACK_W)).intersection(bx).difference(forb)
                for p in (g.geoms if g.geom_type.startswith("Multi") else [g]):
                    if p.geom_type == "Polygon" and p.area > 1.5:
                        m.drape("gravel", p, GRAVEL_DZ, 2, r.choice(GRAVEL))
                        made += 1
            if made:
                used[(tx, ty)] = used.get((tx, ty), 0) + 1
                break


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "tracks")
    doors = []
    for bid in ("w224328948", "w16347844", "w16347825", "w16347856", "w16347792", "w16347863"):
        doors += _enters(D.by_id[bid])
    dests = [(8113.0, -1102.0),         # the big playground between the slabs
             (8164.0, -1009.0),         # the small one at the south end
             (8184.0, -1088.0),         # the car park
             (8157.2, -1180.2),         # the waste containers
             (8023.7, -1081.0),         # the two bus stops
             (8029.9, -1110.9),
             (8134.8, -1037.9)]         # the recycling bells
    _tracks(m, cell, doors, dests, r)


def place(cell):
    """Benches at the sand of the big playground, a bin and a bike rack at the slabs."""
    sf = surfaces(cell)
    r = rng(cell, "props")
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=playground": continue
        poly = Polygon(a["ring"], a.get("holes") or ())
        if poly.is_empty or poly.area < 150: continue
        x0, y0, x1, y1 = poly.bounds
        got = 0
        ys = []
        for fy in (-4.5, 4.5, -3.0, 3.0, -6.0, 6.0):  # benches on the west edge
            if got >= 2: break
            x, y = x0 - 1.3, (y0 + y1) / 2 + fy
            if _cls(x, y, sf) not in ("grass", "yard", "bare"): continue
            if R.in_lane(x, y, .4): continue
            if any(abs(y - yy) < 3.0 for yy in ys): continue   # never two in a row
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, 0.0, 1.0   # look east at the sand
            ys.append(y)
            got += 1
    # a bin where the long slab's middle staircase meets the track to the parking
    door = _enters(D.by_id["w16347825"])[2]
    dx, dy = 8184.0 - door[0], -1088.0 - door[1]
    L = math.hypot(dx, dy) or 1.0
    x, y = door[0] + dx / L * 2.4, door[1] + dy / L * 2.4
    if _cls(x, y, sf) not in ("building", "carriageway", "parking") and not R.in_lane(x, y, .3):
        yield "furniture/bin_steel", x, y, _z(x, y, sf), math.degrees(math.atan2(-dy, -dx)), 1.0
    # bike racks by the first staircase of the tall slab to the west
    door = _enters(D.by_id["w16347844"])[0]
    x, y = door[0] + door[2] * 1.6, door[1] + door[3] * 1.6
    if _cls(x, y, sf) not in ("building", "carriageway", "parking") and not R.in_lane(x, y, .3):
        yield "furniture/bike_rack", x, y, _z(x, y, sf), math.degrees(math.atan2(door[3], door[2])), 1.0