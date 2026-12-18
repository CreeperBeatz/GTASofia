"""c16_-4, Krastova vada Northwest: the old village core south of Тодор Каблешков.

Low lime-washed houses (1-2 floors, some 3) stand a few metres back from narrow streets,
behind small yards; garages and sheds cluster at the edges on dirt. What the map data does
not carry, this module adds: worn dirt footpaths from each front door to the kerb, gravel
aprons around the garages and sheds, clothes lines in the back yards, and the small street
furniture the bus stops are missing (sign pole, bench, bin). Stands alone: gen/cells files
must not import each other.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes, metres
PATH_W = 1.1          # worn dirt footpath width
PATH_DZ = .09         # above grass/yard (.06) with margin
APRON_DZ = .10        # gravel apron, a little banked up
APRON_RING = 1.6      # how far the gravel reaches past a garage wall
LINE_H = 1.78         # clothes line post height
CLOTH_C = ["#d8d2c4", "#b8c4cc", "#c9b8a8", "#a8b0a0", "#d0c0b0", "#9aa8b8"]   # faded sheets, muted


def _road_pt(ln, p):
    """Closest point on a road centreline to Point p."""
    return ln.interpolate(ln.project(Point(p)))


def _out(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def _plan(cell):
    """Everything this cell adds, decided once so build() and place() agree."""
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0], bx[1], bx[2], bx[3])
    inner = clip.buffer(-.4)
    sv = surfaces(cell)
    pav = sv.get("pavement")
    greens = shapely.union_all([sv[k] for k in ("grass", "yard", "wood") if k in sv and sv[k] is not None]) if any(k in sv for k in ("grass", "yard", "wood")) else None
    roads = [(R.line(r), r["width"]) for r in R.drivable() if R.line(r).distance(clip) < 60]
    lane = shapely.union_all([ln.buffer(w / 2 + .15, cap_style=2) for ln, w in roads]) if roads else Point(1e7, 1e7)
    t_lane = shapely.union_all([ln.buffer(w / 2 - .1, cap_style=2) for ln, w in roads]) if roads else Point(1e7, 1e7)
    polys = {b.id: Polygon(b.ring) for b in D.buildings if Polygon(b.ring).intersects(clip.buffer(25))}
    houses = shapely.union_all(list(polys.values()))
    shapely.prepare(lane); shapely.prepare(houses)
    out = dict(paths=[], apron=None, lines=[], props=[])
    for bid, poly in polys.items():
        b = D.by_id[bid]
        r = rng(bid, "yard")
        near = [(ln.distance(poly), ln, w) for ln, w in roads if ln.distance(poly) < 45]
        if not near:
            continue
        _, ln, w = min(near, key=lambda t: t[0])
        c = Point(*b.centre[:2])
        foot = _road_pt(ln, c)
        # ---- worn dirt path: front door to the kerb
        if b.kind in ("detached", "semidetached_house", "house", "bungalow", "apartments") and r.random() < .82:
            emid, en = None, None
            di = None                                        # the door edge the house module will use
            ed = b.get("entrances") or []
            if ed:
                di = ed[0].get("edge")
            if di is None and hasattr(b, "main_edge"):
                di = (b.main_edge() or {}).get("i")
            for e in b.edges:
                if di is not None and e["i"] == di and e["party"] <= .5:
                    i = di
                    mid = (np.asarray(b.ring[i]) + np.asarray(b.ring[(i + 1) % len(b.ring)])) / 2
                    emid = (mid, np.asarray(e["normal"]))
                    break
            if emid is None:                                 # no known door: most street-facing free edge
                for e in b.edges:
                    if e["party"] > .5:
                        continue
                    i = e["i"]
                    mid = (np.asarray(b.ring[i]) + np.asarray(b.ring[(i + 1) % len(b.ring)])) / 2
                    v = np.asarray(foot.coords[0]) - mid
                    s = float(np.dot(np.asarray(e["normal"]), v) / max(1e-6, np.linalg.norm(v)))
                    if emid is None or s > en:
                        en, emid = s, (mid, np.asarray(e["normal"]))
            if emid is not None:
                door = emid[0]
                foot2 = _road_pt(ln, door)                    # straight at the nearest kerb from the door
                path = LineString([tuple(door), tuple(foot2.coords[0])]).intersection(clip)
                if path.length > 2.2:                          # worn, uneven width: dirt blobs along the line
                    blobs = [path.interpolate(min(s, path.length)).buffer(r.uniform(.40, .60))
                             for s in np.arange(0, path.length + .1, 1.1)]
                    g = shapely.union_all(blobs).difference(lane).difference(houses.buffer(.25)).intersection(inner)
                    if not g.is_empty and g.area > 1.5:
                        out["paths"].append(g)
        # ---- clothes line in the back yard
        if b.kind in ("detached", "semidetached_house", "house", "bungalow") and r.random() < .38:
            back = _out(np.asarray(c.coords[0]) - np.asarray(foot.coords[0]))
            at = np.asarray(c.coords[0]) + back * r.uniform(6.5, 9.0)
            p = Point(*at)
            if inner.covers(p) and (greens is None or greens.contains(p)) and not t_lane.contains(p):
                tdir = np.array([-back[1], back[0]])
                L = r.uniform(4.5, 6.5)
                p0, p1 = at - tdir * L / 2, at + tdir * L / 2
                ok = inner.covers(Point(*p0)) and inner.covers(Point(*p1))
                seg = LineString([tuple(p0), tuple(p1)])
                if ok:                                        # nothing within arm's reach: no sheets against a wall
                    for o in D.buildings:
                        if o.id in polys and polys[o.id].distance(seg) < .9:
                            ok = False; break
                if ok:
                    out["lines"].append(dict(p0=tuple(p0), p1=tuple(p1),
                                             n=r.randint(1, 3), cols=[r.choice(CLOTH_C) for _ in range(3)],
                                             ts=[r.uniform(.15, .85) for _ in range(3)],
                                             ws=[r.uniform(.9, 1.5) for _ in range(3)],
                                             hs=[r.uniform(.65, 1.05) for _ in range(3)],
                                             wood=r.random() < .5))
    # ---- gravel aprons around garages, sheds and industry
    apr = [polys[b.id] for b in D.buildings if b.id in polys and (b.kind in ("garage", "shed", "industrial", "construction", "roof", "carport", "canopy") or (b.area <= 40 and b.levels <= 1))]
    if apr:
        g = shapely.union_all([p.buffer(APRON_RING, cap_style=2) for p in apr])
        g = g.difference(shapely.union_all(list(polys.values()))).difference(lane)
        if pav is not None:
            g = g.difference(pav)
        g = g.intersection(clip)
        if not g.is_empty:
            out["apron"] = g
    # ---- the bus stops get what they lack: sign, bench, bin
    def free(q):
        """A spot for street furniture: inside the cell, out of the lanes and out of buildings."""
        if not inner.covers(q) or t_lane.contains(q):
            return False
        for o in D.buildings:
            if o.id in polys and polys[o.id].buffer(-.3).covers(q):
                return False
        return True
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        stop = Point(p["x"], p["y"])
        nr = [(ln.distance(stop), ln, wd) for ln, wd in roads if ln.distance(stop) < 30]
        if not nr:
            continue
        _, ln, wd = min(nr, key=lambda t: t[0])
        foot = _road_pt(ln, stop)
        away = _out(np.asarray(stop.coords[0]) - np.asarray(foot.coords[0]))
        if np.linalg.norm(away) < .3:
            away = np.array([0.0, 1.0])
        tdir = np.array([-away[1], away[0]])
        rot = math.degrees(math.atan2(-away[1], -away[0]))       # sign faces the road
        sp = R.push_out(p["x"], p["y"], gap=.5)
        if sp and free(Point(*sp)):
            out["props"].append(dict(kind="sign", at=(float(sp[0]), float(sp[1])), rot=rot))
        for s in (1, -1):
            cand = np.asarray(stop.coords[0]) + tdir * 2.0 * s + away * .3
            q = Point(*cand)
            if not free(q):
                continue
            zo = .13 if (pav is not None and pav.covers(q)) else 0.0
            out["props"].append(dict(kind="bench", at=(float(cand[0]), float(cand[1])), rot=rot + 90, zo=zo))
            if p.get("tags", {}).get("bin") == "yes":
                bc = np.asarray(stop.coords[0]) + tdir * 1.1 * s + away * .25
                bq = Point(*bc)
                if free(bq):
                    out["props"].append(dict(kind="bin", at=(float(bc[0]), float(bc[1])), rot=0))
            break
    return out


# ---- the pieces
WOOD_C, POST_C = "#7a6a56", "#5a6064"
WIRE_C = "#43484c"


def _line_post(m, p, wood):
    z = ground(p[0], p[1])
    m.tube("wood" if wood else "metal_dark", [(p[0], p[1], z - .05), (p[0], p[1], z + LINE_H)], .035, 5,
           color=WOOD_C if wood else POST_C)


def _clothes(m, L):
    p0, p1 = L["p0"], L["p1"]
    z0, z1 = ground(*p0), ground(*p1)
    wood = L["wood"]
    _line_post(m, p0, wood); _line_post(m, p1, wood)
    a = np.array([p0[0], p0[1], z0 + LINE_H]); b = np.array([p1[0], p1[1], z1 + LINE_H])
    mid = (a + b) / 2; mid[2] -= .13                                   # sag
    m.tube("rail", [tuple(a), tuple(mid), tuple(b)], .012, 4, color=WIRE_C)
    for t, w, h, col in zip(L["ts"][:L["n"]], L["ws"], L["hs"], L["cols"]):
        top = a + (b - a) * t
        top[2] -= .13 * (1 - abs(2 * t - 1) ** 2) * .9                 # follow the sag
        d = (b - a); d[2] = 0; d /= max(1e-9, np.linalg.norm(d))
        x1 = top - d * w / 2; x2 = top + d * w / 2
        y1 = x1 - np.array([0, 0, h]); y2 = x2 - np.array([0, 0, h])
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        m.quad("fabric", tuple(x1), tuple(x2), tuple(y2), tuple(y1), col, uv)
        m.quad("fabric", tuple(y1), tuple(y2), tuple(x2), tuple(x1), col, uv)   # seen from both sides


def build(cell, m, lod):
    if lod:
        return
    P = _plan(cell)
    if P["paths"]:
        g = shapely.union_all(P["paths"])
        if not g.is_empty:
            m.drape("soil", g, dz=PATH_DZ, step=2.5)
    if P["apron"] is not None and not P["apron"].is_empty:
        m.drape("gravel", P["apron"], dz=APRON_DZ, step=2.5)
    for L in P["lines"]:
        _clothes(m, L)


def place(cell):
    P = _plan(cell)
    for p in P["props"]:
        x, y = p["at"]
        z = ground(x, y)
        k = p["kind"]
        if k == "sign":
            yield "furniture/bus_sign", x, y, z, p["rot"], 1.0
        elif k == "bench":
            yield "furniture/bench", x, y, z + p.get("zo", .13), p["rot"], 1.0     # on the pavement
        elif k == "bin":
            yield "furniture/bin_steel", x, y, z, p["rot"], 1.0