"""c51_-10 — the 7th kilometre service yard: Sofia Outlet Center and the Metro depot box,
the last old village houses of the former Бързалярица mahala on the grass strip, and the
paved apron between them. Detail the generic modules leave empty: the houses' gravel
yards with low wire fences, a clothes line and worn paths; a line of bollards keeping the
service road's parking apron clear along the road's south edge; bins and a bench at the
outlet's entrance walkway.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, Wall

CELL = "c51_-10"
BOLO_SPACING = 4.0            # m between bollards along the service road
BOLO_OFF = 0.7                # m south of the carriageway's south edge
PATH_REACH = 16.0             # m: a footway this close becomes the yard gate
CLOTHES = ((8577.2, -3502.5), (8580.6, -3502.5))   # posts in the pad's south lobe


def _free(cell):
    """Ground a person can walk on and a yard can be laid on: not road, not building."""
    s = surfaces(cell)
    parts = [s[k] for k in ("grass", "bare", "yard", "industrial") if k in s]
    return shapely.union_all(parts) if parts else Polygon()


def _z(x, y, cell):
    """Height a foot stands on: terrain + the surface the ground module drapes there."""
    s = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06), ("wood", .06),
                  ("parking", .0), ("industrial", .0), ("carriageway", .0), ("bare", .06)):
        g = s.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y)


def _wire_fence(m, ring, gate, post_gap=2.4, lod=0):
    """Low wire fence: steel posts, two rails; a 2 m gap left at `gate` (the yard gate)."""
    if ring is None or ring.is_empty:
        return
    coords = list(ring.exterior.coords) if ring.geom_type == "Polygon" else \
        [c for g in shapely.get_parts(ring) if g.geom_type == "Polygon" for c in g.exterior.coords]
    if len(coords) < 4:
        return
    segs = [(coords[i], coords[i + 1]) for i in range(len(coords) - 1)]
    for a, b in segs:
        a, b = Point(a), Point(b)
        L = a.distance(b)
        if L < .4:
            continue
        mid = LineString([a, b]).interpolate(.5)
        if gate is not None and mid.distance(gate) < 1.4:
            continue                                   # the gate opening
        n = max(1, round(L / post_gap))
        z0 = ground(mid.x, mid.y)
        w = Wall(a.coords[0], b.coords[0], z0, z0 + 1.05)
        for k in range(n + 1):
            u = min(L * k / n, L - .03)
            m.block("metal_dark", w, u - .03, 0, .06, 1.05, -.03, .03, "#6d6a66")
        for v in (.42, .82):
            m.block("metal_dark", w, .05, v, L - .1, .014, .0, .012, "#8b8781")


def _house_pad(m, cell, bid):
    """Gravel plot around one old village house; the pad is returned for the yard details."""
    b = D.by_id[bid]
    ring = Polygon(b["ring"])
    pad = ring.buffer(3.2, join_style=2).intersection(_free(cell)).intersection(cell_box(cell))
    if pad.is_empty or pad.area < 10:
        return None
    m.drape("gravel", pad, dz=.11, step=2, color="#bfb9ad")   # 3 cm over the worn path, 2+ over grass
    return pad


def _house_yard(m, cell, bid, pad):
    """Wire fence with a gate, worn soil path and (for the one-storey house) a clothes line."""
    ring = Polygon(D.by_id[bid]["ring"])
    s = surfaces(cell)
    gates = []
    for k in ("path_paved", "steps"):
        g = s.get(k)
        if g is None:
            continue
        for q in shapely.get_parts(g):
            if q.distance(ring) < PATH_REACH:
                gates.append(shapely.Point(q.representative_point()))
    if not gates:
        _wire_fence(m, pad.buffer(-.15), None)
        return
    gate = min(gates, key=lambda p: p.distance(ring.centroid))
    start = ring.exterior.interpolate(ring.exterior.project(gate))   # where the path leaves the house
    walk = LineString([start, gate])
    line = walk.buffer(.7, cap_style=2).intersection(_free(cell))
    if not line.is_empty:
        m.drape("soil", line, dz=.14, step=2)                 # the path people actually take
    cross = shapely.get_coordinates(walk.intersection(pad.buffer(-.15).boundary))
    gpt = Point(cross[0]) if len(cross) else gate
    _wire_fence(m, pad.buffer(-.15), gpt)
    if bid == "m2857616507":                            # the one-storey house keeps its clothes line
        (x0, y0), (x1, y1) = CLOTHES
        z = ground(x0, y0) + .11
        for x in (x0, x1):
            m.box("metal_dark", (x, y0, z + .6), (.05, .05, 1.2), 0, "#6d6a66")
        m.tube("metal_dark", [(x0, y0, z + 1.15), (x1, y1, z + 1.15)], .012, 4, "#9b968e")
        for k, col in enumerate(("#b9c4cc", "#c9b0a0")):
            a = x0 + .35 + k * 1.35
            m.quad("fabric", (a, y0, z + .35), (a + .8, y0, z + .35),
                   (a + .8, y0, z + 1.08), (a, y0, z + 1.08), color=col)


def build(cell, m, lod):
    pads = {bid: p for bid in ("w672492986", "m2857616507") if (p := _house_pad(m, cell, bid))}
    if lod:
        return                                           # lod 1: the yards read as plain gravel, nothing else
    for bid, pad in pads.items():
        _house_yard(m, cell, bid, pad)
    # bollards along the service road's south edge, keeping cars off the apron; gaps at footways
    s = surfaces(cell)
    road = s.get("carriageway")
    paths = shapely.union_all([s[k] for k in ("path_paved", "steps") if k in s]) if any(k in s for k in ("path_paved", "steps")) else Polygon()
    x = 8486.0
    while x <= 8562.0:
        ln = LineString([(x, -3600), (x, -3400)]).intersection(road) if road is not None else Polygon()
        if ln.is_empty:
            x += BOLO_SPACING
            continue
        ys = shapely.get_coordinates(ln)[:, 1]
        y = min(ys) - BOLO_OFF                           # south of the carriageway, on the apron
        if not paths.intersects(Point(x, y).buffer(1.6)):
            z = _z(x, y, cell)
            m.box("metal_dark", (x, y, z + .45), (.11, .11, .9), 0, "#70747a", bottom=False)
            m.box("metal", (x, y, z + .86), (.13, .13, .08), 0, "#9aa0a4")
        x += BOLO_SPACING


def place(cell):
    """Bins and a bench by the outlet's entrance walkway, shrubs at the old houses."""
    s = surfaces(cell)
    for x, y in ((8517.6, -3536.5), (8512.4, -3539.8)):
        yield "furniture/bin_steel", x, y, _z(x, y, cell), 20, 1.0
    yield "furniture/bench", 8520.4, -3530.6, _z(8520.4, -3530.6, cell), 118, 1.0
    for x, y, sc in ((8521.5, -3482.0, .9), (8534.6, -3496.4, 1.0), (8526.0, -3499.5, .8),
                     (8582.6, -3486.0, .9), (8571.0, -3499.6, .8)):
        yield "trees/shrub", x, y, _z(x, y, cell), 0, sc