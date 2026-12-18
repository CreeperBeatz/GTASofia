"""c12_31: the western throat of the Nadezhda depot - yard tracks fan across the north half,
a row of warehouses, a retail terrace and a 4-floor brick corner building line the asphalt
road along the south. No shell changes here; the cell adds the life of a working yard:
parked cars and vans along the road, bins and bollards at the warehouse doors and a couple
of containers in the open ground between the sheds and the tracks."""
import math
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import Wall
from ks.data import D, ground, rng
from ks import roads as RO

ROADS = ["w372438874", "w666599164"]
DOOR_BLD = ["m2065324620", "m2077424661"]
CARS = ["punto", "compact", "hatch", "logan", "saloon", "wagon", "vaz", "minivan", "ducato", "tucson", "merc", "suzuki"]
DOOR = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72"]
FRM = "#a5a199"


def _rails():
    return [LineString(r["pts"]) for r in D.roads if r.get("kind", "").startswith("rail")]


def build(cell, m, lod):
    """Loading gates on the road-side walls of the two big warehouses (the hall archetype
    leaves them blank once its own doors are switched off)."""
    if lod > 0: return
    r = rng("c12_31", "gates")
    for bid in DOOR_BLD:
        b = next(x for x in D.buildings if x.id == bid)
        v0 = b.zg - b.z0; gh = min(4.6, b.height - 2.4)
        for i, e in enumerate(b.edges):
            if e.get("road_dist") is None or e["len"] < 10: continue
            w = Wall(b.ring[i], b.ring[(i + 1) % len(b.ring)], b.z0, b.z1)
            n = max(1, round(w.L / 9)); s = w.L / n; wd = min(4.2, s - 2.0)
            for k in range(n):
                u = (k + .5) * s
                if wd < 2.5: break
                col = r.choice(DOOR); half = (wd - .08) / 2
                m.panel("metal", w, u - wd / 2, v0, half, gh, .05, col)
                m.panel("metal", w, u + .04, v0, half, gh, .05, col)
                m.block("concrete", w, u - wd / 2 - .3, v0, .3, gh + .35, .02, .16, FRM)
                m.block("concrete", w, u + wd / 2, v0, .3, gh + .35, .02, .16, FRM)
                m.block("concrete", w, u - wd / 2 - .3, v0 + gh + .05, wd + .6, .3, .02, .16, FRM)


def place(cell):
    bx = sbox(*D.cells[cell]["bounds"])
    r = rng("c12_31", "yard")
    rails = _rails()
    blds = {b.id: Polygon(b.ring) for b in D.buildings}
    others = [p for i, p in blds.items()]
    free = lambda q, gap=.5: bx.contains(Point(*q)) and not RO.in_lane(q[0], q[1], 1.0) \
        and all(ls.distance(Point(*q)) > 2.5 for ls in rails) \
        and all(not o.buffer(gap).contains(Point(*q)) for o in others)

    # cars and vans pulled up along the frontage road, on whichever side is clear
    for rid in ROADS:
        rd = next((x for x in D.roads if x["id"] == rid), None)
        if not rd: continue
        w = LineString(rd["pts"]); d0 = (rd["pts"][-1][0] - rd["pts"][0][0], rd["pts"][-1][1] - rd["pts"][0][1])
        L = math.hypot(*d0); d0 = (d0[0] / L, d0[1] / L); n0 = (d0[1], -d0[0])
        rot = math.degrees(math.atan2(d0[1], d0[0]))
        off = rd.get("width", 6) / 2 + 1.8
        for u in range(8, int(w.length) - 8, 17):
            if r.random() < .45: continue
            p = w.interpolate(u)
            for s in (1, -1):
                q = (p.x + n0[0] * off * s, p.y + n0[1] * off * s)
                if free(q):
                    yield "vehicles/" + r.choice(CARS), q[0], q[1], ground(*q) + .06, rot + (180 if (s > 0) ^ (r.random() < .5) else 0), 1.0
                    break

    # bins, bollards and a container at the road-side doors of the two big warehouses
    for bid in DOOR_BLD:
        b = next(x for x in D.buildings if x.id == bid)
        ring = b.ring
        for i, e in enumerate(b.edges):
            if e.get("road_dist") is None or e["len"] < 10: continue
            a, c = ring[i], ring[(i + 1) % len(ring)]
            w = LineString([a, c]); d = (c[0] - a[0], c[1] - a[1]); L = math.hypot(*d)
            d = (d[0] / L, d[1] / L); n = (d[1], -d[0])
            p = w.interpolate(L / 2); q = (p.x + n[0] * 1.6, p.y + n[1] * 1.6)
            if free(q, .2): yield "furniture/bin_steel", q[0], q[1], ground(*q) + .02, 0, 1.0
            for u in (L * .25, L * .75):
                p = w.interpolate(u); q = (p.x + n[0] * 1.0, p.y + n[1] * 1.0)
                if free(q, .2) and not RO.in_lane(q[0], q[1], .4): yield "furniture/bollard", q[0], q[1], ground(*q) + .02, 0, 1.0
            p = w.interpolate(L * .85); q = (p.x + n[0] * 3.5, p.y + n[1] * 3.5)
            if free(q, 1.0): yield "furniture/container", q[0], q[1], ground(*q) + .02, math.degrees(math.atan2(d[1], d[0])), 1.0

    # two containers in the open ground west of the track fan, between the small sheds
    for x, y, name in ((634, 4762, "container"), (640, 4771, "container_green")):
        if free((x, y), 1.0): yield "furniture/" + name, x, y, ground(x, y) + .02, 20 + r.random() * 10, 1.0