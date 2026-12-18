"""c09_-2 - the 1980s brick co-op quarter: бл. 68 вх. А-Д and Флора 1Б-1Е in six
storeys around a planted courtyard (Флора парк 1/2, fountain, pool, two
playgrounds), plus the 2004-2010 additions (вх. Ж, З;И, 10Б, Green Hills) and
three construction sites on the east.

build(): worn gravel footpaths from every entrance out to the pavement, a paved
         ring around the courtyard fountain.
place(): bins and benches at the entrances, a bench by each playground facing
         the equipment, bike racks, steel lamps along the four streets (the
         point data has no lamps and no benches here at all).
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, roads, surfaces, cell_box

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "parking": .00}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
_PAVE = ("pavement", "path_paved", "cycleway")

_MAIN = {"Златните мостове", "Иван Кирков", "Цанко Лавренов", "Златю Бояджиев", "Флора"}


class _S:
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.box = cell_box(cell)
        self.cell = cell
        self.trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
        self.keep = [(p["x"], p["y"]) for p in D.points.get("light_pole", []) if p.get("cell") == cell]
        for kind in ("bench", "bin_steel", "bus_stop", "shelter"):
            self.keep += [(p["x"], p["y"]) for p in D.points.get(kind, []) if p.get("cell") == cell]
        self.blocked = shapely.union_all([self.sf[k] for k in _BLOCK if self.sf.get(k) is not None]) \
            if any(self.sf.get(k) is not None for k in _BLOCK) else None

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y, kinds=None):
        c = self.cls(x, y)
        if c in _BLOCK or roads.in_lane(x, y, .3): return False
        return kinds is None or c in kinds

    def free(self, x, y, r):
        for tx, ty in self.trees:
            if (tx - x) ** 2 + (ty - y) ** 2 < r * r: return False
        for kx, ky in self.keep:
            if (kx - x) ** 2 + (ky - y) ** 2 < 2.0 * 2.0: return False
        return True


def _ring(b):
    r = [tuple(p[:2]) for p in b["ring"]]
    if r[0] != r[-1]: r = r + [r[0]]
    return r


def _edges(b):
    ring = _ring(b)
    poly = Polygon(ring)
    cx, cy = poly.centroid.x, poly.centroid.y
    es = b.get("edges") or []
    rdist = {e["i"]: e.get("road_dist", 99) for e in es}
    party = {e["i"]: e.get("party", 0.0) for e in es}
    roadn = {e["i"]: e.get("road") for e in es}
    out = []
    for i in range(len(ring) - 1):
        p, q = ring[i], ring[i + 1]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1.2: continue
        nx, ny = dy / L, -dx / L
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if (mx - cx) * nx + (my - cy) * ny < 0: nx, ny = -nx, -ny
        out.append({"p": p, "d": (dx / L, dy / L), "n": (nx, ny), "L": L,
                    "rd": rdist.get(i, 99.0), "party": party.get(i, 0.0), "road": roadn.get(i)})
    return out, (cx, cy)


def _entrance(b, bx=None):
    """The street-side entrance: mid of the non-party edge nearest a named road,
    preferring edges whose mid lies inside this cell (blocks straddle borders)."""
    es, cen = _edges(b)
    free = [e for e in es if e["party"] <= .5]
    if not free: return None
    named = sorted([e for e in free if e["road"] and e["L"] >= 5], key=lambda e: (e["rd"], -e["L"]))
    named += [e for e in free if e not in named]
    for e in named:
        t = e["L"] * .5
        x, y = e["p"][0] + e["d"][0] * t, e["p"][1] + e["d"][1] * t
        if bx is not None and not (bx[0] - 1.5 <= x <= bx[2] + 1.5 and bx[1] - 1.5 <= y <= bx[3] + 1.5): continue
        return e, (x, y), cen
    e = named[0]
    t = e["L"] * .5
    return e, (e["p"][0] + e["d"][0] * t, e["p"][1] + e["d"][1] * t), cen


def _buildings(cell):
    """Buildings whose footprint touches this cell, own ones first: a block can
    straddle the border and only one half of it is seen from here."""
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0], bx[1], bx[2], bx[3])
    seen, out = set(), []
    for b in D.in_cell("buildings", cell):
        seen.add(b["id"]); out.append(b)
    for b in D.buildings:
        if b["id"] in seen: continue
        if shapely.intersects(Polygon(_ring(b)), box):
            seen.add(b["id"]); out.append(b)
    return out


def _footpath(m, S, door, nrm, width, mat, dz=.09, targets=_PAVE, max_len=55.0):
    """A worn strip from the door straight out until it meets one of targets.
    Skipped when it would cross a lane, a building or a tree trunk."""
    x0, y0 = door
    nx, ny = nrm
    x0 += nx * 1.0; y0 += ny * 1.0
    px, py = -ny, nx
    end = None
    s = 1.5
    while s <= max_len:
        x, y = x0 + nx * s, y0 + ny * s
        c = S.cls(x, y)
        if c in targets:
            end = s; break
        if c in _BLOCK: break
        s += .75
    if end is None or end < 2.5: return
    for shift in (0.0, width + .8, -(width + .8)):
        ox, oy = x0 + px * shift, y0 + py * shift
        e = end + 1.0
        quad = [(ox + px * width / 2, oy + py * width / 2),
                (ox + nx * e + px * width / 2, oy + ny * e + py * width / 2),
                (ox + nx * e - px * width / 2, oy + ny * e - py * width / 2),
                (ox - px * width / 2, oy - py * width / 2)]
        good = True
        for j in range(4):
            ax, ay = quad[j]; bx, by = quad[(j + 1) % 4]
            for t in (0.0, .25, .5, .75):
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                c = S.cls(x, y)
                if c in _BLOCK or roads.in_lane(x, y, .2): good = False; break
                if any((tx - x) ** 2 + (ty - y) ** 2 < 1.3 ** 2 for tx, ty in S.trees): good = False; break
            if not good: break
        if not good: continue
        g = Polygon(quad).intersection(S.box)
        if g.is_empty or g.area < 4: return
        m.drape(mat, g, dz=dz, step=3.0)
        return


def build(cell, m, lod):
    if lod > 0: return
    S = _S(cell)
    for b in _buildings(cell):
        if (b.get("levels") or 1) <= 1: continue          # the sheds get no door path
        ent = _entrance(b, D.cells[cell]["bounds"])
        if not ent: continue
        e, (x, y), _ = ent
        _footpath(m, S, (x, y), e["n"], 2.0, "gravel", dz=.09, max_len=55.0)
    # paved ring around the courtyard fountain
    for a in D.areas:
        if a.get("cell") != cell or a.get("kind") != "amenity=fountain": continue
        ring = [tuple(p[:2]) for p in a["ring"]]
        poly = Polygon(ring)
        ann = poly.buffer(3.2).difference(poly.buffer(.7))
        if S.blocked is not None: ann = ann.difference(S.blocked)
        g = ann.intersection(S.box)
        if g.is_empty or g.area < 6: continue
        m.drape("paving_slab", g, dz=.085, step=3.0)


def place(cell):
    S = _S(cell)
    out = []

    def put(tag, x, y, rot, kinds=("pavement", "path_paved", "cycleway", "grass", "yard", "playground")):
        c = S.cls(x, y)
        if c not in kinds or roads.in_lane(x, y, .3): return False
        if not S.free(x, y, 1.6): return False
        out.append((tag, round(x, 2), round(y, 2), round(ground(x, y) + _DZ.get(c, .06), 2), round(rot, 1), 1.0))
        return True

    for b in _buildings(cell):
        if (b.get("levels") or 1) <= 1: continue
        r = rng(b["id"], "entrance")
        ent = _entrance(b, D.cells[cell]["bounds"])
        if not ent: continue
        e, (x, y), _ = ent
        nx, ny = e["n"]
        px, py = -ny, nx
        rot = math.degrees(math.atan2(ny, nx))
        s = 1 if r.random() < .5 else -1
        if r.random() < .5:
            if not put("furniture/bin_steel", x + nx * 1.1 + px * s * 1.6, y + ny * 1.1 + py * s * 1.6, rot):
                put("furniture/bin_steel", x + nx * 1.1 - px * s * 1.6, y + ny * 1.1 - py * s * 1.6, rot)
        if r.random() < .3:
            if not put("furniture/bench_iron", x + nx * 1.6 - px * s * 2.2, y + ny * 1.6 - py * s * 2.2, rot):
                put("furniture/bench_iron", x + nx * 1.6 + px * s * 2.2, y + ny * 1.6 + py * s * 2.2, rot)
        if r.random() < .25:
            put("furniture/bike_rack", x + nx * 2.0 + px * s * 3.0, y + ny * 2.0 + py * s * 3.0, rot + 90,
                kinds=("pavement", "path_paved", "grass", "yard"))
    # a bench by each playground, facing the equipment
    for a in D.areas:
        if a.get("cell") != cell or a.get("kind") != "leisure=playground": continue
        poly = shapely.Polygon([tuple(p[:2]) for p in a["ring"]])
        bx, by = poly.exterior.coords[0]
        # stand on the outer side of the lowest corner, look back at the middle
        cx, cy = poly.centroid.x, poly.centroid.y
        dx, dy = cx - bx, cy - by
        dl = math.hypot(dx, dy) or 1.0
        x, y = bx - dx / dl * 1.6, by - dy / dl * 1.6
        put("furniture/bench_iron", x, y, math.degrees(math.atan2(dy, dx)))
    # two benches on the fountain ring, facing the water
    for a in D.areas:
        if a.get("cell") != cell or a.get("kind") != "amenity=fountain": continue
        poly = shapely.Polygon([tuple(p[:2]) for p in a["ring"]])
        cx, cy = poly.centroid.x, poly.centroid.y
        for ang in (35.0, 215.0):
            ar = math.radians(ang)
            x, y = cx + math.cos(ar) * 5.2, cy + math.sin(ar) * 5.2
            put("furniture/bench_iron", x, y, math.degrees(math.atan2(cy - y, cx - x)),
                kinds=("pavement", "path_paved", "grass", "yard"))
    # ---- street lamps: the data carries none for this cell ----
    spacing = {"Златните мостове": 30.0, "Иван Кирков": 32.0, "Цанко Лавренов": 32.0, "Златю Бояджиев": 36.0}
    for road in D.roads:
        if road.get("cell") != cell: continue
        t = road.get("tags") or {}
        name = t.get("name")
        if not name or name not in _MAIN: continue
        pts = road.get("pts")
        if not pts or len(pts) < 2: continue
        ln = LineString([tuple(p[:2]) for p in pts])
        if ln.length < 25: continue
        w = road.get("width") or 6.0
        main = name in ("Златните мостове", "Иван Кирков", "Цанко Лавренов")
        tag = "lights/lamp_steel" if main else "lights/lamp_conc"
        sp = spacing.get(name, 34.0)
        s = 10.0
        while s <= ln.length - 8.0:
            p = ln.interpolate(s)
            a, bb = ln.interpolate(max(0, s - .5)), ln.interpolate(min(ln.length, s + .5))
            dx, dy = bb.x - a.x, bb.y - a.y
            dl = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / dl, dx / dl
            for cand in ((p.x + nx * (w / 2 + 1.7), p.y + ny * (w / 2 + 1.7)),
                         (p.x - nx * (w / 2 + 1.7), p.y - ny * (w / 2 + 1.7))):
                x, y = cand
                c = S.cls(x, y)
                if c not in ("pavement", "path_paved", "grass", "yard"): continue
                if roads.in_lane(x, y, .3): continue
                if any((kx - x) ** 2 + (ky - y) ** 2 < 12.0 ** 2 for kx, ky in S.keep): continue
                if not S.free(x, y, 1.0): continue
                rot = math.degrees(math.atan2(p.y - y, p.x - x))
                out.append((tag, round(x, 2), round(y, 2), round(ground(x, y) + _DZ.get(c, .06), 2), round(rot, 1), 1.0))
                break
            s += sp
    yield from out