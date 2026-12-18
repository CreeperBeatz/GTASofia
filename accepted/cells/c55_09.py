"""c55_09: the single-storey shop-and-eatery strip on the service road by Columbus blvd,
a small workshop behind it and open dry grass with trees. The cell file adds the human
scale the map data does not carry: a worn gravel path linking shop and workshop, a cafe
terrace (tables, bins, a bike rack, bollards), parked cars at the shopfront, containers
by the workshop and light masts on the road.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
      "grass": .06, "wood": .06, "yard": .06, "flowerbed": .06, "pitch": .06, "playground": .06,
      "industrial": .04, "bare": .04, "parking": .0, "carriageway": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_SOFT = ("grass", "yard", "industrial", "bare", "pavement", "path_paved", "parking")


def _sf(cell):
    c = _sf.__dict__.setdefault("c", {})
    if cell not in c:
        sf = surfaces(cell)
        for g in sf.values(): shapely.prepare(g)
        c[cell] = sf
    return c[cell]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def zof(x, y, cls):
    return float(ground(x, y)) + DZ.get(cls, .0)


def door_side(b, off=0.0, min_len=0.0):
    """(x, y, nx, ny, ang) of the middle of the facade facing the nearest free street
    (at least `min_len` metres long, as arch/utility.road_wall does), pushed `off` metres
    out along the outward normal."""
    ring = b["ring"]
    best = None
    for e in b["edges"]:
        if e["party"] >= .5 or e["len"] < min_len: continue
        d = e.get("road_dist", 999)
        if best is None or d < best[0]: best = (d, e)
    if best is None: return None
    e = best[1]; i = e["i"]; p = ring[i]; q = ring[(i + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    return mx + nx * off, my + ny * off, nx, ny, ang


def _path(m, pts, w=2.0, dz=.075, step=4.0, cut=None, clip=None, color=None):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    if clip is not None: g = g.intersection(clip)
    if cut is not None: g = g.difference(cut)
    for part in getattr(g, "geoms", [g]):
        if part.geom_type == "Polygon" and part.area > .5: m.drape("gravel", part, dz, step, color)


def _road_near(cell, x, y):
    """nearest point of any service road in the cell, for desire paths from doors"""
    best = None
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "service": continue
        L = LineString(rd["pts"]); p = L.interpolate(L.project(Point(x, y)))
        d = math.hypot(p.x - x, p.y - y)
        if best is None or d < best[0]: best = (d, p.x, p.y)
    return (best[1], best[2]) if best else None


def build(cell, m, lod):
    sf = _sf(cell)
    shop = D.by_id["w339447576"]
    work = D.by_id["m2934020363"]
    CB = cell_box(cell)
    cut = shapely.union_all([Polygon(shop["ring"]), Polygon(work["ring"])]
                            + [sf[k] for k in ("carriageway",) if k in sf])
    if lod > 1: return
    step = 4.0 if lod == 0 else 8.0
    d1 = door_side(shop, 2.0)
    d2 = door_side(work, 2.0, 2.7)
    if lod == 0:
        # worn terrace pad in front of the shopfront and a hardstand by the workshop door
        _path(m, [d1[:2], (d1[0] + d1[2] * 4, d1[1] + d1[3] * 4)], w=8.0, step=step, cut=cut, clip=CB)
        _path(m, [d2[:2], (d2[0] + d2[2] * 3.5, d2[1] + d2[3] * 3.5)], w=7.0, step=step, cut=cut, clip=CB)
    # desire path shop <-> workshop across the grass
    _path(m, [d1[:2], (9368, 330), (9356, 344), d2[:2]], w=1.8, step=step, cut=cut, clip=CB)
    # facade trim on the workshop: roller doors and downpipes where the wall is blank
    r = rng(cell, "trim")
    work_edges = {e["i"]: e for e in work["edges"]}

    def pt(e, t, off):
        ring = work["ring"]; p = ring[e["i"]]; q = ring[(e["i"] + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
        dx, dy = dx / L, dy / L; nx, ny = e["normal"]
        return (p[0] + q[0]) / 2 + dx * t + nx * off, (p[1] + q[1]) / 2 + dy * t + ny * off, math.degrees(math.atan2(dy, dx))

    def trim(e, t, kind, top=None):
        x, y, ang = pt(e, t, .07)
        g = float(ground(x, y)); z1 = work["ground_max"] + work["height"]
        zt = z1 if top is None else top
        if kind == "pipe":
            m.box("metal", (x, y, (g - .05 + zt) / 2), (.12, .12, zt - g + .05), rot=ang, color="#8f9294")
        elif kind == "roller":
            m.box("metal", (x, y, g + 1.95), (3.4, .18, 3.8), rot=ang, color=r.choice(["#7d8083", "#8a6f52", "#6e7a7c"]))
        else:
            m.box("metal", (x, y, zt - .9), (.9, .1, .45), rot=ang, color="#70767a")

    rs = min(.9, work["height"] * .3); zt = work["ground_max"] + work["height"] - rs
    e = work_edges.get(11)
    if e:
        for t in (-8, 8): trim(e, t, "roller")
        if lod == 0:
            for t in (-4, 4): trim(e, t, "vent", zt)
        # gravel hardstand strip in front of these doors
        a = pt(e, -11, 2.4); b = pt(e, 11, 2.4)
        _path(m, [a[:2], b[:2]], w=4.5, step=step, cut=cut, clip=CB)
    e = work_edges.get(10)
    if e:
        trim(e, -6.5, "roller")   # one roller, set back from the open loading bay at the corner
        rp = _road_near(cell, *pt(e, 0, 1.6)[:2])
        if rp: _path(m, [pt(e, 0, 1.6)[:2], rp], w=1.8, step=step, cut=cut, clip=CB)


def place(cell):
    sf = _sf(cell)
    out = []
    shop = D.by_id["w339447576"]
    work = D.by_id["m2934020363"]

    def free(x, y, kinds=_SOFT, gap=.6):
        if _cls(sf, x, y) not in kinds: return None
        if R.in_lane(x, y):
            p = R.push_out(x, y, gap)
            if p is None: return None
            x, y = p
            if _cls(sf, x, y) not in kinds: return None
        return x, y

    def along(d, t, off):
        """point t metres along the facade, `off` metres out from it"""
        dx, dy = math.cos(math.radians(d[4])), math.sin(math.radians(d[4]))
        return d[0] + dx * t + d[2] * off, d[1] + dy * t + d[3] * off

    # cafe terrace: tables, bins, bike rack, a line of bollards keeping cars off the seats
    d = door_side(shop)
    if d:
        for k, t in enumerate((-14, -8, 6, 12)):
            x, y = along(d, t, 5.5)
            f = free(x, y, ("yard", "industrial", "pavement", "grass"))
            if f: out.append(("furniture/picnic_table", f[0], f[1], zof(*f, _cls(sf, *f)), 20 + 70 * k, 1.0))
        for t in (-17, 15):
            x, y = along(d, t, 4.2)
            f = free(x, y, ("yard", "industrial", "pavement"))
            if f: out.append(("furniture/bin_steel", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
        x, y = along(d, -2.5, 7.0)
        f = free(x, y, ("yard", "industrial", "pavement", "grass"))
        if f: out.append(("furniture/bike_rack", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
        for t in (-16, -11, -6, -1, 4, 9, 14):
            x, y = along(d, t, 8.6)
            f = free(x, y, ("yard", "industrial", "pavement", "grass"))
            if f: out.append(("furniture/bollard", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
        # cars parked at the shopfront, between the terrace and the road
        for k, t in enumerate((-19, -4, 9, 20)):
            x, y = along(d, t, 11.5)
            f = free(x, y, ("yard", "industrial", "pavement", "grass", "path_paved"))
            if f: out.append(("vehicles/" + ("punto", "logan", "hatch", "wagon")[k], f[0], f[1],
                              zof(*f, _cls(sf, *f)), d[4], 1.0))
    # workshop: one container, one van, a bin
    d = door_side(work, min_len=2.7)
    if d:
        x, y = along(d, -2.5, 3.5)
        f = free(x, y, ("yard", "industrial", "grass", "bare"))
        if f: out.append(("furniture/container", f[0], f[1], zof(*f, _cls(sf, *f)), d[4] + 90, 1.0))
        x, y = along(d, 2.5, 6.0)
        f = free(x, y, ("yard", "industrial", "grass", "bare"))
        if f: out.append(("vehicles/ducato", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
        x, y = along(d, -1.0, 1.8)
        f = free(x, y, ("yard", "industrial", "pavement"))
        if f: out.append(("furniture/bin_steel", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
    # bin and container at the south dock, beside the roller doors
    we = {e["i"]: e for e in work["edges"]}
    e = we.get(10)
    if e:
        ring = work["ring"]; p = ring[e["i"]]; q = ring[(e["i"] + 1) % len(ring)]
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        for k, t in enumerate((-6.5, 4.0)):
            x, y = mx + dx * t + e["normal"][0] * 2.2, my + dy * t + e["normal"][1] * 2.2
            f = free(x, y, ("yard", "industrial", "grass", "bare"))
            if f: out.append(("furniture/bin_steel" if k else "furniture/container_green",
                              f[0], f[1], zof(*f, _cls(sf, *f)), ang, 1.0))
    # the recessed bay on the road side gets a working yard: van, container, bin inside it
    notch = Polygon(work["ring"]).convex_hull.difference(Polygon(work["ring"]))
    for part in getattr(notch, "geoms", [notch]):
        if part.geom_type != "Polygon" or part.area < 4: continue
        cx, cy = part.centroid.x, part.centroid.y
        shapely.prepare(part)
        for k, (px, py) in enumerate(((cx, cy), (cx + 2, cy + 2), (cx - 2, cy + 2), (cx + 2, cy - 2))):
            if not shapely.contains(part, Point(px, py)): continue
            f = free(px, py, ("yard", "industrial", "grass", "bare", "pavement"))
            if f:
                out.append((("vehicles/ducato", "furniture/container", "furniture/bin_steel", "furniture/bin_steel")[k],
                            f[0], f[1], zof(*f, _cls(sf, *f)), 75 + 30 * k, 1.0))
                break
    # light masts along the service road
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "service" or len(rd["pts"]) < 2: continue
        L = LineString(rd["pts"])
        if L.length < 30: continue
        for s in range(14, int(L.length), 50):
            p = L.interpolate(s); px, py = p.x, p.y
            a = L.interpolate(max(0, s - 1)); b = L.interpolate(min(L.length, s + 1))
            dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n, dx / n
            for side in (1, -1):
                x, y = px + nx * side * 3.2, py + ny * side * 3.2
                f = free(x, y, ("grass", "yard", "industrial", "bare"))
                if f:
                    out.append(("lights/lamp_conc", f[0], f[1], zof(*f, _cls(sf, *f)),
                                math.degrees(math.atan2(-ny * side, -nx * side)), 1.0))
                    break
    return out