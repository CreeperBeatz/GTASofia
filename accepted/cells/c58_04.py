"""c58_04 — Iskar NW industrial district: ИЦХ works, warehouses along
Poruchik Nedelcho Bonchev and the service road.

The map data has no light poles here, so the street lamps are placed by hand:
steel poles along the roads, concrete poles on the yard sides, plus the
street-name plates of Poruchik Nedelcho Bonchev where it crosses the cell.
build(): worn soil tracks along the depot walls that face a road (clipped to
this cell). place(): lamps, plates, a couple of waste containers.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ------------------------------------------------------------------ tuning
LAMP_GAP = {"tertiary": 38.0, "service": 55.0}   # metres between lamps
LAMP_OFF = 1.15                                   # metres clear of the carriageway edge
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13,
      "grass": .06, "yard": .06, "wood": .06, "playground": .06,
      "industrial": .02, "bare": .02, "parking": 0.0, "carriageway": 0.0}
TRACK_DZ = .09                                    # worn tracks sit just above the grass drape
ROAD_KINDS = ("service", "tertiary", "residential", "unclassified")

_STREET_IDX = None
def _street_idx(nm):
    """Same index as lights._street_list, so the plate prop name matches."""
    global _STREET_IDX
    if _STREET_IDX is None:
        names = sorted({r["tags"]["name"] for r in D.roads
                        if r["tags"].get("name") and r["kind"] in
                        ("primary", "secondary", "tertiary", "residential", "unclassified")
                        and (r.get("width") or 0) >= 3})
        _STREET_IDX = {nm: i for i, nm in enumerate(names)}
    return _STREET_IDX.get(nm)

def _clamp(v, a, b): return max(a, min(b, v))

def _lines(l):
    """GeometryCollection -> LineString parts."""
    g = l if l.geom_type == "LineString" else None
    if g is not None: return [g]
    return [p for p in getattr(l, "geoms", []) if p.geom_type == "LineString"]

def _site(cell):
    bx = cell_box(cell)
    shapes = list(surfaces(cell).items())
    for _, g in shapes:
        shapely.prepare(g)
    blds = [b for b in D.buildings if b.poly().intersects(bx.buffer(15))]
    fences = []
    for l in D.lines:
        if not str(l.get("kind", "")).startswith("barrier"):
            continue
        L = LineString([p[:2] for p in l["pts"]])
        if L.intersects(bx.buffer(8)):
            fences.append(L)
    trees = [Point(p["x"], p["y"]) for p in D.points.get("tree", [])
             if bx.buffer(12).contains(Point(p["x"], p["y"]))]
    stops = [Point(p["x"], p["y"]) for p in list(D.points.get("bus_stop", [])) + list(D.points.get("shelter", []))
             if bx.buffer(20).contains(Point(p["x"], p["y"]))]
    roads = []
    for r in RO.drivable():
        if r["kind"] not in ROAD_KINDS or r.get("bridge") or r.get("tunnel"):
            continue
        L = LineString([p[:2] for p in r["pts"]])
        if not L.intersects(bx):
            continue
        parts = [p for p in _lines(L.intersection(bx)) if p.length >= 6]
        if parts:
            roads.append((parts, r["width"], r["kind"], r["id"], (r["tags"] or {}).get("name")))

    def cls_of(x, y):
        pt = Point(x, y)
        for k, g in shapes:
            if shapely.contains(g, pt):
                return k
        return None

    def free(x, y, lane_margin=.15, tree=2.6, stop=7.5, fence=1.1):
        if not bx.buffer(-1.0).contains(Point(x, y)):
            return False
        if cls_of(x, y) not in ("grass", "industrial", "pavement"):
            return False
        if RO.in_lane(x, y, lane_margin):
            return False
        pt = Point(x, y)
        for f in fences:
            if f.distance(pt) < fence:
                return False
        for t in trees:
            if t.distance(pt) < tree:
                return False
        for s in stops:
            if s.distance(pt) < stop:
                return False
        return True

    return {"box": bx, "cls_of": cls_of, "free": free, "blds": blds,
            "fences": fences, "roads": roads}

def _lamps(site, out):
    for parts, w, kind, rid, nm in site["roads"]:
        gap = LAMP_GAP.get(kind, 48.0)
        for L in parts:
            n = max(1, int(L.length // gap))
            for i in range(n):
                rr = rng(rid, i, "lamp")
                s = L.length * (i + .5) / n + rr.uniform(-5, 5)
                if not (2 < s < L.length - 2):
                    continue
                p = L.interpolate(s)
                q1 = L.interpolate(max(s - .6, 0.0)); q2 = L.interpolate(min(s + .6, L.length))
                tx, ty = q2.x - q1.x, q2.y - q1.y
                tl = math.hypot(tx, ty) or 1
                nx, ny = -ty / tl, tx / tl
                # tertiary: one side per station (the first that is free);
                # service roads: sparse, alternating sides
                sides = (1, -1) if kind == "tertiary" else ((1,) if i % 2 == 0 else (-1,))
                spot = None
                for side in sides:
                    off = w / 2 + LAMP_OFF
                    while off < w / 2 + 5.5:
                        x, y = p.x + nx * side * off, p.y + ny * side * off
                        if site["free"](x, y) and all(math.hypot(x - t[1], y - t[2]) > 9 for t in out):
                            spot = (x, y)
                            break
                        off += .5
                    if spot:
                        break
                if spot is None:
                    continue
                x, y = spot
                h = rr.uniform(7.0, 9.0) if kind == "tertiary" else rr.uniform(6.2, 8.2)
                if kind != "tertiary" and rr.random() < .45:
                    name, sc = "lamp_conc", _clamp(h / 7.4, .62, 1.3)
                else:
                    name, sc = "lamp_steel", _clamp(h / 7.2, .62, 1.45)
                q3 = L.interpolate(L.project(Point(x, y)))
                rot = math.degrees(math.atan2(q3.y - y, q3.x - x))
                out.append(("lights/" + name, x, y, ground(x, y) + DZ.get(site["cls_of"](x, y), 0.0), rot, sc))

def _plates(site, out):
    for parts, w, kind, rid, nm in site["roads"]:
        if not nm or kind != "tertiary":
            continue
        idx = _street_idx(nm)
        if idx is None:
            continue
        for L in parts:
            for f in (.16, .68):
                s = L.length * f
                p = L.interpolate(s)
                q1 = L.interpolate(max(s - .6, 0.0)); q2 = L.interpolate(min(s + .6, L.length))
                tx, ty = q2.x - q1.x, q2.y - q1.y
                tl = math.hypot(tx, ty) or 1
                tx, ty = tx / tl, ty / tl
                spot = None
                for side in (1, -1):
                    off = w / 2 + 1.35
                    while off < w / 2 + 4.0:
                        x, y = p.x - ty * side * off, p.y + tx * side * off
                        if site["free"](x, y, .2, tree=2.2, stop=6.0, fence=.9):
                            spot = (x, y)
                            break
                        off += .5
                    if spot:
                        break
                if spot is None:
                    continue
                x, y = spot
                # the plate faces traffic arriving from the start of the clipped piece
                rot = math.degrees(math.atan2(-ty, -tx)) % 360
                out.append(("lights/street_%03d" % idx, x, y,
                            ground(x, y) + DZ.get(site["cls_of"](x, y), 0.0), rot, 1.0))

def _containers(site, out):
    for b in site["blds"]:
        if b["kind"] not in ("industrial", "warehouse", "garage", "yes"):
            continue
        r = rng(b["id"], "containers")
        edges = [e for e in (b.get("edges") or [])
                 if e["len"] >= 14 and (e.get("party") or 0) < .5 and (e.get("road_dist") or 99) >= 6]
        r.shuffle(edges)
        k = r.choice((0, 1, 1, 2)) if edges else 0
        ring = b["ring"]
        for e in edges[:k]:
            i = e["i"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            nx, ny = e["normal"]
            x, y = (p[0] + q[0]) / 2 + nx * 2.4, (p[1] + q[1]) / 2 + ny * 2.4
            if not site["free"](x, y, .2, tree=2.2, stop=6.0, fence=.9):
                continue
            rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) + r.uniform(-4, 4)
            nm = "furniture/container_green" if r.random() < .25 else "furniture/container"
            out.append((nm, x, y, ground(x, y) + DZ.get(site["cls_of"](x, y), 0.0), rot, 1.0))
            if r.random() < .4:                              # a bag that did not fit in
                bx, by = x + (q[0] - p[0]) / e["len"] * 1.6, y + (q[1] - p[1]) / e["len"] * 1.6
                if site["free"](bx, by, .2, tree=1.8, stop=5.0, fence=.8):
                    out.append(("furniture/trashbag", bx, by, ground(bx, by) + DZ.get(site["cls_of"](bx, by), 0.0),
                                r.uniform(0, 360), r.uniform(.8, 1.1)))

def place(cell):
    site = _site(cell)
    out = []
    _lamps(site, out)
    _plates(site, out)
    _containers(site, out)
    yield from out

# ------------------------------------------------------------------ ground detail
def _track(m, pts, width, color=None):
    m.ribbon("soil", pts, width, lambda xs, ys: ground(xs, ys) + TRACK_DZ, color=color)

def _track_parts(site, pts):
    """The worn track, clipped to this cell: [] where it crosses a building, a fence or a road."""
    L = LineString(pts)
    for b in site["blds"]:
        g = b.poly()
        if L.intersects(g) and L.intersection(g).length > .5:
            return []
    for f in site["fences"]:
        if f.distance(L) < .8:
            return []
    for r in RO.drivable():
        if r.get("bridge") or r.get("tunnel"):
            continue
        RL = LineString([p[:2] for p in r["pts"]])
        if RL.intersects(site["box"].buffer(10)) and RL.distance(L) < r["width"] / 2 + 1.0:
            return []
    q = L.intersection(site["box"].buffer(-1.0))
    return [list(g.coords) for g in _lines(q) if g.length > 4]

def build(cell, m, lod):
    if cell != "c58_04":
        return
    site = _site(cell)
    r = rng(cell, "tracks")
    # worn tracks along the depot walls that face a road
    for b in site["blds"]:
        if b["kind"] not in ("industrial", "warehouse", "garage", "yes"):
            continue
        ring = b["ring"]
        for e in (b.get("edges") or []):
            rd = e.get("road_dist")
            if not rd or rd > 26 or e["len"] < 15 or (e.get("party") or 0) >= .5:
                continue
            if r.random() < .22:
                continue
            i = e["i"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            tx, ty = q[0] - p[0], q[1] - p[1]
            tl = math.hypot(tx, ty) or 1
            tx, ty = tx / tl, ty / tl
            nx, ny = e["normal"]
            d = _clamp(rd - 3.4, 2.5, 7.0)
            half = e["len"] * r.uniform(.28, .38)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            pts = [(mx - tx * half + nx * d, my - ty * half + ny * d),
                   (mx + nx * (d + r.uniform(-.5, .5)), my + ny * (d + r.uniform(-.5, .5))),
                   (mx + tx * half + nx * d, my + ty * half + ny * d)]
            for part in _track_parts(site, pts):
                _track(m, part, r.uniform(2.2, 3.2), color=r.choice((None, "#e8e2d2", "#d8d2c4")))