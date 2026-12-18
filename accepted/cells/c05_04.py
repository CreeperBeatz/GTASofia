"""Cell c05_04: the Бс-2-63 estate south of Пчела / north of the park strip.

build(): worn dirt desire-lines from every building entrance to the pavement,
         laid on the terrain so the yards stop looking unwalked.
place(): a few benches, bins and bike racks that are not in the map data but
         belong next to the park, the playgrounds and the Бурлекс entrance.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

GOAL = ("pavement", "path_paved", "path_unpaved", "parking", "grass", "yard", "playground")
HARD = ("building", "carriageway", "tram_bed", "water")


def _paths(cell, m, w=1.5):
    """dirt worn by feet: entrance -> nearest walkable surface, minus roads and buildings"""
    bx = D.cells[cell]["bounds"]
    sf = surfaces(cell)
    gs = [sf[k] for k in GOAL if sf.get(k) is not None and not sf[k].is_empty]
    hs = [sf[k] for k in HARD if sf.get(k) is not None and not sf[k].is_empty]
    if not gs:
        return
    goal = shapely.union_all(gs)
    hard = shapely.union_all(hs)
    segs = []
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        ring = b["ring"]
        for e in b.get("entrances") or []:
            i = e.get("edge")
            if i is None or i >= len(ring) - 1:
                continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1.5:
                continue
            t = min(max((e.get("at") or L / 2) / L, .06), .94)
            ex, ey = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L       # ring is CCW: outside is right
            sx, sy = ex + nx * .45, ey + ny * .45
            q2 = nearest_points(Point(sx, sy), goal)[1]
            if math.dist((sx, sy), (q2.x, q2.y)) > 55:
                continue
            segs.append(LineString([(sx, sy), (q2.x, q2.y)]))
    if not segs:
        return
    g = shapely.union_all([s.buffer(w / 2, cap_style=1) for s in segs])
    g = shapely.difference(g, hard).intersection(shapely.box(*bx))
    if g.is_empty or g.area < 1:
        return
    m.drape("soil", g, 0.02, step=2)


def build(cell, m, lod):
    if lod >= 1:
        return                                   # far away: the terrain colours are enough
    _paths(cell, m)


# ---------------------------------------------------------------- place()
def place(cell):
    from props.furniture import _Site
    S = _Site(cell)
    r = rng(cell, "detail")
    box = shapely.box(*D.cells[cell]["bounds"])

    def spot(x, y, want):
        """first of a few candidates that stands on one of `want` surfaces, out of the lane"""
        for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5), (2, 2), (-2, -2)):
            xx, yy = x + dx, y + dy
            if not box.contains(Point(xx, yy)):
                continue
            c = S.cls(xx, yy)
            if c not in want or RO.in_lane(xx, yy, .3):
                continue
            return xx, yy, c
        return None

    def door(bid, out=2.2):
        """a point `out` metres in front of the first entrance of building bid"""
        b = D.by_id.get(bid)
        if b is None:
            return None
        ring = b["ring"]
        for e in b.get("entrances") or []:
            i = e.get("edge")
            if i is None or i >= len(ring) - 1:
                continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1.5:
                continue
            t = min(max((e.get("at") or L / 2) / L, .1), .9)
            ex, ey = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
            return ex + nx * out, ey + ny * out, math.degrees(math.atan2(-ny, -nx))
        return None

    # ---- park: benches looking into it
    park = next((Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                 if a["kind"] == "leisure=park" and box.intersects(Polygon(a["ring"]))), None)
    if park is not None:
        cx, cy = park.centroid.x, park.centroid.y
        for f in (.08, .2, .33, .46, .58, .71, .84):
            px, py = park.exterior.interpolate(f, normalized=True).coords[0]
            tx, ty = cx + (px - cx) * .93, cy + (py - cy) * .93
            s = spot(tx, ty, ("grass", "yard", "wood"))
            if s and r.random() < .6:
                xx, yy, c = s
                yield "furniture/bench", xx, yy, S.z(xx, yy, c), math.degrees(math.atan2(cy - yy, cx - xx)), .95 + .1 * r.random()

    # ---- Бурлекс: bike rack + bin; the two tower staircases: a bin each
    d = door("w166214896")
    if d:
        s = spot(d[0], d[1], ("pavement", "path_paved", "parking", "grass"))
        if s:
            yield "furniture/bike_rack", s[0], s[1], S.z(s[0], s[1], s[2]), d[2] + 90, 1.0
        s = spot(d[0] + 2, d[1] + 1, ("pavement", "path_paved"))
        if s:
            yield "furniture/bin_steel", s[0], s[1], S.z(s[0], s[1], s[2]), r.uniform(0, 360), 1.0
    for bid in ("w166218501", "w313319100", "w166218507"):
        d = door(bid, 1.8)
        if not d:
            continue
        s = spot(d[0], d[1], ("pavement", "path_paved", "yard"))
        if s:
            yield "furniture/bin_steel", s[0], s[1], S.z(s[0], s[1], s[2]), r.uniform(0, 360), 1.0

    # ---- playgrounds: a bench each
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=playground":
            continue
        g = Polygon(a["ring"])
        if g.area < 300 or not box.contains(g.representative_point()):
            continue
        px, py = g.representative_point().coords[0]
        s = spot(px + 3, py, ("playground", "grass", "yard", "pavement"))
        if s:
            yield "furniture/bench_iron", s[0], s[1], S.z(s[0], s[1], s[2]), r.uniform(0, 360), 1.0