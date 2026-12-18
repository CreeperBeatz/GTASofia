"""c55_-21: villa quarter between Vasil Peshev and Blana - old houses with gardens (1940s-70s),
small flat blocks, garage rows and sheds on the lanes, a wood strip on the west side.
Details here: worn gravel paths from the house gates to the street, gravel aprons in front of
the garages and sheds where cars pull in, a turning yard at the SE garage cluster, clothes
lines in the side yards, a bench by the lamp at the bend of Vasil Peshev, waste containers
at the garage clusters."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

HERE = "c55_-21"

# ------------------------------------------------------------------ helpers (copied, not imported)

def _poly(b):
    return shapely.Polygon(b["ring"])


def _on_pave(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return True
    return False


def _walk_out(mx, my, nx, ny, limit):
    """Follow the outward normal from a wall until the traffic lane starts; return the
    last free point just before it (or None when the lane is never reached)."""
    step, x, y, px, py = .5, mx + nx * .4, my + ny * .4, mx, my
    for _ in range(int(limit / step) + 2):
        if R.in_lane(x, y, .1):
            return px, py
        px, py, x, y = x, y, x + nx * step, y + ny * step
    return None


# ------------------------------------------------------------------ build

def build(cell, m, lod):
    if cell != HERE or lod > 0:
        return
    bx = D.cells[cell]["bounds"]
    inside = sbox(bx[0] + .4, bx[1] + .4, bx[2] - .4, bx[3] - .4)
    sf = surfaces(cell)
    bs = [b for b in D.in_cell("buildings", HERE)]
    bld = shapely.union_all([_poly(b) for b in bs])
    shapely.prepare(bld)
    free = inside.difference(bld)                       # ground that is not a building
    r = rng(cell, "details")

    _worn_paths(m, r, inside, sf, bld)
    _aprons(m, sf, free)
    _garage_yard(m, free)
    _clothes_lines(m, sf, inside, bld, r)


def _worn_paths(m, r, inside, sf, bld):
    """Dirt worn from the house gates to the street edge - the shortcuts people really take."""
    done = set()
    for b in sorted(bs_of(HERE), key=lambda b: b["id"]):
        if b["area"] > 380 or b.get("kind") in ("garages", "shed", "warehouse", "industrial", "garage"):
            continue
        for e in b["edges"]:
            if not e.get("road") or e.get("party", 0) > .5 or e["len"] < 3.5:
                continue
            if e.get("road_dist", 99) > 17:
                continue
            i = e["i"]
            R0, R1 = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            mx, my = (R0[0] + R1[0]) / 2, (R0[1] + R1[1]) / 2
            nx, ny = e["normal"]
            end = _walk_out(mx, my, nx, ny, 17)
            if not end:
                continue
            d = math.hypot(end[0] - mx, end[1] - my)
            if d < 1.6 or d > 16.5:
                continue
            key = (round(mx / 6), round(my / 6), round(nx, 1))
            if key in done:
                continue
            done.add(key)
            g = LineString([(mx, my), end]).buffer(.62, cap_style=2).intersection(inside)
            if g.is_empty or g.area < 2:
                continue
            m.drape(r.choice(["gravel", "soil", "gravel"]), g, dz=.08, step=2)


def bs_of(cell):
    return [b for b in D.in_cell("buildings", cell)]


def _aprons(m, sf, free):
    """Gravel pads in front of the garage and shed doors where cars pull in: the edge strip
    between the wall and whatever is there (yard, grass, pavement - never the carriageway)."""
    car = sf.get("carriageway")
    for b in bs_of(HERE):
        if b.get("kind") not in ("garage", "garages", "shed", "yes") or b["area"] > 200:
            continue
        for e in b["edges"]:
            if not e.get("road") or e.get("party", 0) > .5 or e["len"] < 2.5:
                continue
            if e.get("road_dist", 99) > 13:
                continue
            i = e["i"]
            p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            g = LineString([p, q]).buffer(2.1, cap_style=2).intersection(free)
            if car is not None:
                g = g.difference(car)
            g = g if not g.is_empty else None
            if g is None or g.area < 6:
                continue
            m.drape("gravel", g, dz=.05, step=2)


def _garage_yard(m, free):
    """The turning yard in front of the SE garage cluster (9372..9399, -5768..-5746)."""
    g = sbox(9371, -5767, 9399, -5745).intersection(free)
    if g.is_empty or g.area < 40:
        return
    m.drape("gravel", g, dz=.05, step=2.5)


def _clothes_lines(m, sf, inside, bld, r):
    """Clothes lines in the side yards between neighbouring houses: poles, a sagging wire,
    a few things on it."""
    cand = [b for b in bs_of(HERE) if b.get("kind") in ("house", "yes", "apartments") and b["area"] < 380]
    spots = []
    for i, a in enumerate(cand):
        for c in cand[i + 1:]:
            d = math.dist(a["centre"], c["centre"])
            if not 9 < d < 20:
                continue
            mx, my = (a["centre"][0] + c["centre"][0]) / 2, (a["centre"][1] + c["centre"][1]) / 2
            if not inside.contains(Point(mx, my)) or R.in_lane(mx, my, .6):
                continue
            if bld.contains(Point(mx, my)):
                continue
            k = ("pavement", "carriageway")
            if any(sf.get(n) is not None and sf[n].contains(Point(mx, my)) for n in k):
                continue
            spots.append((mx, my, math.degrees(math.atan2(c["centre"][1] - a["centre"][1], c["centre"][0] - a["centre"][0]))))
    spots.sort()
    for x, y, ang in spots[:3]:
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        z0 = ground(x, y)
        ends = []
        for s in (1, -1):
            px, py = x + ca * 2.4 * s, y + sa * 2.4 * s
            if R.in_lane(px, py, .4) or not inside.contains(Point(px, py)) or bld.contains(Point(px, py)):
                ends = None
                break
            m.tube("metal_dark", [(px, py, ground(px, py) - .1), (px, py, ground(px, py) + 2.25)], .035, 5, color="#4a463f")
            ends.append((px, py, ground(px, py) + 2.2))
        if not ends:
            continue
        (x1, y1, z1), (x2, y2, z2) = ends
        mid = ((x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2 - .18)
        m.tube("metal_dark", [(x1, y1, z1), mid, (x2, y2, z2)], .012, 4, color="#55504a")
        rr = rng(x, y, "laundry")
        for _ in range(rr.randrange(3, 6)):
            t = .15 + .7 * rr.random()
            px = x1 + (x2 - x1) * t
            py = y1 + (y2 - y1) * t
            pz = z1 + (z2 - z1) * t - .18
            h = rr.uniform(.55, .95)
            col = rr.choice(["#e8e4da", "#c9d4da", "#a8483a", "#565c61", "#d9c9a8", "#7a8f9c"])
            m.box("pvc", (px, py, pz - h / 2 - .06), (.06, rr.uniform(.5, .8), h), ang + 90, col)


# ------------------------------------------------------------------ props

def place(cell):
    if cell != HERE:
        return
    sf = surfaces(cell)
    bld = shapely.union_all([_poly(b) for b in bs_of(cell)])
    shapely.prepare(bld)

    def ok(x, y, gap=.3):
        if bld.contains(Point(x, y)) or R.in_lane(x, y, gap):
            return False
        return True

    z = lambda x, y: ground(x, y) + (.13 if _on_pave(sf, x, y) else .06)

    # bench on the pavement strip by the lamp at the bend of Vasil Peshev,
    # facing north-west across the road (rot = 90 - facing angle 140 deg)
    x, y, rot = 9312.3, -5694.4, 310.0
    if ok(x, y):
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
    # a bench at the edge of the wood strip on the west
    x, y = 9246.0, -5656.0
    if ok(x, y):
        yield "furniture/bench", x, y, z(x, y), 90, 1.0
    # waste containers at the two garage clusters
    for x, y, rot, n in ((9383.5, -5752.0, 115, "furniture/container"),
                         (9385.2, -5753.4, 115, "furniture/container_green"),
                         (9287.0, -5737.5, 20, "furniture/container")):
        if ok(x, y, .5):
            yield n, x, y, z(x, y), rot, 1.0
    yield "furniture/trashbag", 9382.4, -5753.6, z(9382.4, -5753.6), 140, 1.0
    # a bin by the big house on Blana
    x, y = 9291.0, -5629.5
    if ok(x, y):
        yield "furniture/bin_steel", x, y, z(x, y), 250, 1.0