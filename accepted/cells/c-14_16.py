"""c-14_16: two houses and a shed on the forest edge (Suhodol east).
Mostly wood and grass — only small domestic traces: a worn path from each house
towards the street, a wood stack by the shed, bins and a bench under the trees."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces, Mesh, Wall, cell_box
from ks import roads as R

CELL = "c-14_16"
CB = cell_box(CELL)


def _geoms(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _free_zones():
    zone = CB.buffer(-1.0)
    S = surfaces(CELL)
    for k in ("building", "carriageway", "water", "tram_bed"):
        for g in _geoms(S.get(k)):
            zone = zone.difference(g.buffer(.4))
    lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                               for r in R.drivable() if R.line(r).intersects(CB.buffer(60))]
                              or [SBox(1e7, 1e7, 1e7 + 1, 1e7 + 1)])
    return zone, lanes


def _roads_near():
    out = []
    for r in R.drivable():
        ln = R.line(r)
        if ln.intersects(CB.buffer(160)):
            out.append((ln, r))
    return out


def _front_point(b, ln):
    """point on the building closest to the road."""
    p = Point(*b.centre)
    q = ln.interpolate(ln.project(p))
    # step halfway out of the building towards the road
    dx, dy = q.x - p.x, q.y - p.y
    L = math.hypot(dx, dy) or 1
    return Point(p.x + dx / L * 3.5, p.y + dy / L * 3.5), q


def _z(x, y, S):
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13)):
        for g in _geoms(S.get(k)):
            if g.contains(Point(x, y)):
                return ground(x, y) + dz
    return ground(x, y) + .07


def build(cell, m, lod):
    if cell != CELL:
        return
    r = rng(CELL, "lane")
    zone, lanes = _free_zones()

    if lod == 0:
        roads = _roads_near()
        S = surfaces(cell)
        # worn earthen paths from each house towards its nearest street,
        # only as far as the wood/grass, never through a building
        for b in D.in_cell("buildings", cell):
            if b.area < 30:
                continue
            ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(Point(*b.centre)))
            d, q = _front_point(b, ln)
            ln2 = LineString([d, q])
            # stop the path 1.5 m short of the carriageway
            end = ln2.intersection(ln.buffer(-1.8))
            if end is None or end.is_empty:
                end = ln2
            path = ln2.buffer(1.1, cap_style=1).intersection(zone)
            for part in _geoms(path):
                if part.area > 4:
                    m.drape("soil", part, .075, 2.5)

        # wood stack by the little shed (m1547121636): a tidy pile of logs
        shed = [b for b in D.in_cell("buildings", cell) if b.id == "m1547121636"]
        if shed:
            b = shed[0]
            poly = b.poly()
            # find a clear strip on one side of the shed
            cands = []
            for a in range(0, 360, 45):
                for dist in (5.5, 7.5, 9.5):
                    x = b.centre[0] + dist * math.cos(math.radians(a))
                    y = b.centre[1] + dist * math.sin(math.radians(a))
                    p = Point(x, y)
                    if zone.contains(p) and not lanes.contains(p) and poly.distance(p) > 2.5:
                        cands.append((x, y, a))
            if cands:
                x, y, a = cands[len(cands) // 2]
                z = ground(x, y) + .05
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                for row in range(3):
                    for k in range(4 - (row % 2)):
                        off = (k - 1.5 + .5 * (row % 2)) * .36
                        px = x + off * -sa
                        py = y + off * ca
                        z0 = z + .17 + row * .3
                        m.tube("bark", [(px - .55 * ca, py - .55 * sa, z0), (px + .55 * ca, py + .55 * sa, z0)],
                               .17, 6, color=("#6e5637", "#7a603d", "#65503a")[(row + k) % 3])
                m.box("wood", (x, y, z + 1.08), (1.55, 1.3, .08), rot=a, color="#5d4a30")
    # lod 1: nothing


def place(cell):
    if cell != CELL:
        return
    r = rng(CELL, "props")
    S = surfaces(cell)
    zone, lanes = _free_zones()
    roads = _roads_near()

    def ok(x, y):
        p = Point(x, y)
        return zone.contains(p) and not lanes.contains(p)

    # ---- a wheelie bin beside each house door, one bench under a tree
    for b in D.in_cell("buildings", cell):
        ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(Point(*b.centre)))
        d, q = _front_point(b, ln)
        bx, by = d.x + r.uniform(-1, 1), d.y + r.uniform(-1, 1)
        if ok(bx, by):
            yield "furniture/bin_steel", bx, by, ground(d.x, d.y) + .07, r.uniform(0, 360), 1.0
            if r.random() < .5 and ok(bx + 3.5, by + 2.0):
                yield "furniture/bench_iron", bx + 3.5, by + 2.0, ground(d.x, d.y) + .07, r.uniform(0, 360), .95

    trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL]
    placed = 0
    for p in r.sample(trees, min(len(trees), 60)) if trees else []:
        x, y = p["x"], p["y"]
        for dx, dy in ((2.4, 0), (-2.4, 0), (0, 2.4), (0, -2.4)):
            bx2, by2 = x + dx, y + dy
            if not ok(bx2, by2):
                continue
            if not any(g.contains(Point(bx2, by2)) for g in _geoms(S.get("grass")) + _geoms(S.get("wood"))):
                continue
            placed += 1
            yield "furniture/bench_iron", bx2, by2, _z(bx2, by2, S), math.degrees(math.atan2(-dy, -dx)), .95 + .1 * r.random()
            break
        if placed >= 2:
            break