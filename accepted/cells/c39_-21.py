"""Cell c39_-21 (Simeonovo East, villa estate off Дълбока река / Копаница / Кална река).
The generic modules lay the street, pavements, street trees and the houses.  What is
missing here and gets added: worn gravel paths from the pavement gates to the front
doors, concrete door aprons at the two cooperative garage rows (on Дълбока река and on
the service road by Кална река), gravel yards round the sheds, and the 1953 house keeps
its kitchen garden at the back (soil beds, a low wire fence, a clothes line).  Two
benches where the street trees make shade on Кална река.  Nothing stands in a traffic
lane or inside a footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces

APRON_Z = 0.13          # concrete apron: driven over, same level as the pavement
PATH_Z = 0.08           # worn gravel over the 0.06 grass, a little sunk in
YARD_Z = 0.07           # gravel yard round a shed, just over the grass
BED_Z = 0.35            # the kitchen beds are raised boxes of soil, edge boards above the grass
GARAGE_A = ("w440411077", 5, 2.0)     # row on Дълбока река: shutter doors on edge 5
GARAGE_B = ("w440411080", 1, 2.2)     # row by the service road: doors on edge 1
OLD_HOUSE = "w440411097"              # the 1953 house: village core of the estate
SHEDS = ["m2607714208", "w440410827", "w440411095"]
BED_TH = 10.0              # the kitchen beds sit a little turned off the back axis,
                           # where the 1953 house's plot is free of the footprint
# (x, y, facing deg) benches in the shade of a street tree, beside Кална река
BENCHES = [(6102.8, -5752.0, 135.0), (6125.5, -5729.5, 135.0)]
CLOTH = ("#c9c2b4", "#aeb6bd", "#b9a8a0", "#d3cec2")
SOIL = ("#8a7357", "#93795c", "#7d6a50")
GRAVEL = "#c8bda6"


def _clip(g, box, sf):
    """Keep a patch inside the cell and off the carriageway and the pavement."""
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


def _apron(m, lod, box, sf, p, q, n, depth, mat, col):
    """A slab/apron standing out from a wall (p, q) along its outward normal n."""
    g = Polygon([p, q, (q[0] + depth * n[0], q[1] + depth * n[1]), (p[0] + depth * n[0], p[1] + depth * n[1])])
    g = _clip(g, box, sf)
    if g is None:
        return
    m.drape(mat, g, APRON_Z if mat == "concrete" else YARD_Z, 2, col)
    if lod == 0:                                      # threshold strip where the doors stand
        m.drape("concrete", LineString([p, q]).buffer(0.9, cap_style=1), APRON_Z + 0.02, 2, "#a8a49a")


def _yard(m, box, sf, bid, grow=3.2):
    """Gravel yard round a shed: its footprint buffered, clear of roads and neighbours."""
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
    r = rng("c39_-21", "path")
    hp = [Polygon(b.ring) for b in D.buildings if b.cell == "c39_-21"]
    pb = pav.boundary
    made = 0
    for b in D.buildings:
        if b.cell != "c39_-21" or made >= 12 or (b.kind or "") not in ("house", "yes", "apartments"):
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


def _garden(m, lod, box, sf):
    """The 1953 house keeps its kitchen garden: soil beds, a low wire fence on the back
    side and a clothes line strung between two poles."""
    b = D.by_id[OLD_HOUSE]
    r = rng("c39_-21", "garden")
    plot = Polygon(b.ring).buffer(8.5).intersection(box).difference(Polygon(b.ring).buffer(0.3))
    for k in ("carriageway", "pavement"):
        if sf.get(k) is not None:
            plot = plot.difference(sf[k])
    for h in D.buildings:
        if h.id != OLD_HOUSE:
            plot = plot.difference(Polygon(h.ring).buffer(0.4))
    if plot.is_empty:
        return
    cx, cy = Point(b.centre).coords[0]
    e = b.main_edge()
    n = tuple(e["normal"])                                 # outward normal of the street-side wall
    a = math.radians(BED_TH)                               # the free ground at the back sits a
    ca, sa = math.cos(a), math.sin(a)      # little turned off the back axis
    r2 = (-n[0] * ca + n[1] * sa, -n[0] * sa - n[1] * ca)  # (-n turned by BED_TH)
    u = (-r2[1], r2[0])                                    # along the beds
    for k in range(3):                                     # three kitchen beds behind the house
        ox, oy = cx + r2[0] * (3.0 + 2.3 * k), cy + r2[1] * (3.0 + 2.3 * k)
        bed = Polygon([(ox - 3.0 * u[0] - 0.55 * r2[0], oy - 3.0 * u[1] - 0.55 * r2[1]),
                       (ox + 3.0 * u[0] - 0.55 * r2[0], oy + 3.0 * u[1] - 0.55 * r2[1]),
                       (ox + 3.0 * u[0] + 0.55 * r2[0], oy + 3.0 * u[1] + 0.55 * r2[1]),
                       (ox - 3.0 * u[0] + 0.55 * r2[0], oy - 3.0 * u[1] + 0.55 * r2[1])])
        bed = bed.intersection(plot)
        if bed.is_empty or bed.area < 4 or lod:
            continue
        m.drape("soil", bed, BED_Z, 2, r.choice(SOIL))
    if lod == 0:                                           # low wire fence along the far plot edge
        chain = list(plot.exterior.coords) if plot.geom_type == "Polygon" else []
        cur = []
        for p in chain:
            if math.dist(p, (cx, cy)) > 6.5:
                cur.append(p)
            else:
                if len(cur) > 1:
                    _wire_fence(m, cur)
                cur = []
        if len(cur) > 1:
            _wire_fence(m, cur)
    gx = cx + r2[0] * 6.5                                  # clothes line beside the beds
    gy = cy + r2[1] * 6.5
    if plot.contains(Point(gx, gy)):
        _clothesline(m, lod, gx, gy, u)


def _wire_fence(m, pts):
    ls = LineString(pts)
    if ls.length < 3:
        return
    n = max(2, int(ls.length / 2.5))
    top = []
    for k in range(n + 1):
        q = ls.interpolate(ls.length * k / n)
        z = ground(q.x, q.y)
        m.tube("metal_dark", [(q.x, q.y, z - .05), (q.x, q.y, z + 1.05)], .03, 5, "#6d7073")
        top.append((q.x, q.y, z))
    for h in (.35, .65, .95):
        m.tube("metal_dark", [(x, y, z + h) for x, y, z in top], .012, 4, "#8a8d8f")


def _clothesline(m, lod, gx, gy, u, ln=3.6):
    x0, y0 = gx - ln / 2 * u[0], gy - ln / 2 * u[1]
    x1, y1 = gx + ln / 2 * u[0], gy + ln / 2 * u[1]
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("metal", [(x, y, z - .05), (x, y, z + 2.1)], .035, 6, "#8a8d8f")
    m.tube("metal_dark", [(x0, y0, z0 + 2.05), (x1, y1, z1 + 2.05)], .012, 4, "#77756c")
    if lod == 0:
        r = rng("c39_-21", "cloth")
        n = (-u[1], u[0])
        for k in range(3):
            t = .22 + k * .26
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = z0 + (z1 - z0) * t + 2.0
            m.quad("fabric", (x, y, z), (x + .5 * u[0] - .3 * n[0], y + .5 * u[1] - .3 * n[1], z - .02),
                   (x + .45 * u[0] - .3 * n[0], y + .45 * u[1] - .3 * n[1], z - .8),
                   (x - .05 * u[0], y - .05 * u[1], z - .78), r.choice(CLOTH))


def _edge(b, i):
    """The edge record with index i."""
    return next(e for e in (b.edges or []) if e["i"] == i)


def build(cell, m, lod):
    box = SBox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    _door_paths(m, lod, box, sf)
    for bid, i, depth in (GARAGE_A, GARAGE_B):             # door aprons at the two garage rows
        b = D.by_id[bid]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        _apron(m, lod, box, sf, p, q, tuple(_edge(b, i)["normal"]), depth, "concrete", "#b3aea2")
    for s in SHEDS:                                        # gravel yards round the sheds
        _yard(m, box, sf, s)
    _garden(m, lod, box, sf)


def place(cell):
    # benches in the pockets of shade the street trees make, bins beside them
    for x, y, a in BENCHES:
        z = ground(x, y)
        yield "furniture/bench_iron", x, y, z, a, 1.0
        yield "furniture/bin_steel", x + 1.6 * math.cos(math.radians(a + 90)), y + 1.6 * math.sin(math.radians(a + 90)), z, 0, 1.0