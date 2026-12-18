"""Cell c40_-21: the new villa estate off Банишка река / Кална река (built 2000-2009).
The generic modules already lay the street, the pavement, the young street trees and the
garden fences.  What is still missing here: the concrete aprons in front of the two garage
blocks, the worn gravel paths from the pavement gates to the front doors, the old 1948 house
and its kitchen garden (beds, low wire fence, clothes line) at the village end of the estate,
the gravel yard by the shed, and a bench or two where the street trees make a pocket of shade.
Nothing stands in a traffic lane or inside a footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces

APRON_Z = 0.13          # concrete apron: same level as the pavement it is driven over
PATH_Z = 0.08           # worn gravel over the 0.06 grass, a little sunk in
BED_Z = 0.08            # soil of the kitchen beds
GARAGE_DOORS = [        # (wall p, wall q, outward normal) of the shutter walls
    ((6254.8, -5748.1), (6258.6, -5743.8), (0.748, -0.663)),    # w440410914, Банишка река side
    ((6243.2, -5620.2), (6245.9, -5617.2), (0.744, -0.669)),    # w440410824, Кална река side
]
SHED = (6290.0, -5659.8)                       # w440410865, yard it stands in
OLD_HOUSE = "w440410816"                        # the one 1948 house: village core of the estate
BENCHES = [                                    # x, y, facing angle deg (towards the trees)
    (6322.0, -5613.5, 23.0),
    (6247.5, -5644.0, 88.0),
]
CLOTH = ("#8fa0ad", "#b0766a", "#7f8a80", "#c9c2b4")
SOIL = ("#8a7357", "#93795c", "#7d6a50")


def _clip(g, box, sf):
    """Keep a patch inside the cell and off the carriageway."""
    g = g.intersection(box)
    for k in ("carriageway", "tram_bed"):
        if sf.get(k) is not None:
            g = g.difference(sf[k].buffer(0.15))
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


def _aprons(m, lod, box, sf):
    r = rng("c40_-21", "apron")
    for p, q, n in GARAGE_DOORS:
        g = Polygon([p, q, (q[0] + 3.6 * n[0], q[1] + 3.6 * n[1]), (p[0] + 3.6 * n[0], p[1] + 3.6 * n[1])])
        g = _clip(g, box, sf)
        if g is None:
            continue
        m.drape("concrete", g, APRON_Z, 2, "#b3aea2")
        m.drape("concrete", LineString([p, q]).buffer(0.9, cap_style=1), APRON_Z + 0.02, 2, "#a8a49a")
        if lod == 0:
            _patches(m, LineString([p, q]), r, ("#aaa69c", "#bcb7aa"), APRON_Z)


def _door_paths(m, lod, box, sf):
    """Worn gravel from the pavement gate to the front door, where the garden fence lets out."""
    pav = sf.get("pavement")
    if pav is None:
        return
    r = rng("c40_-21", "path")
    hp = [Polygon(b.ring) for b in D.buildings if b.cell == "c40_-21"]
    made = 0
    for b in D.buildings:
        if b.cell != "c40_-21" or made >= 12:
            continue
        e = b.main_edge() or {}
        i = e.get("i")
        if i is None:
            continue
        R = b.ring
        p, q = R[i], R[(i + 1) % len(R)]
        nrm = (e.get("normal") or (0, 0))
        if math.hypot(*nrm) < 1e-6:
            continue
        d = Point((p[0] + q[0]) / 2 + nrm[0] * 1.2, (p[1] + q[1]) / 2 + nrm[1] * 1.2)
        if not (3.0 < pav.distance(d) < 16.0):
            continue
        if pav.geom_type == "Polygon":
            t = pav.exterior.interpolate(pav.exterior.project(d))
        else:
            g = min(pav.geoms, key=lambda q: q.exterior.distance(d))
            t = g.exterior.interpolate(g.exterior.project(d))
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


def _village_garden(m, lod, box, sf):
    """The 1948 house keeps its kitchen garden: soil beds, a low wire fence on the back
    side and a clothes line strung between two poles."""
    b = D.by_id[OLD_HOUSE]
    r = rng("c40_-21", "garden")
    plot = Polygon(b.ring).buffer(8.5).intersection(box)
    for k in ("carriageway", "pavement"):
        if sf.get(k) is not None:
            plot = plot.difference(sf[k])
    for h in D.buildings:
        if h.id != OLD_HOUSE:
            plot = plot.difference(Polygon(h.ring).buffer(0.4))
    if plot.is_empty:
        return
    cx, cy = Point(b.centre).coords[0]
    n = (0.744, -0.669)                              # outward normal of the street-side wall
    u = (0.669, 0.744)                               # along the street
    # three kitchen beds behind the house, rows parallel to the street
    for k in range(3):
        ox, oy = cx - n[0] * (3.0 + 2.3 * k), cy - n[1] * (3.0 + 2.3 * k)
        bed = Polygon([(ox - 3.0 * u[0] - 0.55 * n[0], oy - 3.0 * u[1] - 0.55 * n[1]),
                       (ox + 3.0 * u[0] - 0.55 * n[0], oy + 3.0 * u[1] - 0.55 * n[1]),
                       (ox + 3.0 * u[0] + 0.55 * n[0], oy + 3.0 * u[1] + 0.55 * n[1]),
                       (ox - 3.0 * u[0] + 0.55 * n[0], oy - 3.0 * u[1] + 0.55 * n[1])])
        bed = bed.intersection(plot)
        if bed.is_empty or bed.area < 4:
            continue
        m.drape("soil", bed, BED_Z, 2, r.choice(SOIL))
        for off in (-0.36, 0.0, 0.36):                        # furrows so it reads as tilled rows
            fur = Polygon([(ox + s * 2.8 * u[0] + (off + w * 0.13) * n[0], oy + s * 2.8 * u[1] + (off + w * 0.13) * n[1])
                           for s, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            m.drape("soil", fur, BED_Z + 0.015, 2, "#6f5b43")
    # low wire fence along the plot edge farthest from the house
    chain = list(plot.exterior.coords)
    runs = []
    cur = []
    for p in chain:
        if math.dist(p, (cx, cy)) > 6.5:
            cur.append(p)
        else:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
    if len(cur) > 1:
        runs.append(cur)
    if lod == 0:
        for cur in runs:
            ls = LineString(cur)
            if ls.length < 3:
                continue
            nn = max(2, int(ls.length / 2.5))
            top = []
            for k in range(nn + 1):
                q = ls.interpolate(ls.length * k / nn)
                z = ground(q.x, q.y)
                m.tube("metal_dark", [(q.x, q.y, z - .05), (q.x, q.y, z + 1.05)], .03, 5, "#6d7073")
                top.append((q.x, q.y, z))
            for h in (.35, .65, .95):
                m.tube("metal_dark", [(x, y, z + h) for x, y, z in top], .012, 4, "#8a8d8f")
    # clothes line beside the beds, behind the house, clear of the fence ring
    gx = cx - n[0] * 4.0 + u[0] * 4.6
    gy = cy - n[1] * 4.0 + u[1] * 4.6
    if plot.contains(Point(gx, gy)):
        x0, y0 = gx - 1.8 * u[0], gy - 1.8 * u[1]
        x1, y1 = gx + 1.8 * u[0], gy + 1.8 * u[1]
        z0, z1 = ground(x0, y0), ground(x1, y1)
        for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
            m.tube("metal", [(x, y, z - .05), (x, y, z + 2.1)], .035, 6, "#8a8d8f")
        m.tube("metal_dark", [(x0, y0, z0 + 2.05), (x1, y1, z1 + 2.05)], .012, 4, "#77756c")
        if lod == 0:
            for k in range(3):
                t = .25 + k * .25
                x = x0 + (x1 - x0) * t
                y = y0 + (y1 - y0) * t
                z = z0 + (z1 - z0) * t + 2.0
                m.quad("fabric", (x, y, z), (x + .5 * u[0] - .35 * n[0], y + .5 * u[1] - .35 * n[1], z - .02),
                       (x + .45 * u[0] - .35 * n[0], y + .45 * u[1] - .35 * n[1], z - .8),
                       (x - .05 * u[0], y - .05 * u[1], z - .78), r.choice(CLOTH))


def _shed_yard(m, box, sf):
    g = _clip(Polygon([ (SHED[0] + dx * 3.2, SHED[1] + dy * 3.2) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), box, sf)
    if g is not None:
        m.drape("gravel", g, .05, 2, "#c8bda6")


def build(cell, m, lod):
    box = SBox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    _aprons(m, lod, box, sf)
    _door_paths(m, lod, box, sf)
    _village_garden(m, lod, box, sf)
    _shed_yard(m, box, sf)


def place(cell):
    r = rng("c40_-21", "place")
    # cars nose-in to the two garage blocks
    for p, q, n in GARAGE_DOORS:
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        u = ((q[0] - p[0]) / math.dist(p, q), (q[1] - p[1]) / math.dist(p, q))
        for k, off in enumerate((0.0, 2.9)):
            x = mid[0] + n[0] * 1.9 + u[0] * off
            y = mid[1] + n[1] * 1.9 + u[1] * off
            z = ground(x, y) + APRON_Z
            yield "vehicles/" + r.choice(("hatch", "logan", "suzuki", "compact")), x, y, z, math.degrees(math.atan2(-n[1], -n[0])), 1.0
    # benches in the pockets of shade the street trees make, bins beside them
    for x, y, a in BENCHES:
        z = ground(x, y)
        yield "furniture/bench_iron", x, y, z, a, 1.0
        yield "furniture/bin_steel", x + 1.6 * math.cos(math.radians(a + 90)), y + 1.6 * math.sin(math.radians(a + 90)), z, 0, 1.0
    # waste containers where the unpaved track to the wood leaves the street
    for x, y in ((6346.0, -5793.0), (6349.0, -5790.5)):
        yield "furniture/container_green", x, y, ground(x, y), 20, 1.0