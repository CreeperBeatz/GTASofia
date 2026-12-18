"""Cell c38_-21 (Simeonovo East, villa estate off 183-та / Дълбока река / Копаница).
The generic modules lay the street, pavements, street trees and the houses.  What is
missing here and gets added: worn gravel paths from the pavement gates to the front
doors, a concrete apron at the old cooperative warehouse on 183-та, gravel yards round
the sheds and garden huts, and a gravel court round the last 1940 house (its plot is
too tight for beds).  A bench or two where the street trees make shade on 183-та.
Nothing stands in a traffic lane or inside a footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces

APRON_Z = 0.13          # concrete apron: driven over, same level as the pavement
PATH_Z = 0.08           # worn gravel over the 0.06 grass, a little sunk in
YARD_Z = 0.07           # gravel yard round a shed, just over the grass
WAREHOUSE = "w440403656"            # old cooperative warehouse on 183-та
OLD_HOUSE = "w440411076"            # the one 1940 house: village core of the estate
SHEDS = ["w440410835", "w440411093", "w440403675", "w440410793"]
HUTS = ["w440410893", "w440410838", "w440410857"]     # tiny garden stores
# (x, y, facing deg) benches in the shade of a street tree, beside 183-та / Дълбока река
BENCHES = [(5843.4, -5722.6, 23.0), (5966.7, -5732.0, -43.0)]
GRAVEL = "#c8bda6"


def _clip(g, box, sf):
    """Keep a patch inside the cell and off the carriageway."""
    g = g.intersection(box)
    for k, pad in (("carriageway", 0.15), ("tram_bed", 0.15), ("pavement", 0.02)):
        if sf.get(k) is not None:
            g = g.difference(sf[k].buffer(pad))
    return g if not g.is_empty else None


def _patches(m, line, r, cols, dz, n=None):
    """A few darker / lighter pours on top of a fresh slab so it is not one clean sheet."""
    n = n or max(2, int(line.length / 12))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(1.0, 2.4)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        m.drape("concrete", Polygon(q), dz + 0.02, 2, r.choice(cols))


def _apron(m, lod, box, sf, p, q, n, depth, mat, col, patches=False):
    """A slab/apron standing out from a wall (p, q) along its outward normal n."""
    g = Polygon([p, q, (q[0] + depth * n[0], q[1] + depth * n[1]), (p[0] + depth * n[0], p[1] + depth * n[1])])
    g = _clip(g, box, sf)
    if g is None:
        return
    m.drape(mat, g, APRON_Z if mat == "concrete" else YARD_Z, 2, col)
    if lod == 0 and patches:
        _patches(m, LineString([p, q]), rng("c38_-21", "apron"), ("#aaa69c", "#bcb7aa"), APRON_Z)


def _yard(m, box, sf, bid, grow=3.2):
    """Gravel yard round a shed or hut: its footprint buffered, clear of roads and neighbours."""
    b = D.by_id[bid]
    g = Polygon(b.ring).buffer(grow, join_style=2)
    for h in D.buildings:
        if h.id != bid:
            g = g.difference(Polygon(h.ring).buffer(0.4))
    g = _clip(g, box, sf)
    if g is not None and g.area > 4:
        m.drape("gravel", g, YARD_Z, 2, GRAVEL)


def _door_paths(m, lod, box, sf):
    """Worn gravel from the pavement to the front door, where the garden lets out."""
    pav = sf.get("pavement")
    if pav is None:
        return
    r = rng("c38_-21", "path")
    hp = [Polygon(b.ring) for b in D.buildings if b.cell == "c38_-21"]
    pb = pav.boundary
    made = 0
    for b in D.buildings:
        if b.cell != "c38_-21" or made >= 10 or (b.kind or "") not in ("house", "yes", "apartments"):
            continue
        e = b.main_edge() or {}
        i = e.get("i")
        if i is None:
            continue
        R = b.ring
        p, q = R[i], R[(i + 1) % len(R)]
        nrm = e.get("normal") or (0, 0)
        if math.hypot(*nrm) < 1e-6:
            continue
        d = Point((p[0] + q[0]) / 2 + nrm[0] * 1.2, (p[1] + q[1]) / 2 + nrm[1] * 1.2)
        if not (3.0 < pb.distance(d) < 16.0):
            continue
        t = pb.interpolate(pb.project(d))
        line = LineString([(d.x, d.y), (t.x, t.y)])
        g = line.buffer(0.6, cap_style=1)
        for h in hp:
            g = g.difference(h)
        g = _clip(g, box, sf)
        if g is None or g.area < 1.0:
            continue
        m.drape("gravel", g, PATH_Z, 2, "#cfc4ac")
        if lod == 0 and r.random() < .7:
            m.drape("gravel", line.buffer(0.28, cap_style=1), PATH_Z + 0.02, 2, "#c2b69c")
        made += 1


def _edge(b, i):
    """The edge record with index i."""
    return next(e for e in (b.edges or []) if e["i"] == i)


def build(cell, m, lod):
    box = SBox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    _door_paths(m, lod, box, sf)
    # the warehouse on 183-та: concrete apron in front of its loading door (edge 5)
    b = D.by_id[WAREHOUSE]
    p, q = b.ring[5], b.ring[6]
    _apron(m, lod, box, sf, p, q, tuple(_edge(b, 5)["normal"]), 4.6, "concrete", "#b3aea2", patches=True)
    _yard(m, box, sf, WAREHOUSE, grow=4.5)
    for s in SHEDS:                                        # gravel yards round the sheds
        _yard(m, box, sf, s)
    for h in HUTS:                                         # small gravel pads at the garden stores
        if not lod:
            _yard(m, box, sf, h, grow=1.8)
    if not lod:
        _yard(m, box, sf, OLD_HOUSE, grow=2.6)             # gravel court round the 1940 house


def place(cell):
    # benches in the pockets of shade the street trees make, bins beside them
    for x, y, a in BENCHES:
        z = ground(x, y)
        yield "furniture/bench_iron", x, y, z, a, 1.0
        yield "furniture/bin_steel", x + 1.6 * math.cos(math.radians(a + 90)), y + 1.6 * math.sin(math.radians(a + 90)), z, 0, 1.0
    # a car or two nose-in on the warehouse apron, not on the street
    b = D.by_id[WAREHOUSE]
    p, q = b.ring[5], b.ring[6]
    n = tuple(_edge(b, 5)["normal"])
    u = ((q[0] - p[0]) / math.dist(p, q), (q[1] - p[1]) / math.dist(p, q))
    r = rng("c38_-21", "cars")
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    for off in (-2.8, 2.8):                                 # flanking the loading door, not in front of it
        x, y = mid[0] + n[0] * 2.5 + u[0] * off, mid[1] + n[1] * 2.5 + u[1] * off
        yield "vehicles/" + r.choice(("wagon", "logan", "compact")), x, y, ground(x, y) + APRON_Z, math.degrees(math.atan2(-n[1], -n[0])), 1.0