"""c11_25 (blk 145/145А/145Б, the Slivnitsa frontage: Търговски комплекс Западен парк,
the Русе office, shops): worn paths from the staircases to the footpaths and the pitch,
street furniture on the mall and office frontage.

Everything is placed from the real surfaces: paths only on yard/grass, props checked
against lanes, buildings and kerbs.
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
    pts = [(x0, y0)]
    for _ in range(int(max_len)):
        x, y = x0 + nx * len(pts), y0 + ny * len(pts)
        if not free.contains(Point(x, y)): break
        pts.append((x, y))
    return pts


def _front_pts(sf, b, off=2.6):
    """points on the pavement/yard in front of street-facing edges: (x, y, angle_deg)"""
    ring, E = b["ring"], {e["i"]: e for e in b.get("edges") or []}
    out = []
    for i, e in E.items():
        if e.get("party", 0) > .5 or e.get("road") is None: continue
        rd = e.get("road_dist")
        if rd is not None and rd > 16: continue
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        nx, ny = e.get("normal") or (0.0, 0.0)
        n = max(1, int(e["len"] // 8))
        for k in range(n + 1):
            t = k / n
            bx, by = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            for d in (off, off + 1.2, off + 2.4, off + 3.6, off + 4.8):
                x, y = bx + nx * d, by + ny * d
                c = _cls(sf, x, y)
                if c in ("pavement", "path_paved", "yard", "grass", "playground", "pitch", "parking"):
                    out.append((x, y, math.degrees(math.atan2(-nx, -ny))))
                    break
    return out


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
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
            pts = _walk(free, x0, y0, nx, ny, 22 + r.random() * 20)
            if len(pts) < 4: continue
            ex, ey = pts[-1]
            best, bl = None, 1e9
            for t in targets:
                tp = t.representative_point()
                d = math.hypot(tp.x - ex, tp.y - ey)
                if d < bl and d < 32: best, bl = t, d
            if best is not None and bl > 4:
                tp = best.representative_point()
                ux, uy = (tp.x - ex) / bl, (tp.y - ey) / bl
                line = LineString([pts[-1], (ex + ux * bl, ey + uy * bl)])
                cut = line.intersection(best.buffer(2.0))
                if not cut.is_empty: pts += list(shapely.get_coordinates(cut))
            worn.append(LineString(pts).buffer(r.uniform(.7, 1.05), cap_style=2))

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

    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    # the mall frontage on Slivnitsa: bins, a bike rack, a bench under the windows
    mall = by.get("w539742479")
    if mall is not None:
        fp = _front_pts(sf, mall, 3.0)
        for k, p in enumerate(fp):
            rot = p[2]
            if k % 3 == 0: add("furniture/bin_steel", p[0], p[1], rot, ("pavement", "path_paved", "yard", "grass"))
        if len(fp) > 2:
            p = fp[len(fp) // 2]
            add("furniture/bike_rack", p[0], p[1], rot=0, want=("pavement", "path_paved", "yard"))
    # the Русе office: bins by its two doors, bike rack on the Русе side
    off = by.get("w540519278")
    if off is not None:
        for d in _doors(off)[:3]:
            add("furniture/bin_steel", d[0] + d[2] * 1.8 + d[3] * 1.6, d[1] + d[3] * 1.8 - d[2] * 1.6,
                math.degrees(math.atan2(d[3], d[2])), ("pavement", "path_paved", "yard", "grass"))
        fp = [p for p in _front_pts(sf, off, 3.0)]
        if fp: add("furniture/bike_rack", fp[0][0], fp[0][1], 0, ("pavement", "path_paved"))
    # the panel blocks: a bin beside each staircase
    for bid in ("w167325316", "w167325314", "w167325315"):
        b = by.get(bid)
        if b is None: continue
        for d in _doors(b)[::2]:
            add("furniture/bin_steel", d[0] + d[2] * 1.9 + d[3] * 2.1, d[1] + d[3] * 1.9 - d[2] * 2.1,
                math.degrees(math.atan2(d[3], d[2])))
    # a bench by the pitch, bins by the shops of the small strip
    for x, y, rot in [(428, 3457, 90), (442, 3444, 270)]:
        add("furniture/bench", x, y, rot, ("grass", "yard", "pavement"))
    for bid in ("w315990254", "w256587476"):
        b = by.get(bid)
        if b is None: continue
        fp = _front_pts(sf, b, 2.4)
        if fp: add("furniture/bin_steel", fp[0][0], fp[0][1], fp[0][2], ("pavement", "path_paved", "yard"))
    return out