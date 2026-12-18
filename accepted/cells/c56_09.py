"""c56_09: two 180 m logistics halls and the guard hut at the park gate on the service
road. Big empty paved yards: the cell file adds light masts, gravel hardstands along the
dock walls, waste containers, parked vans at the docks, bollards and a bin by the guard
hut, a worn path from the steps up the grass, and a transformer kiosk on the north lawn.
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


def door_side(b, off=0.0):
    """(x, y, nx, ny, ang) of the middle of the facade facing the nearest free street,
    pushed `off` metres out along the outward normal."""
    ring = b["ring"]
    best = None
    for e in b["edges"]:
        if e["party"] >= .5: continue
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
    h1 = D.by_id["w339447579"]
    h2 = D.by_id["w339447588"]
    hut = D.by_id["w1427075829"]
    CB = cell_box(cell)
    cut = shapely.union_all([Polygon(h1["ring"]), Polygon(h2["ring"]), Polygon(hut["ring"])]
                            + [sf[k] for k in ("carriageway",) if k in sf])
    if lod > 1: return
    step = 4.0 if lod == 0 else 8.0
    # worn gravel hardstands along the two dock walls: trucks stand here, not on the lawn
    for b in (h1, h2):
        d = door_side(b)
        if not d: continue
        dx, dy = math.cos(math.radians(d[4])), math.sin(math.radians(d[4]))
        a = (d[0] - dx * 22 + d[2] * 2.2, d[1] - dy * 22 + d[3] * 2.2)
        c = (d[0] + dx * 22 + d[2] * 2.2, d[1] + dy * 22 + d[3] * 2.2)
        _path(m, [a, c], w=3.4, step=step, cut=cut, clip=CB)
    # facade trim on the two halls: downpipes down the blank long walls, vents under the
    # eaves on the side without docks, and worn paths from the hardstands to the road
    r = rng(cell, "trim")

    def pt(b, ei, t, off):
        e = next((e for e in b["edges"] if e["i"] == ei), None)
        if not e: return None
        ring = b["ring"]; p = ring[e["i"]]; q = ring[(e["i"] + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
        dx, dy = dx / L, dy / L; nx, ny = e["normal"]
        return (p[0] + q[0]) / 2 + dx * t + nx * off, (p[1] + q[1]) / 2 + dy * t + ny * off, math.degrees(math.atan2(dy, dx))

    def trim(b, ei, t, kind):
        p = pt(b, ei, t, .07)
        if not p: return
        x, y, ang = p
        if not shapely.covers(CB.buffer(-2.0), Point(x, y)): return   # the long hall straddles the cell border
        g = float(ground(x, y)); z1 = b["ground_max"] + b["height"]
        if kind == "pipe":
            m.box("metal", (x, y, (g - .05 + z1) / 2), (.12, .12, z1 - g + .05), rot=ang, color="#8f9294")
        elif kind == "roller":
            m.box("metal", (x, y, g + 1.95), (3.6, .18, 4.0), rot=ang, color=r.choice(["#7d8083", "#8a6f52", "#6e7a7c", "#93989a"]))
        else:
            m.box("metal", (x, y, z1 - 1.0), (.9, .1, .45), rot=ang, color="#70767a")

    for b, docks in ((h1, 0), (h2, 3)):
        back = 3 if docks == 0 else 0
        for e in b["edges"]:
            if e["len"] < 40: continue
            n = max(2, int(e["len"] / 18))
            for k in range(n + 1): trim(b, e["i"], -e["len"] / 2 + e["len"] * k / n, "pipe")
        for t in (-40, 0, 40): trim(b, back, t, "vent")
        for t in (-50, 0, 50): trim(b, back, t, "roller")
        p = pt(b, back, 0, 4.0)
        rp = _road_near(cell, p[0], p[1]) if p else None
        if rp: _path(m, [p[:2], rp], w=2.2, step=step, cut=cut, clip=CB)
    if lod == 0:
        # hardstand by the guard hut and the worn path from the steps up the north lawn
        d = door_side(hut)
        _path(m, [d[:2], (d[0] + d[2] * 3, d[1] + d[3] * 3)], w=6.0, step=step, cut=cut, clip=CB)
        _path(m, [(9445, 362), (9448, 372), (9452, 384), (9457, 396)], w=1.6, step=step, cut=cut, clip=CB)
    # transformer kiosk on the north lawn, fed from the halls: small plaster box,
    # louvre door, gravel pad (the same kit the utility archetype draws, here by hand)
    x, y = 9480.0, 375.0
    if _cls(sf, x, y) in ("grass", "yard", "bare") and not R.in_lane(x, y):
        z = float(ground(x, y))
        w = 2.4; dpt = 1.8; hgt = 2.5
        ang = math.radians(320)          # louvred door faces the walking path, not the lawn
        ca, sa = math.cos(ang), math.sin(ang)
        P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
        ring = [P(-w / 2, -dpt / 2), P(w / 2, -dpt / 2), P(w / 2, dpt / 2), P(-w / 2, dpt / 2)]
        m.prism("plaster", ring, z, z + hgt, [], color="#c6c4b6")
        m.polygon("flat", ring, z + hgt, [], color="#8b8a86")
        from ks import Wall
        wd = Wall(P(-w / 2, -dpt / 2), P(w / 2, -dpt / 2), z, z + hgt)
        m.panel("metal", wd, w / 2 - .55, .3, 1.1, 1.9, -.10, "#66716d")
        m.drape("gravel", Polygon(ring).buffer(.7), .05, 2.0)


def place(cell):
    sf = _sf(cell)
    out = []
    h1 = D.by_id["w339447579"]
    h2 = D.by_id["w339447588"]
    hut = D.by_id["w1427075829"]

    def free(x, y, kinds=_SOFT, gap=.6):
        if _cls(sf, x, y) not in kinds: return None
        if R.in_lane(x, y):
            p = R.push_out(x, y, gap)
            if p is None: return None
            x, y = p
            if _cls(sf, x, y) not in kinds: return None
        return x, y

    def along(d, t, off):
        dx, dy = math.cos(math.radians(d[4])), math.sin(math.radians(d[4]))
        return d[0] + dx * t + d[2] * off, d[1] + dy * t + d[3] * off

    # light masts along the service roads that serve the halls
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "service" or len(rd["pts"]) < 2: continue
        L = LineString(rd["pts"])
        if L.length < 40: continue
        for s in range(15, int(L.length), 55):
            p = L.interpolate(s); px, py = p.x, p.y
            a = L.interpolate(max(0, s - 1)); b = L.interpolate(min(L.length, s + 1))
            dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n, dx / n
            for side in (1, -1):
                x, y = px + nx * side * 3.4, py + ny * side * 3.4
                f = free(x, y, ("grass", "yard", "industrial", "bare"))
                if f:
                    out.append(("lights/lamp_conc", f[0], f[1], zof(*f, _cls(sf, *f)),
                                math.degrees(math.atan2(-ny * side, -nx * side)), 1.0))
                    break
    # vans standing at the docks, cars and a bin by the guard hut
    for b, ts in ((h1, (-20, -9, 4, 17)), (h2, (-20, -9, 4, 17))):
        d = door_side(b)
        if not d: continue
        for k, t in enumerate(ts):
            x, y = along(d, t, 8.0)
            f = free(x, y, ("industrial", "yard", "pavement"))
            if f: out.append(("vehicles/ducato" if k % 2 else "vehicles/minivan", f[0], f[1],
                              zof(*f, _cls(sf, *f)), d[4], 1.0))
    # bins at the ends of the first hall's dock
    d = door_side(h1)
    if d:
        for t in (-26, 26):
            x, y = along(d, t, 1.6)
            f = free(x, y, ("yard", "industrial", "pavement", "grass"))
            if f: out.append(("furniture/bin_steel", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
    d = door_side(hut)
    if d:
        for t in (-4.5, 4.5):
            x, y = along(d, t, 1.6)
            f = free(x, y, ("yard", "industrial", "pavement", "grass"))
            if f: out.append(("furniture/bollard", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
        x, y = along(d, 2.5, 2.6)
        f = free(x, y, ("yard", "industrial", "pavement"))
        if f: out.append(("furniture/bin_steel", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
    # containers by the long hall's dock end
    d = door_side(h2)
    if d:
        for k, t in enumerate((21, 24.5)):
            x, y = along(d, t, 4.0)
            f = free(x, y, ("industrial", "yard", "grass", "bare"))
            if f: out.append(("furniture/container" if k else "furniture/container_green",
                              f[0], f[1], zof(*f, _cls(sf, *f)), d[4] + 90, 1.0))
    return out