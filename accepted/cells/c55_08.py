"""c55_08: warehouse park on the old НПЗ Искър north edge - long logistics slabs, service
roads, open dry grass with scattered trees. The cell file adds what the map data leaves
empty: worn gravel desire paths between the loading doors, a gravel apron by the small
warehouse, waste containers, parked vans at the docks and concrete light masts.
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
    """A worn gravel desire path: a flat ribbon, cut where it would stand on a building
    or on a paved road."""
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
    bs = {i: D.by_id[i] for i in ("w167326458", "w364253003", "w221456190", "w1426809141")}
    CB = cell_box(cell)
    cut = shapely.union_all([Polygon(b["ring"]) for b in bs.values()] + [sf[k] for k in ("carriageway",) if k in sf])
    if lod > 1: return
    step = 4.0 if lod == 0 else 8.0
    d1 = door_side(bs["w364253003"], 2.5)
    d2 = door_side(bs["w1426809141"], 2.5)
    d3 = door_side(bs["w221456190"], 2.5)
    if lod == 0:
        # gravel apron in front of the small warehouse: a wide stub of the same worn gravel
        _path(m, [d2[:2], (d2[0] + d2[2] * 4, d2[1] + d2[3] * 4)], w=9.0, dz=.075, step=step, cut=cut, clip=CB)
    _path(m, [d1[:2], (9330, 72), (9352, 96), d2[:2]], w=2.0, step=step, cut=cut, clip=CB)
    _path(m, [d2[:2], (9380, 108), d3[:2]], w=1.8, step=step, cut=cut, clip=CB)
    _path(m, [d2[:2], (9385, 142), (9384, 166)], w=1.8, step=step, cut=cut, clip=CB)
    # facade trim the archetypes leave blank: roller doors, downpipes, wall vents
    r = rng(cell, "trim")

    def ed(b, i):
        return next((e for e in b["edges"] if e["i"] == i), None)

    def pt(b, e, t, off):
        ring = b["ring"]; p = ring[e["i"]]; q = ring[(e["i"] + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
        dx, dy = dx / L, dy / L; nx, ny = e["normal"]
        return (p[0] + q[0]) / 2 + dx * t + nx * off, (p[1] + q[1]) / 2 + dy * t + ny * off, math.degrees(math.atan2(dy, dx))

    def trim(b, e, t, kind, top=None):
        x, y, ang = pt(b, e, t, .07)
        if not shapely.covers(CB.buffer(-2.0), Point(x, y)): return   # some sheds straddle the cell border
        g = float(ground(x, y)); z1 = b["ground_max"] + b["height"]
        zt = z1 if top is None else top
        if kind == "pipe":
            m.box("metal", (x, y, (g - .05 + zt) / 2), (.12, .12, zt - g + .05), rot=ang, color="#8f9294")
        elif kind == "roller":
            m.box("metal", (x, y, g + 1.95), (3.6, .18, 4.0), rot=ang, color=r.choice(["#7d8083", "#8a6f52", "#6e7a7c", "#93989a"]))
        else:
            m.box("metal", (x, y, zt - 1.0), (.9, .1, .45), rot=ang, color="#70767a")

    sh = bs["w221456190"]; rs = min(.9, sh["height"] * .3); zsh = sh["ground_max"] + sh["height"] - rs
    for ei in (1, 3):                                   # the two long sides: roller doors + vents
        e = ed(sh, ei)
        if e:
            for t in (-8, 8): trim(sh, e, t, "roller", zsh)
            if lod == 0:
                for t in (-3, 3): trim(sh, e, t, "vent", zsh)
    e = ed(sh, 2)                                       # street side: rollers flanking the sheet door
    if e:
        for t in (-3.6, 3.6): trim(sh, e, t, "roller", zsh)
        a = pt(sh, e, 0, 1.0); b = pt(sh, e, 0, 7.0)    # worn gravel apron in front of the doors
        _path(m, [a[:2], b[:2]], w=9.0, step=step, cut=cut, clip=CB)
    e = ed(bs["w167326458"], 1)
    if e:
        b = bs["w167326458"]
        for t in (-56, -40, -24, -8, 8, 24, 40, 56): trim(b, e, t, "pipe")
        for t in (-30, 30):
            trim(b, e, t, "roller")
            rp = _road_near(cell, *pt(b, e, t, 1.2)[:2])
            if rp: _path(m, [pt(b, e, t, 1.2)[:2], rp], w=1.8, step=step, cut=cut, clip=CB)
        if lod == 0:
            for t in (-56, -20, 20, 56): trim(b, e, t, "vent")
    e = ed(bs["w364253003"], 3)
    if e:
        for t in (-13.4, 13.4): trim(bs["w364253003"], e, t, "pipe")
        if lod == 0:
            for t in (-9, 9): trim(bs["w364253003"], e, t, "vent")
    e = ed(bs["w1426809141"], 0)
    if e:
        for t in (-11.6, 11.6): trim(bs["w1426809141"], e, t, "pipe")
        for t in (-7, 7): trim(bs["w1426809141"], e, t, "roller")


def place(cell):
    sf = _sf(cell)
    out = []
    bs = {i: D.by_id[i] for i in ("w167326458", "w364253003", "w221456190", "w1426809141")}

    def free(x, y, kinds=_SOFT, gap=.6):
        if _cls(sf, x, y) not in kinds: return None
        if R.in_lane(x, y):
            p = R.push_out(x, y, gap)
            if p is None: return None
            x, y = p
            if _cls(sf, x, y) not in kinds: return None
        return x, y

    # concrete light masts along the service roads: every ~45 m, 3 m off the carriageway
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "service" or len(rd["pts"]) < 2: continue
        L = LineString(rd["pts"])
        if L.length < 30: continue
        for s in range(12, int(L.length), 45):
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
    # vans and cars parked at the long dock of the freight forwarder
    d = door_side(bs["w167326458"])
    if d:
        mx, my, nx, ny, ang = d
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for k, t in enumerate((-42, -33, -18, 24, 38)):
            x, y = mx + dx * t + nx * 7.5, my + dy * t + ny * 7.5
            f = free(x, y, ("industrial", "yard", "pavement", "grass"))
            if f: out.append(("vehicles/ducato" if k % 2 else "vehicles/minivan", f[0], f[1],
                              zof(*f, _cls(sf, *f)), ang, 1.0))
    # waste containers in groups by the two small warehouses, bins by the doors
    for bid, t in (("w1426809141", 6.0), ("w364253003", -5.0)):
        d = door_side(bs[bid])
        if not d: continue
        mx, my, nx, ny, ang = d
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for k in range(2):
            x, y = mx + dx * (t + k * 2.6) + nx * 3.0, my + dy * (t + k * 2.6) + ny * 3.0
            f = free(x, y, ("industrial", "yard", "grass", "bare"))
            if f: out.append(("furniture/container" if k else "furniture/container_green",
                              f[0], f[1], zof(*f, _cls(sf, *f)), ang + 90, 1.0))
    # a few bins where the paths meet the doors
    for bid in ("w1426809141", "w364253003"):
        d = door_side(bs[bid], 1.6)
        if not d: continue
        f = free(d[0], d[1], ("industrial", "yard", "grass", "pavement"))
        if f: out.append(("furniture/bin_steel", f[0], f[1], zof(*f, _cls(sf, *f)), d[4], 1.0))
    return out