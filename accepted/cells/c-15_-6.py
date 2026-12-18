"""c-15_-6 - Vitoški izori / Akad. Mihail Arnautov: the first terrace of the
villa quarter, old village houses (1935-1964) among new ones.

Garden suburb on the Vitosha slope: every house sits deep in its own plot behind trees,
and the street side of the plots is open lawn in the raw data. This file gives the plots
their edges: a garden fence along the pavement (faded profile sheet, clipped hedge, or a
low wall with metal rail), the worn path from the gate to the front door, a gravel drive
for the garages, clothes lines in the side yards. place() adds what the generic modules
leave out: cars standing in the drives, shrubs and fruit trees along the fence, a table
in the bigger gardens. Standalone: no imports from other gen/cells files.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.geometry import box as SBox
from ks import D, Wall, ground, rng, surfaces, kit
from ks import roads as R

# --- named sizes and colours ------------------------------------------------
FENCE_OFF = 3.0            # fence set back this far past the carriageway edge
SHEET = ["#7d8288", "#6f7a80", "#5d666c", "#7a6a54", "#6e7d74", "#84898c", "#8a8578"]
WALLC = ["#d8d2c2", "#cfc8b8", "#ddd6c6", "#c9c2b2", "#e0d8c8"]
POSTC = "#b3aea2"
RAILC = "#6d7073"
PATHS = ["paving_slab", "gravel", "concrete"]
PATHCOL = {"concrete": "#b5b1a8", "paving_slab": None, "gravel": None}
SHEET_H = (1.75, 1.95)     # profile-sheet fence height
HEDGE_H = (1.25, 1.6)
WALL_H = .55               # low wall under the rail
RAIL_H = (1.35, 1.55)      # rail top above ground
CLOTH_H = 2.1              # clothes line
PATH_W = 1.2               # garden path width
DRIVE_W = 2.6              # gravel drive width


def _uni(gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _roads_near(bx):
    out = []
    for r in R.drivable():
        if r.get("bridge") or r.get("tunnel"):
            continue
        L = LineString([p[:2] for p in r["pts"]])
        if L.intersects(bx.buffer(70)):
            out.append((r, L))
    return out


def _front(b, RL):
    """nearest road to the building: (distance, record, line)"""
    c = Point(b["centre"])
    best = None
    for r, L in RL:
        d = L.distance(c)
        if d < 65 and (best is None or d < best[0]):
            best = (d, r, L)
    return best


def _door(b):
    """(front-door point, outward normal of its edge) from entrances or the main edge"""
    ed = b.get("entrances") or []
    i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if i is None:
        return None, None
    ring = b["ring"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    m = Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    n = None
    for e in b["edges"]:
        if e["i"] == i:
            n = e["normal"]
    return m, (np.asarray(n, float) if n else None)


def _ctx(cell):
    S = surfaces(cell)
    bx = SBox(*D.cells[cell]["bounds"])
    return dict(S=S, bx=bx,
                grass=_uni([S.get("grass"), S.get("yard")]),
                pave=S.get("pavement") or shapely.Polygon(),
                car=S.get("carriageway") or shapely.Polygon(),
                blds=_uni([b.poly() for b in D.in_cell("buildings", cell)]),
                RL=_roads_near(bx), trees=[(p["x"], p["y"]) for p in D.points.get("tree", [])])


def _run_pts(L, us, off, pave, toward0):
    """fence line: points `off` past the carriageway edge, pushed further while they
    would stand on the pavement"""
    pts = []
    for u in us:
        p = np.asarray(L.interpolate(u).coords[0])
        t = np.asarray(L.interpolate(min(u + .3, L.length)).coords[0]) - \
            np.asarray(L.interpolate(max(u - .3, 0.0)).coords[0])
        t = t / (np.linalg.norm(t) + 1e-9)
        n = np.array([-t[1], t[0]])
        if n @ toward0 < 0:
            n = -n
        o = off
        for _ in range(8):
            q = p + n * o
            if not pave.contains(Point(q)):
                break
            o += .6
        pts.append((u, q, n, o))
    return pts


def _split(us, gaps):
    """the u range cut at the gap intervals -> list of (a, b) longer than 1.2 m"""
    segs, a = [], float(us[0])
    for g0, g1 in sorted(gaps):
        if g1 < a or g0 > us[-1]:
            continue
        b = min(max(g0, a), float(us[-1]))
        if b > a:
            segs.append((a, b))
        a = max(a, g1)
    if a < us[-1]:
        segs.append((a, float(us[-1])))
    return [(s0, s1) for s0, s1 in segs if s1 - s0 > 1.2]


def _drive_line(b, L, C):
    """gravel drive: from the carriageway edge to the wall that faces the road"""
    c = np.asarray(Point(b["centre"]).coords[0])
    P0 = np.asarray(L.interpolate(L.project(Point(b["centre"]))).coords[0])
    ub = c - P0
    ub = ub / (np.linalg.norm(ub) + 1e-9)
    a = P0 + ub * 2.0                                   # a start inside the asphalt
    for _ in range(30):                                 # ...walked out to its edge
        if not C["car"].contains(Point(a)):
            break
        a += ub * .2
    best, score = None, -2
    for e in b["edges"]:
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        m = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
        d = P0 - m
        dn = np.linalg.norm(d)
        if dn < .5:
            continue
        s = np.asarray(e["normal"], float) @ (d / dn) - e["party"]
        if s > score:
            best, score = (m, np.asarray(e["normal"], float)), s
    if best is None:
        return None
    m, n = best
    end = m + n * .4
    if math.dist(a, end) < 3 or math.dist(a, end) > 60:
        return None
    return LineString([a, end])


def _layout(b, C):
    """everything this building needs at the street: fence runs, gate, drive, path"""
    fr = _front(b, C["RL"])
    if fr is None:
        return None
    _, r, L = fr
    w = r["width"]
    door, _nrm = _door(b)
    if door is None:
        return None
    rr = rng(b["id"], "yard")
    P0 = L.interpolate(L.project(door))
    toward = np.asarray(door.coords[0]) - np.asarray(P0.coords[0])
    if np.linalg.norm(toward) < 1.0:
        return None
    toward = toward / np.linalg.norm(toward)
    us_c = [L.project(Point(xy)) for xy in b["ring"]]
    u0, u1 = max(.5, min(us_c) - 2.5), min(L.length - .5, max(us_c) + 2.5)
    if u1 - u0 < 3:
        return None
    off = w / 2 + FENCE_OFF + rr.random() * 1.2
    us = np.arange(u0, u1 + .01, .9)
    pts = _run_pts(L, us, off, C["pave"], toward)
    gaps = []
    # the worn path runs from the front door to the gate in the fence
    gpt = min(pts, key=lambda p: float(np.linalg.norm(p[1] - np.asarray(door.coords[0]))))
    path = LineString([door.coords[0], gpt[1]]).buffer(PATH_W / 2, cap_style=2)
    path = path.difference(C["blds"].buffer(.25)).intersection(C["grass"])
    if path.is_empty or path.area < 2:
        path = None
    else:
        gaps.append((L.project(door) - .8, L.project(door) + .8))
    drive = None
    if b["kind"] in ("garage", "garages"):
        drive = _drive_line(b, L, C)
    elif rr.random() < .45:
        drive = _drive_line(b, L, C)
    if drive is not None:
        ud = L.project(Point(drive.interpolate(.5).coords[0]))
        gaps.append((ud - DRIVE_W / 2 - .3, ud + DRIVE_W / 2 + .3))
        drive = drive.difference(C["blds"].buffer(.2)).difference(C["car"])
        if drive.is_empty:
            drive = None
    runs = []
    for a0, b0 in _split(us, gaps):
        sel = [p for p in pts if a0 - 1e-6 <= p[0] <= b0 + 1e-6]
        if len(sel) < 2:
            continue
        ln = LineString([p[1] for p in sel]).intersection(C["bx"])
        ln = ln.difference(C["blds"].buffer(.3)).difference(C["pave"].buffer(.1))
        for q in shapely.get_parts(ln):
            if q.geom_type == "LineString" and q.length > 1.2:
                runs.append(q)
    return dict(runs=runs, path=path, drive=drive, rr=rr, L=L, w=w, pts=pts, door=door)


def _fence(m, run, b):
    """one fence run: faded profile sheet on concrete posts, a clipped hedge, or a low
    wall with a metal rail"""
    rr = rng(b["id"], "fence")
    pts = np.asarray([tuple(c) for c in run.coords])
    z = np.array([ground(*p) for p in pts])
    k = rr.random()
    if k < .45:                                             # profile sheet on posts
        col, h = rr.choice(SHEET), rr.uniform(*SHEET_H)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
        I = np.linspace(0, s[-1], max(2, int(round(s[-1] / 2.6)) + 1))
        Q = np.stack([np.interp(I, s, pts[:, 0]), np.interp(I, s, pts[:, 1])], 1)
        QZ = np.interp(I, s, z)
        for i in range(len(Q)):
            m.box("concrete", (Q[i][0], Q[i][1], QZ[i] + (h + .1) / 2 - .1), (.09, .09, h + .1), 0, POSTC)
        for i in range(len(Q) - 1):
            a, bq = Q[i], Q[i + 1]
            d = bq - a
            dn = np.linalg.norm(d)
            if dn < .3:
                continue
            n1 = np.array([d[1], -d[0]]) / dn               # the normal of Wall(a, bq)
            m.wall("metal", Wall(a, bq, QZ[i], QZ[i] + h), color=col)
            m.wall("metal", Wall(bq - n1 * .06, a - n1 * .06, QZ[i + 1], QZ[i + 1] + h), color=col)
    elif k < .75:                                          # clipped hedge
        kit.hedge(m, pts, z, rr.uniform(*HEDGE_H), 0, rng(b["id"], "hedge"))
    else:                                                  # low wall + metal rail
        col, rh = rr.choice(WALLC), rr.uniform(*RAIL_H)
        for i in range(len(pts) - 1):
            a, bq = pts[i], pts[i + 1]
            d = bq - a
            if np.linalg.norm(d) < .2:
                continue
            n1 = np.array([d[1], -d[0]]) / np.linalg.norm(d)
            m.wall("plaster", Wall(a, bq, z[i], z[i] + WALL_H), color=col)
            m.wall("plaster", Wall(bq - n1 * .06, a - n1 * .06, z[i + 1], z[i + 1] + WALL_H), color=col)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
        I = np.linspace(0, s[-1], max(2, int(round(s[-1] / 1.4)) + 1))
        Q = np.stack([np.interp(I, s, pts[:, 0]), np.interp(I, s, pts[:, 1])], 1)
        QZ = np.interp(I, s, z)
        for i in range(len(Q) - 1):
            for hh in (rh, rh - .35):
                m.tube("metal_dark", [[Q[i][0], Q[i][1], QZ[i] + hh], [Q[i + 1][0], Q[i + 1][1], QZ[i + 1] + hh]], .022, 4, RAILC)
        for i in range(len(Q)):
            m.box("metal", (Q[i][0], Q[i][1], QZ[i] + (WALL_H + rh) / 2), (.045, .045, rh - WALL_H), 0, RAILC)


def build(cell, m, lod):
    if lod:                                                 # far away: none of this
        return
    C = _ctx(cell)
    for b in D.in_cell("buildings", cell):
        lay = _layout(b, C)
        if lay is None:
            continue
        for run in lay["runs"]:
            _fence(m, run, b)
        if lay["path"] is not None:
            pm = PATHS[int(rng(b["id"], "path").random() * 3) % 3]
            m.drape(pm, lay["path"], .10, 2, PATHCOL[pm])
        if lay["drive"] is not None:
            m.drape("gravel", lay["drive"], .09, 2)
        if lay["rr"].random() < .3:                         # clothes line in the side yard
            _cloth(m, b, lay, C)


def _cloth(m, b, lay, C):
    """two posts and a wire across the side yard, parallel to the road"""
    rr = rng(b["id"], "cloth")
    L = lay["L"]
    door = lay["door"]
    ud = L.project(door)
    P0 = np.asarray(L.interpolate(ud).coords[0])
    t = np.asarray(L.interpolate(min(ud + .3, L.length)).coords[0]) - \
        np.asarray(L.interpolate(max(ud - .3, 0.)).coords[0])
    t = t / (np.linalg.norm(t) + 1e-9)
    n = np.array([-t[1], t[0]])
    if n @ (np.asarray(door.coords[0]) - P0) < 0:
        n = -n
    us = [L.project(Point(xy)) for xy in b["ring"]]
    uh = (max(us) - min(us)) / 2
    sg = 1 if rr.random() < .5 else -1
    a = P0 + t * sg * (uh + 2.0) + n * 3.0
    bq = a - n * (5.0 + rr.random() * 4.0)
    for p in (a, bq):
        if not C["grass"].contains(Point(p)) or C["blds"].contains(Point(p)) or R.in_lane(p[0], p[1], .5):
            return
    za, zb = ground(*a), ground(*bq)
    m.box("wood", (a[0], a[1], za + CLOTH_H / 2), (.09, .09, CLOTH_H), 0, "#8a7a68")
    m.box("wood", (bq[0], bq[1], zb + CLOTH_H / 2), (.09, .09, CLOTH_H), 0, "#8a7a68")
    m.tube("metal_dark", [[a[0], a[1], za + CLOTH_H], [bq[0], bq[1], zb + CLOTH_H]], .012, 4, "#8b8f92")


# ---------------------------------------------------------------- props
CARS = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "minivan", "vaz"]


def place(cell):
    C = _ctx(cell)
    for b in D.in_cell("buildings", cell):
        rr = rng(b["id"], "yard")
        lay = _layout(b, C)
        if lay is None:
            continue
        if lay["drive"] is not None and rr.random() < .7:          # a car in the drive
            d = lay["drive"]
            for t in (.62, .7, .78, .86):                          # only off the pavement
                p = np.asarray(d.interpolate(t).coords[0])
                if C["pave"].contains(Point(p)) or C["car"].contains(Point(p)) \
                   or C["blds"].buffer(1.0).contains(Point(p)) or R.in_lane(p[0], p[1], .3) \
                   or min(math.dist(p, q) for q in C["trees"]) < 1.8:
                    continue
                v = np.asarray(d.interpolate(1.0).coords[0]) - np.asarray(d.interpolate(0.0).coords[0])
                yield "vehicles/" + CARS[int(rng(b["id"], "car").random() * len(CARS)) % len(CARS)], \
                    p[0], p[1], ground(p[0], p[1]), math.degrees(math.atan2(v[1], v[0])), 1.0
                break
        for _u, q, n, _o in lay["pts"][::6]:                        # shrubs inside the fence
            r2 = rng(round(q[0], 1), round(q[1], 1), "bush")
            if r2.random() < .45:
                p = q - n * 1.3
                if C["grass"].contains(Point(p)) and not C["blds"].contains(Point(p)) \
                   and not R.in_lane(p[0], p[1], .3):
                    nm = "trees/thuja" if r2.random() < .4 else "trees/shrub"
                    yield nm, p[0], p[1], ground(p[0], p[1]), r2.uniform(0, 360), .8 + r2.random() * .5
        if b["area"] > 110 and rr.random() < .18:                   # a table in the big garden
            p = np.asarray(lay["door"].coords[0]) - lay["pts"][len(lay["pts"]) // 2][2] * 6.0
            if C["grass"].contains(Point(p)) and not C["blds"].contains(Point(p)) \
               and not R.in_lane(p[0], p[1], .5):
                yield "furniture/picnic_table", p[0], p[1], ground(p[0], p[1]), rr.uniform(0, 360), 1.0