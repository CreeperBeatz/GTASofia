"""c08_-2 - the post-1997 low-rise quarter: rows of small 4-storey plaster blocks
(bl. 1-38, 100-275 m2) between Dimitar Podvarzachov, Vladimir Svintila and
Dzhoni Penkov, with the 5-10 storey shop-and-office blocks on Flora and
Zlatnite Mostove (bl. 63/64, Flora 1A/1B, banks, hotel).

build(): worn gravel footpaths from every block entrance straight out to the
         pavement, paved slabs in front of the shop doors.
place(): bins and benches at the entrances (the point data carries almost none
         here: 2 benches, 3 lamps for 39 buildings), bike racks by the shops,
         steel / concrete lamps along the streets.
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

# streets that get lamps here (name -> main street?)
_MAIN = {"Златните мостове", "Флора", "Димитър Подвързачов", "Владимир Свинтила",
         "Джони Пенков", "Димитър Воев", "Тери Пратчет"}


class _S:
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.box = cell_box(cell)
        self.cell = cell
        self.trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
        self.keep = [(p["x"], p["y"]) for p in D.points.get("light_pole", []) if p.get("cell") == cell]
        for kind in ("bench", "bin_steel", "bus_stop", "shelter"):
            self.keep += [(p["x"], p["y"]) for p in D.points.get(kind, []) if p.get("cell") == cell]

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
        """True when no tree trunk or existing furniture stands within r."""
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


def _poi_doors(b, cell):
    """Shop doors from the pois: point on its edge plus the outward normal.
    Doors whose edge falls in a neighbouring cell are skipped."""
    ring = _ring(b)
    poly = Polygon(ring)
    cx, cy = poly.centroid.x, poly.centroid.y
    bx = D.cells[cell]["bounds"]
    out = []
    for poi in b.get("pois") or ():
        i = poi.get("edge")
        if i is None or i + 1 >= len(ring): continue
        p, q = ring[i], ring[i + 1]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1.2: continue
        t = min(max(poi.get("at") or L * .5, .8), L - .8)
        x, y = p[0] + dx / L * t, p[1] + dy / L * t
        if not (bx[0] - 1.5 <= x <= bx[2] + 1.5 and bx[1] - 1.5 <= y <= bx[3] + 1.5): continue
        nx, ny = dy / L, -dx / L
        mx, my = p[0] + dx / L * L / 2, p[1] + dy / L * L / 2
        if (mx - cx) * nx + (my - cy) * ny < 0: nx, ny = -nx, -ny
        out.append(((x, y), (nx, ny), poi))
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
        if S.cls(x, y) in targets:
            end = s; break
        c = S.cls(x, y)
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
        shops = bool(b.get("pois"))
        got = _poi_doors(b, cell)
        if not got:
            ent = _entrance(b, D.cells[cell]["bounds"])
            if ent: got = [(ent[1], ent[0]["n"], None)]
        for (x, y), n, poi in got:
            _footpath(m, S, (x, y), n, 2.4 if shops else 2.0,
                      "paving_slab" if shops else "gravel",
                      dz=.085 if shops else .09, max_len=45.0 if shops else 55.0)


def place(cell):
    S = _S(cell)
    out = []

    def put(tag, x, y, rot, kinds=("pavement", "path_paved", "cycleway", "grass", "yard")):
        c = S.cls(x, y)
        if c not in kinds or roads.in_lane(x, y, .3): return False
        if not S.free(x, y, 1.6): return False
        out.append((tag, round(x, 2), round(y, 2), round(ground(x, y) + _DZ.get(c, .06), 2), round(rot, 1), 1.0))
        return True

    for b in _buildings(cell):
        pois = b.get("pois") or []
        r = rng(b["id"], "entrance")
        doors = _poi_doors(b, cell)
        if not doors:
            ent = _entrance(b, D.cells[cell]["bounds"])
            if ent: doors = [(ent[1], ent[0]["n"], None)]
        big_shop = any((p.get("kind") or "").split("=", 1)[-1] in
                       ("supermarket", "greengrocer", "kiosk", "mall", "department_store", "convenience")
                       for p in pois)
        for j, ((x, y), n, poi) in enumerate(doors):
            nx, ny = n
            px, py = -ny, nx                       # along the facade
            rot = math.degrees(math.atan2(ny, nx))          # facing the street
            s = 1 if r.random() < .5 else -1           # side of the door the kit stands on
            # bin just outside the door, to one side of the footpath
            if r.random() < (.75 if pois else .45):
                if not put("furniture/bin_steel", x + nx * 1.1 + px * s * 1.6, y + ny * 1.1 + py * s * 1.6, rot):
                    put("furniture/bin_steel", x + nx * 1.1 - px * s * 1.6, y + ny * 1.1 - py * s * 1.6, rot)
            # bench with the back to the wall, now and then
            if r.random() < (.4 if pois else .28):
                if not put("furniture/bench_iron", x + nx * 1.6 - px * s * 2.2, y + ny * 1.6 - py * s * 2.2, rot):
                    put("furniture/bench_iron", x + nx * 1.6 + px * s * 2.2, y + ny * 1.6 + py * s * 2.2, rot)
            # bike rack by the bigger shops
            if big_shop and j == 0:
                put("furniture/bike_rack", x + nx * 2.0 + px * s * 3.0, y + ny * 2.0 + py * s * 3.0,
                    rot + 90, kinds=("pavement", "path_paved", "grass", "yard"))
    # ---- street lamps: the data has 3 poles for this whole cell ----
    spacing = {"Златните мостове": 30.0, "Флора": 32.0, "Димитър Подвързачов": 32.0}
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
        main = name in ("Златните мостове", "Флора", "Димитър Подвързачов") or w >= 6.8
        tag = "lights/lamp_steel" if main else "lights/lamp_conc"
        sp = spacing.get(name, 34.0)
        s = 10.0
        while s <= ln.length - 8.0:
            p = ln.interpolate(s)
            a, bb = ln.interpolate(max(0, s - .5)), ln.interpolate(min(ln.length, s + .5))
            dx, dy = bb.x - a.x, bb.y - a.y
            dl = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / dl, dx / dl
            side = 1
            for cand in ((p.x + nx * (w / 2 + 1.7), p.y + ny * (w / 2 + 1.7)),
                         (p.x - nx * (w / 2 + 1.7), p.y - ny * (w / 2 + 1.7))):
                x, y = cand
                c = S.cls(x, y)
                if c not in ("pavement", "path_paved", "grass", "yard"): continue
                if roads.in_lane(x, y, .3): continue
                if any((kx - x) ** 2 + (ky - y) ** 2 < 12.0 ** 2 for kx, ky in S.keep): continue
                if not S.free(x, y, 1.0): continue
                rot = math.degrees(math.atan2(p.y - y, p.x - x))     # arm over the road
                out.append((tag, round(x, 2), round(y, 2), round(ground(x, y) + _DZ.get(c, .06), 2), round(rot, 1), 1.0))
                side = None
                break
            s += sp
    yield from out