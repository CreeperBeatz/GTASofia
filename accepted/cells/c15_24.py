"""c15_24 - Centre / Vazrazhdane: a villa quarter of small pre-1975 houses with front
gardens, backyards, garage rows and sheds, cut by narrow one-way streets (Vrania,
Aldomirovska, Pernik, Pere Toshev, Gabar, Iliyo P. Iliev). Four 5-6 floor blocks
(1980-2008) stand on the bigger stretches of Vrania and Pere Toshev.

What the generic modules leave empty here, this file fills:
  - worn dirt/gravel paths from every house door and garage door across the garden
    to the pavement (the quarter has almost no mapped footways);
  - clothes lines in some backyards, a wash basin at the car wash edge;
  - a few benches by the trees near the apartment blocks and the parking.
All sizes in metres; heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c15_24"
PATH_W = 1.15              # worn garden path width
STEP = 0.25                # ray-march step
MAXREACH = 55.0
WALK = ("yard", "grass", "bare", "wood", "path_unpaved", "soil")
PAVE = ("pavement", "path_paved", "cycleway", "steps")
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "parking")
_SF = {}


def _sf(cell):
    if cell not in _SF:
        out = {}
        for k, v in surfaces(cell).items():
            if v is None or v.is_empty: continue
            shapely.prepare(v)          # speeds up the many contains() tests; return value is not the geometry
            out[k] = v
        _SF[cell] = out
    return _SF[cell]


def _cls(sf, x, y):
    """class of the surface at x, y ('' if none)."""
    for k in PAVE + BLOCK + WALK:
        g = sf.get(k)
        if g is not None and shapely.contains(g, Point(x, y)): return k
    return ""


def _door(b):
    """(x, y, nx, ny): a point 0.4 m in front of the front door and its outward normal."""
    ring = b["ring"]; n = len(ring)
    ed = b.get("entrances") or []
    if ed and ed[0].get("edge") is not None:
        i = ed[0]["edge"] % n; at = ed[0].get("at")
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        if at is None: at = L / 2
        at = min(max(at, .6), L - .6)
        x = p[0] + (q[0] - p[0]) * at / L; y = p[1] + (q[1] - p[1]) * at / L
    else:
        e = b.main_edge()
        if not e: return None
        i = e["i"] % n; p, q = ring[i], ring[(i + 1) % n]
        x = (p[0] + q[0]) / 2; y = (p[1] + q[1]) / 2
    dx, dy = ring[(i + 1) % n][0] - ring[i][0], ring[(i + 1) % n][1] - ring[i][1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L                       # ccw outline: outward normal
    return x + nx * .4, y + ny * .4, nx, ny


def _paths(cell, m, sf, r):
    """Worn path from each low building's door to the pavement / yard edge."""
    soil, gravel = [], []
    for b in D.in_cell("buildings", cell):
        if b["levels"] >= 3 or b["kind"] in ("retail",) or b["area"] < 25: continue
        d = _door(b)
        if not d: continue
        x, y, nx, ny = d
        hit = None; t = 0.0
        while t < MAXREACH:
            t += STEP
            px, py = x + nx * t, y + ny * t
            c = _cls(sf, px, py)
            if c in PAVE: hit = (px - nx * .8, py - ny * .8); break
            if c in BLOCK: hit = (px - nx * 1.2, py - ny * 1.2); break
        if hit is None: continue
        if math.dist((x, y), hit) < 1.0: continue
        strip = LineString([(x, y), hit]).buffer(PATH_W / 2, cap_style=2, join_style=2)
        strip = strip.intersection(unary_union([sf[k] for k in WALK if k in sf]))
        if strip.is_empty or strip.area < 1.5: continue
        (soil if r.random() < .65 else gravel).append(strip)
    # the ground modules drape grass at +6 cm (dry-worn cores up to +11.5 cm) and paving at
    # +13 cm, so a worn path has to sit just above them to be seen at all
    for strips, mat in ((soil, "soil"), (gravel, "gravel")):
        if not strips: continue
        m.drape(mat, unary_union(strips), .12 if mat == "soil" else .13, 2.0)


def _clotheslines(cell, m, sf, r):
    """Two steel poles and a wire in some backyards, away from the door side."""
    hs = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house",) and b["levels"] >= 1 and b["area"] >= 45]
    hs.sort(key=lambda b: b["id"])
    done = 0
    for b in hs:
        if done >= 9: break
        rr = rng(b["id"], "line")
        if rr.random() > .30: continue
        d = _door(b)
        if not d: continue
        cx = sum(p[0] for p in b["ring"]) / len(b["ring"]); cy = sum(p[1] for p in b["ring"]) / len(b["ring"])
        x, y, nx, ny = d
        # a spot behind the house, as far from the door wall as the plot allows
        px, py = cx - nx * 7.0, cy - ny * 7.0
        if not shapely.contains(unary_union([sf[k] for k in ("yard", "grass") if k in sf]), Point(px, py)): continue
        if any(shapely.contains(o.poly().buffer(.3), Point(px, py)) for o in D.in_cell("buildings", cell)): continue
        ang = math.atan2(ny, nx) + math.pi / 2 + rr.uniform(-.4, .4)      # line across the yard
        ca, sa = math.cos(ang), math.sin(ang)
        half = rr.uniform(2.2, 3.0)
        ends = [(px - ca * half, py - sa * half), (px + ca * half, py + sa * half)]
        seg = LineString(ends)
        # the whole line must stay clear of every building and of the traffic
        if any(shapely.intersects(seg, o.poly().buffer(.25)) for o in D.in_cell("buildings", cell)): continue
        if any(R.in_lane(qx, qy, .4) for qx, qy in ends): continue
        done += 1
        z = ground(px, py)
        for qx, qy in ends:
            m.tube("metal", [(qx, qy, z - .05), (qx, qy, z + 2.25)], .028, 5, "#8f9498")
        m.tube("metal_dark", [(ends[0][0], ends[0][1], z + 2.2), (ends[1][0], ends[1][1], z + 2.2)], .008, 4, "#565a5d")
        if rr.random() < .6:                                                # a second, lower line
            m.tube("metal_dark", [(px - ca * half * .8, py - sa * half * .8, z + 1.5), (px + ca * half * .8, py + sa * half * .8, z + 1.5)], .008, 4, "#565a5d")


