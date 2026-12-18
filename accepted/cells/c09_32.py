"""c09_32: the industrial strip along Проф. Янаки Моллов - big warehouses and sheds
on a 3 ha industrial plot. The generic modules leave the plot empty: this file adds
what workers and drivers leave behind - worn dirt tracks from the loading doors to
the gates, gravel aprons in front of them, waste containers and an electric cabinet
by the wall. Nothing in traffic lanes, nothing floating."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    foot = shapely.union_all([Polygon(b["ring"], b.get("holes") or []) for b in D.in_cell("buildings", cell)])
    free = U(("yard", "grass", "bare", "industrial")).difference(blocked).difference(foot).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in list(_BLOCK) + ["pavement", "path_paved", "path_unpaved"]:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _roads(cell):
    L = []
    for r in D.in_cell("roads", cell):
        pts = [(p[0], p[1]) for p in r["pts"]]
        if len(pts) > 1: L.append(LineString(pts))
    return L


def _tracks(cell, m):
    """Worn dirt tracks: from each big shed / warehouse door-side wall straight to the
    nearest road, clipped to free ground. This is where the forklift has driven for
    30 years, so it is dirt, not concrete."""
    sf, free = _site(cell)
    roads = _roads(cell)
    if not roads: return
    r = rng(cell, "tracks")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("warehouse", "industrial", "transportation", "service"): continue
        ring = b["ring"]; E = b.get("edges") or []
        cand = [e for e in E if e.get("road_dist")]
        if not cand: continue
        e = min(cand, key=lambda t: t["road_dist"])
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2 + e["normal"][0] * .6, (p[1] + q[1]) / 2 + e["normal"][1] * .6)
        # nearest point on the road net
        best = min(roads, key=lambda L: L.distance(Point(mid)))
        t = best.project(Point(mid))
        end = best.interpolate(t)
        d = math.dist(mid, (end.x, end.y))
        if d < 3 or d > 55: continue
        w = r.uniform(.9, 1.6)
        g = LineString([mid, (end.x, end.y)]).buffer(w, cap_style=2)
        g2 = g.intersection(free)
        if not g2.is_empty and g2.area > 6:
            m.drape("soil", g2, .075, 1.6)          # above every terrain patch (max .055)
        # gravel apron right in front of the door wall
        apron = LineString([p, q]).buffer(1.8, cap_style=2)
        a2 = apron.intersection(free).intersection(cell_box(cell))
        if not a2.is_empty and a2.area > 8 and r.random() < .8:
            m.drape("gravel", a2, .07, 2.0)


def build(cell, m, lod):
    if lod > 0: return
    _tracks(cell, m)


def place(cell):
    sf, free = _site(cell)
    roads = _roads(cell)
    out = []

    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)

    def ok(x, y, want=("yard", "grass", "bare", "industrial")):
        c = _cls(sf, x, y)
        return c is not None and c in want and not R.in_lane(x, y)

    def near_door(b, back=2.5, side=.35):
        """A spot beside the door-side wall of b, pushed out of the traffic lane."""
        ring = b["ring"]; E = b.get("edges") or []
        cand = [e for e in E if e.get("road_dist")]
        if not cand: return None
        e = min(cand, key=lambda t: t["road_dist"])
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        x = p[0] + (q[0] - p[0]) * (.5 + side) + e["normal"][0] * back
        y = p[1] + (q[1] - p[1]) * (.5 + side) + e["normal"][1] * back
        if R.in_lane(x, y):
            r2 = R.push_out(x, y, gap=.8)
            if r2 is None: return None
            x, y = r2
        return x, y

    by = D.by_id
    # waste containers grouped by the big warehouses, not scattered
    for bid in ("w166923905", "w166925239", "w166923282", "w166925381"):
        b = by.get(bid)
        if b is None: continue
        s = near_door(b, back=3.0, side=.30)
        if s and ok(*s):
            out.append(("furniture/container", s[0], s[1], z(*s), 30, 1.0))
            s2 = (s[0] + 1.4, s[1] + .3)
            if ok(*s2): out.append(("furniture/container_green", s2[0], s2[1], z(*s2), 30, 1.0))
    # a loose trash bag or two by the sheds
    for bid, dx, dy in (("m2005024805", 7.5, 2.0), ("m2017024923", -4.0, 5.5), ("w362482465", 9.0, -2.0)):
        b = by.get(bid)
        if b is None: continue
        cx, cy = b["centre"]
        x, y = cx + dx, cy + dy
        if ok(x, y): out.append(("furniture/trashbag", x, y, z(x, y), 0, 1.0))
    # electric cabinet against the service building
    b = by.get("w166923546")
    if b:
        cx, cy = b["centre"]
        x, y = cx + 2.0, cy - 14.0
        if ok(x, y): out.append(("furniture/cabinet", x, y, z(x, y), 90, 1.0))
    return out