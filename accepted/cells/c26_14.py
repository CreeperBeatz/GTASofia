"""c26_14: the dense brick quarter between бул. Васил Левски, Ген. Гурко and the
Karavelov / Parensov / Venelin side streets. Courtyard life: worn gravel paths
between the gates, concrete entrance pads, benches and bins on the Gurko
pavement, a bollard row in front of the long block at Левски 82.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "flowerbed": .06, "parking": 0.0, "carriageway": 0.0, "building": 0.0}
_OPEN = ("pavement", "path_paved", "cycleway", "grass", "yard", "wood", "path_unpaved")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def build(cell, m, lod):
    """entrance pads and courtyard paths; farther views: nothing (it reads the same)"""
    if lod > 0: return
    sf = surfaces(cell)

    # ---- concrete pads at the doors that face open ground
    pads = 0
    for b in D.in_cell("buildings", cell):
        if pads >= 26: break
        R = b["ring"]
        for e in b.get("entrances", []):
            if pads >= 26: break
            i = e.get("edge")
            if i is None or i >= len(R): continue
            ed = next((x for x in b["edges"] if x["i"] == i), None)
            if ed is None or ed["party"] > .5: continue
            ln = LineString([R[i], R[(i + 1) % len(R)]])
            if ln.length < 2: continue
            p = ln.interpolate(min(max(e.get("at", ln.length / 2), 1.0), ln.length - 1.0))
            nx, ny = ed["normal"]
            k = None
            for off in (1.2, 1.8, 2.5, 3.2):
                x, y = p.x + nx * off, p.y + ny * off
                k = _cls(sf, x, y)
                if k in _OPEN: break
            if k not in _OPEN or RO.in_lane(x, y, 1.5): continue
            z = float(ground(x, y)) + _DZ[k]
            ang = math.degrees(math.atan2(ny, nx))
            m.box("paving_slab", (x, y, z + .01), (2.0, 1.3, .10), rot=ang, color="#c9c4b8")
            pads += 1

    # ---- worn gravel paths through the big courts, connecting the gates
    _walk(sf, m, [(3462, 1316), (3520, 1312), (3570, 1318)], 2.4)
    _walk(sf, m, [(3516, 1260), (3512, 1310), (3518, 1372)], 2.2)
    _walk(sf, m, [(3420, 1252), (3448, 1262), (3478, 1258)], 2.0)
    _walk(sf, m, [(3540, 1290), (3560, 1310), (3585, 1330)], 2.0)


def _walk(sf, m, pts, width):
    """a worn path: keep only the stretches that stand on open ground"""
    line = LineString(pts)
    n = max(2, int(line.length))
    run = []
    for i in range(n + 1):
        q = line.interpolate(line.length * i / n)
        k = _cls(sf, q.x, q.y)
        if k in _OPEN and not RO.in_lane(q.x, q.y, width / 2 + .6): run.append((q.x, q.y, k))
        else:
            _flush(m, run, width); run = []
    _flush(m, run, width)


def _flush(m, run, width):
    if len(run) < 3: return
    z = float(ground(run[0][0], run[0][1])) + _DZ[run[0][2]] + .03
    m.ribbon("gravel", [(x, y) for x, y, _ in run], width, z, color="#a39578")


def _road_line(width, kind, box):
    for rr in D.roads:
        if rr["kind"] != kind or abs(rr["width"] - width) > .6: continue
        if LineString(rr["pts"]).intersects(box): return LineString(rr["pts"])
    return None


def place(cell):
    """benches and bins on the Ген. Гурко pavement; bollards before бул. Васил Левски 82"""
    box = cell_box(cell)
    sf = surfaces(cell)
    g = rng(cell, "place")

    ln = _road_line(16.1, "tertiary", box.buffer(30)) or _road_line(16.1, "secondary", box.buffer(30))
    if ln is not None:
        seg = ln.intersection(box.buffer(4))
        if not seg.is_empty:
            L = LineString(seg.coords)
            n = max(1, int(L.length // 45))
            for i in range(n + 1):
                t = (i + .5) / (n + 1)
                p = L.interpolate(L.length * t)
                d = L.interpolate(min(L.length, L.length * t + 1)).coords[0]
                dx, dy = d[0] - p.x, d[1] - p.y
                nl = math.hypot(dx, dy) or 1
                px, py = -dy / nl, dx / nl
                for sgn in (1, -1):
                    x, y = p.x + px * sgn * 11.0, p.y + py * sgn * 11.0
                    if not box.buffer(6).contains(Point(x, y)): continue
                    if _cls(sf, x, y) not in ("pavement", "path_paved"): continue
                    rot = math.degrees(math.atan2(py * sgn, px * sgn))       # sitter looks at the street
                    yield "furniture/bench_iron", x, y, float(ground(x, y)) + .13, rot + g.uniform(-5, 5), 1.0
                    if g.random() < .5:
                        yield "furniture/bin_steel", x - px * sgn * 1.8, y - py * sgn * 1.8, float(ground(x, y)) + .13, g.uniform(0, 360), 1.0

    b = D.by_id["w299913856"]
    R = b["ring"]
    eds = [e for e in b["edges"] if "Левски" in (e.get("road") or "")]
    if not eds: return
    ed = max(eds, key=lambda e: e["len"])
    i = ed["i"]
    ln = LineString([R[i], R[(i + 1) % len(R)]])
    nx, ny = ed["normal"]
    n = int(ln.length // 4)
    for k in range(n + 1):
        p = ln.interpolate(ln.length * (.05 + .9 * k / max(1, n)))
        x, y = p.x + nx * 2.2, p.y + ny * 2.2
        if _cls(sf, x, y) in ("pavement", "path_paved"):
            yield "furniture/bollard", x, y, float(ground(x, y)) + .13, 0, 1.0