def _wash(cell, m, sf, r):
    """The car wash on Iliyo P. Iliev: a concrete wash trough, a hose post and old tyres on our strip.
    The big canopy next door (c15_23) reaches over the cell border, so every prop is checked
    against the buildings of both cells before it is placed."""
    g = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=car_wash":
            g = Polygon(a["ring"])
    if g is None: return
    g = g.intersection(sbox(1200, 3200, 1400, 3400))
    if g.is_empty: return
    near = unary_union([b.poly().buffer(.35) for b in D.buildings if b.poly().intersects(sbox(1200, 3170, 1400, 3400))])
    props = [(0.0, 0.0, 1.0), (1.4, .6, .2), (-1.5, .5, .5)]                 # trough, hose post, tyres
    x0, y0, x1, y1 = g.bounds
    spot = None
    for yy in range(int(y0) + 1, int(y1)):                                    # scan the strip north to south
        for xx in range(int(x0) + 1, int(x1)):
            px, py = xx + .5, yy + .5
            if not shapely.contains(g, Point(px, py)): continue
            if any(shapely.distance(near, Point(px + dx, py + dy)) < rad for dx, dy, rad in props): continue
            if any(R.in_lane(px + dx, py + dy, .3) for dx, dy, _ in props): continue
            spot = (px, py); break
        if spot: break
    if spot is None: return
    x, y = spot
    z = ground(x, y)
    m.box("concrete", (x, y, z + .18), (1.6, .9, .36), 0, "#a9a49a")        # trough
    m.box("concrete", (x, y, z + .30), (1.3, .6, .12), 0, "#8f8b82")
    m.tube("metal", [(x + 1.4, y + .6, z), (x + 1.4, y + .6, z + 1.5)], .04, 6, "#7d8286")   # hose post
    tyre = [(.05, 0), (.33, 0), (.36, .09), (.33, .2), (.05, .2)]
    for k in range(2):                                                        # a stack of worn tyres
        m.revolve("rubber", tyre, (x - 1.5, y + .5, z + .02 + k * .19), 10, color="#3b3d3f", smooth=False)


def build(cell, m, lod):
    if lod: return                                                 # lod 1: nothing worth 2500 tris
    sf = _sf(cell)
    r = rng(cell, "details")
    _paths(cell, m, sf, r)
    _clotheslines(cell, m, sf, r)
    _wash(cell, m, sf, r)


def _z(x, y, sf):
    c = _cls(sf, x, y)
    return ground(x, y) + (.13 if c in PAVE else .06 if c in ("grass", "wood", "playground", "pitch", "flowerbed") else .02 if c == "path_unpaved" else 0.0)


def place(cell):
    """Benches by trees near the apartment blocks, the parking and the footway corner."""
    sf = _sf(cell)
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == CELL and (p.get("crown") or 6) >= 5]
    anchors = []
    for b in D.in_cell("buildings", cell):
        if b["levels"] >= 4: anchors.append((sum(p[0] for p in b["ring"]) / len(b["ring"]), sum(p[1] for p in b["ring"]) / len(b["ring"]), 26))
    for a in D.in_cell("areas", cell):
        if a["kind"] in ("amenity=parking", "landuse=grass"):
            ring = a["ring"]; anchors.append((sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring), 14))
    out = []
    for ax, ay, rad in anchors:
        near = sorted((t for t in trees if math.dist((t["x"], t["y"]), (ax, ay)) < rad), key=lambda t: math.dist((t["x"], t["y"]), (ax, ay)))
        for t in near:
            placed = False
            for ox, oy in ((1.6, .4), (-1.6, -.4), (.4, 1.6), (-.4, -1.6), (1.2, -1.2), (-1.2, 1.2)):
                bx = t["x"] + ox; by = t["y"] + oy                  # a step out of the crown
                # the bench belongs to the street, not to a fenced garden behind it
                if _cls(sf, bx, by) not in ("pavement", "path_paved"): continue
                if R.in_lane(bx, by, .4): continue
                if any(shapely.contains(o.poly().buffer(.5), Point(bx, by)) for o in D.in_cell("buildings", cell)): continue
                if any(math.dist((bx, by), (o[1], o[2])) < 8 for o in out): continue
                rot = math.degrees(math.atan2(ay - by, ax - bx)) + 180   # seat faces away from the tree
                out.append(("furniture/bench", round(bx, 2), round(by, 2), round(_z(bx, by, sf), 2), round(rot, 1), 1.0))
                placed = True
                break
            if placed: break
            if len(out) >= 8: return out
    return out