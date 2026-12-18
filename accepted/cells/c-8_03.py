"""c-8_03 Karpuzitsa villa quarter (Карпузица): the generic modules leave the plots as bare
lawn, so this cell adds what a real villa street has: worn front paths from every door to the
pavement, concrete/gravel driveways to the garages, low hedges and plaster wall segments with
a gate gap where the path crosses, clothes lines in the back yards and a few flower beds by
the door. Everything sits on ground(x, y), nothing in the traffic lanes, deterministic."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

WALL = ["#e9e4d4", "#e3ddca", "#d8d4c6", "#cfc9bd"]   # whitewashed plot walls, never the house colour
COPING = "#b5b1a8"
METAL = "#8a8f8c"


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


class _Ctx:
    """Roads, pavements and buildings around one cell, prepared once."""

    def __init__(self, cell):
        self.box = cell_box(cell)
        near = self.box.buffer(60)
        self.sf = surfaces(cell)
        parts = [self.sf[k] for k in ("pavement", "path_paved", "carriageway") if self.sf.get(k) is not None]
        self.pav_carr = shapely.union_all(parts) if parts else Point(1e9, 1e9)
        self.blds = shapely.union_all(
            [Polygon(b["ring"], b.get("holes") or []) for b in D.buildings
             if b["centre"][0] > near.bounds[0] and b["centre"][0] < near.bounds[2]
             and b["centre"][1] > near.bounds[1] and b["centre"][1] < near.bounds[3]])
        self.roads = []
        for r in D.roads:
            pts = r.get("pts") or []
            if len(pts) < 2:
                continue
            L = LineString([p[:2] for p in pts])
            if L.intersects(near):
                self.roads.append((L, float(r.get("width") or 6)))
        # the same traffic-lane polygons the checker uses, so nothing vertical may cross them
        near30 = shapely.box(*self.box.bounds).buffer(30)
        lanes = [R.line(r).buffer(r.get("width", 6) / 2 - .1, cap_style=2)
                 for r in R.drivable()
                 if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near30)]
        self.lane = shapely.union_all(lanes) if lanes else Point(1e9, 1e9)
        shapely.prepare(self.lane)

    def road_at(self, pt):
        """(distance, line, width, projection point) of the nearest road to pt."""
        p = Point(pt[0], pt[1]); best = None
        for L, w in self.roads:
            d = L.distance(p)
            if best is None or d < best[0]:
                best = (d, L, w, np.array(L.interpolate(L.project(p)).coords[0]))
        return best

    def free_of(self, pts):
        """True if no point stands in a traffic lane or inside a building."""
        for x, y in pts:
            if R.in_lane(x, y) or self.blds.contains(Point(x, y)):
                return False
        return True

    def hits_lane(self, ln, pad=.55):
        """True if a line with its buffer reaches into a traffic lane (cars drive there)."""
        return not ln.buffer(pad).intersection(self.lane).is_empty


def _door(ctx, b):
    """(door point 0.5 m out, outward normal, edge record, opposite edge midpoint/normal)."""
    ring = _ccw(b["ring"]); e = b.main_edge(); i = e["i"]
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    n = _unit(np.asarray(e["normal"], float))
    mid = (p + q) / 2
    j = (i + len(ring) // 2) % len(ring)
    p2 = np.asarray(ring[j], float); q2 = np.asarray(ring[(j + 1) % len(ring)], float)
    n2 = np.array([q2[1] - p2[1], -(q2[0] - p2[0])], float); n2 = _unit(n2)
    c = np.asarray(b["centre"], float)
    if n2 @ (p2 - c) < 0: n2 = -n2
    return mid + n * .5, n, e, (p2 + q2) / 2, n2


def _free_to(ctx, door, n, minlen, rmax):
    """The free ground between a door and the road in FRONT of it (never behind the building)."""
    d, L, w, proj = ctx.road_at(door)
    if d > rmax or d < 4:
        return None
    t = _unit(np.array(proj) - door)
    if n @ t < .3:                                   # the nearest road is behind this wall
        return None
    line = LineString([tuple(door), tuple(door + t * d)])
    if line.buffer(.6).intersection(ctx.blds).area > 2:    # the way runs through a neighbour
        return None
    free = line.difference(ctx.pav_carr)
    parts = [g for g in shapely.get_parts(free) if g.geom_type == "LineString" and g.length > minlen]
    if not parts:
        return None
    return min(parts, key=lambda g: g.distance(Point(door)))


def _front_path(ctx, m, door, n, b, r):
    """Worn path from the door over the grass to the pavement edge. Returns the line or None."""
    part = _free_to(ctx, door, n, 1.2, 45)
    if part is None:
        return None
    mid = part.interpolate(part.length / 2)
    if ctx.blds.contains(Point(mid.x, mid.y)) or R.in_lane(mid.x, mid.y):
        return None
    mat = r.choices(["paving_slab", "concrete", "gravel"], [.5, .3, .2])[0]
    col = {"concrete": "#b6b2a6", "gravel": None, "paving_slab": None}[mat]
    poly = part.buffer(.65 + r.uniform(0, .25), cap_style=2).intersection(ctx.box)
    if poly.is_empty:
        return None
    m.drape(mat, poly, dz=.10, step=2.0, color=col)
    return part


def _drive_part(ctx, b):
    """Free ground between a garage/utility door and the road: the main face, else the opposite one
    (garage rows often open towards the road on the far side)."""
    ring = _ccw(b["ring"]); e = b.main_edge(); i = e["i"]
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    n = _unit(np.asarray(e["normal"], float))
    part = _free_to(ctx, (p + q) / 2 + n * .5, n, 2, 42)
    if part is not None:
        return part
    j = (i + len(ring) // 2) % len(ring)
    p2 = np.asarray(ring[j], float); q2 = np.asarray(ring[(j + 1) % len(ring)], float)
    n2 = _unit(np.array([q2[1] - p2[1], -(q2[0] - p2[0])], float))
    c = np.asarray(b["centre"], float)
    if n2 @ (p2 - c) < 0:
        n2 = -n2
    return _free_to(ctx, (p2 + q2) / 2 + n2 * .5, n2, 2, 42)


def _drive(ctx, m, b, r):
    """Driveway from the pavement edge to a garage / utility door."""
    part = _drive_part(ctx, b)
    if part is None:
        return None
    mat, col = r.choice([("gravel", None), ("concrete", "#b0aca0")])
    poly = part.buffer(1.5, cap_style=2).intersection(ctx.box)
    if poly.is_empty:
        return None
    m.drape(mat, poly, dz=.08, step=2.0, color=col)
    return part


def _front(ctx, m, b, r, door, n, e, pathpart):
    """Low hedge or plaster wall segment along the plot front, with a gate gap at the path.
    Anchored a couple of metres in front of the front wall, between wall and pavement."""
    ring = _ccw(b["ring"]); i = e["i"]
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    mid = (p + q) / 2; dv = _unit(q - p)
    ns = _unit(np.array(door) - mid)                  # out of the front wall, toward the street
    H = mid + ns * (2.0 + r.uniform(0, 1.2))
    if ctx.pav_carr.contains(Point(H[0], H[1])):
        return                                        # house right at the road: no plot left
    half = max(3, min(8, e["len"] * .55))
    ln = LineString([H - dv * half, H + dv * half]).intersection(ctx.box.buffer(1.0))
    if ln.is_empty or ln.geom_type != "LineString" or ln.length < 3:
        return
    if ln.buffer(.5).intersection(ctx.blds).area > .5:
        return
    ss = np.linspace(.02, .98, 7)
    pts = [(ln.interpolate(s).x, ln.interpolate(s).y) for s in ss]
    if not ctx.free_of(pts):
        return
    kind = r.choices(["hedge", "hedge", "wall", "none"], [.48, .2, .22, .1])[0]
    h = 1.0 + r.uniform(-.05, .25)
    runs = [[ln.coords[0], ln.coords[-1]]]
    if pathpart is not None:
        g = pathpart.intersection(ln)
        if not g.is_empty:
            c = g if g.geom_type in ("Point", "MultiPoint") else shapely.get_parts(g)[0]
            s0 = ln.project(Point(c.coords[0]))
            a, bb = max(0, s0 - 1.2), min(ln.length, s0 + 1.2)
            if a > .3 and ln.length - bb > .3:
                runs = [[ln.coords[0], ln.interpolate(a).coords[0]],
                        [ln.interpolate(bb).coords[0], ln.coords[-1]]]
    for a, bq in runs:
        a = np.asarray(a[:2], float); bq = np.asarray(bq[:2], float)
        if ctx.hits_lane(LineString([tuple(a), tuple(bq)]), .55):
            continue                                        # the road passes here: leave it clear
        if kind == "hedge":
            kit.hedge(m, [a, bq], [float(ground(*a)), float(ground(*bq))], h, 0, rng(b["id"], "h"))
        else:
            ln_ = math.dist(a, bq); rot = math.degrees(math.atan2(bq[1] - a[1], bq[0] - a[0]))
            cc = (a + bq) / 2; z = float(ground(cc[0], cc[1]))
            m.box("plaster", (cc[0], cc[1], z + h / 2), (ln_, .14, h), rot, r.choice(WALL))
            m.box("concrete", (cc[0], cc[1], z + h + .03), (ln_ + .06, .2, .06), rot, COPING)
            for ept in (a, bq):                                # end posts, slightly taller
                zp = float(ground(*ept))
                m.box("plaster", (ept[0], ept[1], zp + (h + .09) / 2), (.2, .2, h + .09), rot, r.choice(WALL))
                m.box("concrete", (ept[0], ept[1], zp + h + .12), (.26, .26, .06), rot, COPING)


def _clothes(ctx, m, b, r, n, back_mid, n2):
    """Two posts and a wire in the back yard, parallel to the back wall."""
    if n2 @ n > .2:
        return
    ring = _ccw(b["ring"]); i = b.main_edge()["i"]
    j = (i + len(ring) // 2) % len(ring)
    p = np.asarray(ring[j], float); q = np.asarray(ring[(j + 1) % len(ring)], float)
    dv = _unit(q - p)
    base = np.asarray(back_mid, float) + n2 * 3.0
    a, bq = base - dv * 2.6, base + dv * 2.6
    if not ctx.free_of([(a[0], a[1]), (bq[0], bq[1])]):
        return
    if ctx.hits_lane(LineString([tuple(a), tuple(bq)]), .3):
        return
    za, zb = float(ground(*a)), float(ground(*bq))
    for (x, y, z) in ((a[0], a[1], za), (bq[0], bq[1], zb)):
        m.box("metal", (x, y, z + 1.05), (.07, .07, 2.1), 0, METAL)
    m.tube("metal_dark", [[a[0], a[1], za + 2.05], [bq[0], bq[1], zb + 2.05]], .008, 4)


def _bed(ctx, m, b, r, door, n):
    """Small soil flower bed beside the door with two trimmed shrubs."""
    side = np.array([-n[1], n[0]])
    c = np.asarray(door, float) + n * 1.7 + side * (2.0 if r.random() < .5 else -2.0)
    poly = Point(c).buffer(1.0 + r.uniform(0, .4), resolution=2).intersection(ctx.box)
    if poly.is_empty or not ctx.free_of([(c[0], c[1])]):
        return
    if ctx.hits_lane(LineString([tuple(c - side * .7), tuple(c + side * .7)]), .5):
        return
    m.drape("soil", poly, dz=.12, step=1.0)
    kit.hedge(m, [c - side * .7, c + side * .7], [float(ground(*(c - side * .7))), float(ground(*(c + side * .7)))], .5, 0, rng(b["id"], "b"))


GARAGES = ("w176705857", "w176707752", "w416595480")
CARS = ["punto", "hatch", "logan", "wagon", "compact", "suzuki", "saloon", "hatch5"]


def build(cell, m, lod):
    if lod:
        return                                        # far view: the buildings and terrain say enough
    ctx = _Ctx(cell)
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "c803")
        kind = b["kind"]
        door, n, e, back_mid, n2 = _door(ctx, b)
        if kind in ("garages",):
            part = _drive(ctx, m, b, r)
            continue
        if kind in ("industrial", "shed", "utility", "service", "transportation") and (b["area"] or 0) < 200:
            _drive(ctx, m, b, r)
            continue
        part = _front_path(ctx, m, door, n, b, r)
        lv = b["levels"] or 1
        if lv <= 3 and kind not in ("retail",):
            _front(ctx, m, b, r, door, n, e, part)
            if lv >= 2 and r.random() < .3:
                _clothes(ctx, m, b, r, n, back_mid, n2)
        if lv <= 2 and r.random() < .4:
            _bed(ctx, m, b, r, door, n)


def place(cell):
    """Cars where villa owners really park: along the driveway when there is one facing a road,
    otherwise side by side on the yard in front of the garage. Never in a lane, never inside."""
    ctx = _Ctx(cell)
    r = rng(cell, "cars")
    for gid in GARAGES:
        b = D.by_id.get(gid)
        if not b:
            continue
        spots = []
        part = _drive_part(ctx, b)
        if part is not None:
            dv = _unit(np.asarray(part.coords[-1]) - np.asarray(part.coords[0]))
            ns = np.array([-dv[1], dv[0]])
            for f, off in ((.5, .85), (.82, -.85)):
                spots.append(np.asarray(part.interpolate(part.length * f).coords[0]) + ns * off)
        else:
            ring = _ccw(b["ring"]); e = b.main_edge(); i = e["i"]
            p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
            dv = _unit(q - p); n = _unit(np.asarray(e["normal"], float))
            mid = (p + q) / 2
            for k in (-1, 1):
                spots.append(mid + dv * k * 2.2 + n * 3.2)
        for c in spots:
            q2 = R.push_out(c[0], c[1], .7)
            if not q2 or ctx.blds.contains(Point(*q2)) or not ctx.box.buffer(1).contains(Point(*q2)):
                continue
            rot = math.degrees(math.atan2(dv[1], dv[0]))
            yield "vehicles/" + r.choice(CARS), q2[0], q2[1], float(ground(*q2)) + .08, rot, 1.0