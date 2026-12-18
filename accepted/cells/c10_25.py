"""c10_25 (Sveta Troitsa, blk 146-150 / 313-315Б / tower 297): the worn paths between the
panel blocks, to the playground, the pitch and the parking; benches and bins at the staircases.

Everything is placed from the real surfaces: paths only on yard/grass that touch a block and
never on building / carriageway / pavement; props checked against lanes and buildings.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, kit
from ks.roads import in_lane

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "playground": .06, "pitch": .06, "industrial": .06}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon worn paths may cross (yards, grass, minus the roads)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial", "parking"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _doors(b):
    """[(x, y, nx, ny)] staircase doors pushed 0.9 m out along the edge normal."""
    ring, E = b["ring"], {e["i"]: e for e in b.get("edges") or []}
    out = []
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or i >= len(ring): continue
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        t = min(max((e.get("at") or L / 2) / L, .02), .98) if L > 0 else .5
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        n = E.get(i, {}).get("normal") or (0.0, 0.0)
        out.append((x + n[0] * .9, y + n[1] * .9, n[0], n[1]))
    return out


def _walk(free, x0, y0, nx, ny, max_len=42.0):
    """from (x0,y0) along (nx,ny) while the point stays on free ground; -> list of points"""
    pts = [(x0, y0)]
    step = 1.0
    for _ in range(int(max_len / step)):
        x, y = x0 + nx * step * (len(pts)), y0 + ny * step * (len(pts))
        if not free.contains(Point(x, y)): break
        pts.append((x, y))
    return pts


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    # where worn paths may end up: the paved footpath network, the pitch, the playground
    targets = []
    for k in ("path_paved", "pitch", "playground", "parking"):
        g = sf.get(k)
        if g is not None and not g.is_empty: targets += _polys(g)

    worn = []
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "apartments": continue
        r = rng(b.id, "paths")
        for (x0, y0, nx, ny) in _doors(b):
            if (nx, ny) == (0.0, 0.0): continue
            pts = _walk(free, x0, y0, nx, ny, 24 + r.random() * 20)
            if len(pts) < 4: continue
            # and, when a target is near the end, a worn link towards it
            ex, ey = pts[-1]
            best, bl = None, 1e9
            for t in targets:
                tp = t.representative_point()
                d = math.hypot(tp.x - ex, tp.y - ey)
                if d < bl and d < 34: best, bl = t, d
            if best is not None and bl > 4:
                tp = best.representative_point()
                ux, uy = (tp.x - ex) / bl, (tp.y - ey) / bl
                line = LineString([pts[-1], (ex + ux * bl, ey + uy * bl)])
                cut = line.intersection(best.buffer(2.0))
                if not cut.is_empty:
                    pts += list(shapely.get_coordinates(cut))
            worn.append(LineString(pts).buffer(r.uniform(.75, 1.15), cap_style=2))

    g = shapely.union_all(worn).intersection(free).intersection(box) if worn else shapely.Polygon()
    if not g.is_empty and g.area > 6:
        m.drape("soil", g, .09, 2.0)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and c != "parking" and not in_lane(x, y, .6) \
            and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    def add(name, x, y, rot=0, want=None, scale=1.0):
        if ok(x, y, want): out.append((name, x, y, z(x, y), rot, scale))

    # bins and a bike rack beside each staircase door (the estate's own habit)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "apartments": continue
        r = rng(b.id, "furn")
        ds = _doors(b)
        if not ds: continue
        for d in (ds[0], ds[len(ds) // 2]):
            x, y, nx, ny = d
            tx, ty = ny, -nx
            add("furniture/bin_steel", x + nx * 1.9 + tx * 2.1, y + ny * 1.9 + ty * 2.1, math.degrees(math.atan2(ny, nx)))
        if r.random() < .6:
            d = ds[len(ds) // 2]
            add("furniture/bike_rack", d[0] + d[2] * 2.4 - d[3] * 2.6, d[1] + d[3] * 2.4 + d[2] * 2.6, 20)
    # benches: the playground edge, the walk to the pitch, the parking corner
    for x, y, rot in [(243.5, 3446.5, 200), (235.5, 3439.5, 20), (217, 3552, 120),
                      (246, 3577, 20), (208, 3467, 300)]:
        add("furniture/bench", x, y, rot, ("grass", "yard", "pavement", "path_paved", "playground"))
    add("furniture/bin_steel", 241.5, 3581.5, 0, ("pavement", "path_paved", "parking", "yard"))
    # worn-path junctions get a bench now and then
    for x, y, rot in [(249, 3473, 300), (262, 3487, 120)]:
        add("furniture/bench", x, y, rot, ("grass", "yard"))
    return out