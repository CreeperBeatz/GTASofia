"""c46_14 - villa neighbourhood south-west of Hristo Botev.

The automatic modules lay the roads, pavements, map trees and kerb-side cars;
what is missing here is the life of a villa street:
  - worn slab / gravel paths from every street-facing house to the pavement,
  - gravel driveways with a parked car at the end,
  - low front-yard fences (painted palissade, metal bars, clipped hedge)
    parallel to the pavement, with a gate gap where the path or drive crosses,
  - clothes lines in the back yards,
  - a few steel bins by the fence gates and containers by the sheds.
Everything is derived from the map data and seeded with rng(building id),
so every run gives the same cell.
"""
import math, functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, kit
from ks import roads as R

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.35                # worn path from house to pavement
PAD_W, PAD_L = 3.2, 6.5      # gravel driveway
FENCE_H = 1.15               # front-yard fence
FENCE_SETBACK = 2.4          # fence line beyond the carriageway edge
GATE_W = 1.7                 # gap in the fence where a path / drive crosses
LINE_H = 2.0                 # clothes wire height
STEP = 2.5                   # terrain-following step for fences

PAL = ("#79a988", "#6f9a80", "#84a88e", "#7aa78f")          # painted palissade (photo 117)
WOOD = "#98826a"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"
CONCRETE = "#b2aea5"
CAP = "#b5b1a8"
SLAB = ("#c9c3b6", "#c2bcae", "#cec8ba", "#bfb9ab")         # worn paving slabs, light tints
CLOTH = ("#a8574a", "#5a6773", "#c9c2b2", "#87977a")        # muted laundry
CARS = ["logan", "punto", "hatch", "wagon", "suzuki", "saloon", "merc", "tucson", "minivan", "vaz"]


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _strip(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), float)


def _along(a, b, step=STEP):
    """Points from a to b in <= step-metre pieces, with ground z."""
    L = math.dist(a, b)
    n = max(1, int(math.ceil(L / step)))
    P = np.array([(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)])
    return P, _gz(P)


@functools.lru_cache(None)
def _facts(cell):
    """Everything the cell file needs, computed once from the map data."""
    bx = D.cells[cell]["bounds"]
    inset = SBox(bx[0] + 1.0, bx[1] + 1.0, bx[2] - 1.0, bx[3] - 1.0)
    near = SBox(*bx).buffer(30)
    lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                               for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                               and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(lanes); shapely.prepare(hs)
    roads = [(r, R.line(r)) for r in R.drivable() if R.line(r).intersects(near)]
    paths, drives, fences, lines, bins = [], [], [], [], []
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "apartments"):
            continue
        e = b.main_edge()
        if e.get("party", 0) > .5 or "road_dist" not in e:
            continue
        ring = b.ring; i = e["i"]
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        c = b.poly().centroid
        # nearest drivable road
        best = min(roads, key=lambda rl: rl[1].distance(Point(mid)))
        r, line = best
        hw = r["width"] / 2
        Q = nearest_points(line, Point(mid))[0]     # point on the road line
        s = line.project(Point(mid))
        t0 = line.interpolate(max(0, s - .5)); t1 = line.interpolate(min(line.length, s + .5))
        t = np.array([t1.x - t0.x, t1.y - t0.y]); t /= np.linalg.norm(t) or 1
        u = np.array([Q.x - mid[0], Q.y - mid[1]])
        du = np.linalg.norm(u)
        if du < 3:
            continue
        u /= du
        end = (Q.x - u[0] * (hw + 1.7), Q.y - u[1] * (hw + 1.7))
        pline = LineString([mid, end])
        if e["road_dist"] <= 20 and not hs.contains(pline.interpolate(.5, normalized=True)):
            w = PATH_W * rng(b.id, "pathw").uniform(.9, 1.12)
            mat = "gravel" if rng(b.id, "pathm").random() < .3 else "paving_slab"
            col = None if mat == "gravel" else rng(b.id, "pathc").choice(SLAB)
            pp = pline.buffer(w / 2, cap_style=2).intersection(inset)
            if not pp.is_empty:
                paths.append(dict(id=b.id, poly=pp, mat=mat, col=col, line=pline, rd=e["road_dist"]))
        # gravel drive with a car (houses with room for a verge); -u goes from the road back to the house
        if 5.5 <= e["road_dist"] <= 16 and rng(b.id, "drive").random() < .30:
            a0 = (Q.x - u[0] * (hw + 1.9), Q.y - u[1] * (hw + 1.9))
            a1 = (a0[0] - u[0] * PAD_L, a0[1] - u[1] * PAD_L)
            n = (-u[1], u[0])
            pad = Polygon([(a0[0] - n[0] * PAD_W / 2, a0[1] - n[1] * PAD_W / 2),
                           (a1[0] - n[0] * PAD_W / 2, a1[1] - n[1] * PAD_W / 2),
                           (a1[0] + n[0] * PAD_W / 2, a1[1] + n[1] * PAD_W / 2),
                           (a0[0] + n[0] * PAD_W / 2, a0[1] + n[1] * PAD_W / 2)])
            if pad.intersects(inset.exterior):
                pad = pad.intersection(inset)
            if not pad.is_empty and pad.area > 6 and not pad.intersects(hs):
                cc = (a0[0] - u[0] * (PAD_L - 2.2), a0[1] - u[1] * (PAD_L - 2.2))
                if not lanes.contains(Point(cc)) and not hs.contains(Point(cc)):
                    drives.append(dict(id=b.id, poly=pad, car=rng(b.id, "car").choice(CARS),
                                       x=cc[0], y=cc[1], rot=math.degrees(math.atan2(-u[1], -u[0])),
                                       line=LineString([a0, a1])))
        # low front fence, parallel to the pavement, gate gaps at the crossings
        if 3.6 <= e["road_dist"] <= 16 and rng(b.id, "fence").random() < .5:
            Lf0 = rng(b.id, "fencel").uniform(9, 15)
            segs, la = [], None
            for k in (1.0, .7, .45):                       # shrink until the run clears every building
                Lf = Lf0 * k
                A = (Q.x - t[0] * Lf / 2 - u[0] * (hw + FENCE_SETBACK), Q.y - t[1] * Lf / 2 - u[1] * (hw + FENCE_SETBACK))
                B = (Q.x + t[0] * Lf / 2 - u[0] * (hw + FENCE_SETBACK), Q.y + t[1] * Lf / 2 - u[1] * (hw + FENCE_SETBACK))
                la = LineString([A, B]).intersection(inset)
                if la.is_empty:
                    continue
                cand = shapely.get_parts(la) if la.geom_type == "MultiLineString" else [la]
                cand = [sg for sg in cand if sg.geom_type == "LineString" and sg.length > 3.5]
                if cand and not any(sg.intersects(hs) for sg in cand):
                    segs = cand
                    break
            if not segs:
                continue
            kind = rng(b.id, "fencek").choices(["palissade", "bars", "hedge"], [.45, .30, .25])[0]
            crossings = [pline] + ([d["line"] for d in drives if d["id"] == b["id"]])
            gate_pts = []
            for cl in crossings:
                g = cl.intersection(la)
                if g.is_empty:
                    continue
                pts = shapely.get_parts(g) if g.geom_type in ("MultiPoint", "GeometryCollection") else [g]
                for gp in pts:
                    if gp.geom_type == "Point":
                        gate_pts.append((gp.x, gp.y))
            fences.append(dict(id=b.id, segs=segs, kind=kind, gate_pts=gate_pts, t=t, u=u,
                               Q=(Q.x, Q.y), path=pline))
        # clothes line in the back yard: the whole span must be clear of buildings and lanes
        if rng(b.id, "line").random() < .18:
            poly = b.poly(); rad = math.sqrt(poly.area / math.pi)
            for extra in (4.5, 2.5):
                p = (c.x + (c.x - Q.x) / du * (rad + extra), c.y + (c.y - Q.y) / du * (rad + extra))
                pp = Point(p)
                a = (p[0] - t[0] * 2.4, p[1] - t[1] * 2.4); b2 = (p[0] + t[0] * 2.4, p[1] + t[1] * 2.4)
                span = LineString([a, p, b2])
                if (inset.contains(pp) and inset.contains(Point(a)) and inset.contains(Point(b2))
                        and not span.intersects(hs) and not span.intersects(lanes)):
                    lines.append(dict(id=b.id, x=p[0], y=p[1], t=t, cloth=rng(b.id, "cloth").sample(CLOTH, 2)))
                    break
        # bin by the fence gate
        if rng(b.id, "bin").random() < .14 and fences and fences[-1]["id"] == b["id"]:
            f = fences[-1]
            g = f["path"].intersection(LineString([f["segs"][0].coords[0], f["segs"][0].coords[-1]]))
            if not g.is_empty:
                gp = shapely.get_parts(g)[0] if g.geom_type != "Point" else g
                if gp.geom_type == "Point":
                    bp = (gp.x - f["u"][0] * .9, gp.y - f["u"][1] * .9)
                    if inset.contains(Point(bp)) and not hs.contains(Point(bp)) and not lanes.contains(Point(bp)):
                        bins.append((b.id, bp[0], bp[1]))
    if len(fences) > 12:
        fences = fences[:12]
    return dict(paths=paths, drives=drives, fences=fences, lines=lines, bins=bins,
                inset=inset, lanes=lanes, hs=hs)


def _fence(m, P, z, kind, r, lod):
    """One fence run: painted palissade, metal bars on a base, or a clipped hedge."""
    if lod >= 1:                                   # far: one flat strip per run
        if kind == "hedge":
            kit.hedge(m, P, z, FENCE_H, lod, r)
        else:
            col = {"palissade": r.choice(PAL), "bars": METAL}[kind]
            _strip(m, "wood" if kind == "palissade" else "metal", P, z, -.05, FENCE_H * .92, col)
        return
    if kind == "hedge":
        kit.hedge(m, P, z, FENCE_H, lod, r)
        return
    if kind == "palissade":
        col = r.choice(PAL)
        _strip(m, "concrete", P, z, -.12, .12, CONCRETE)                    # low base
        L = LineString(P).length
        n = max(1, int(L / .28))
        for k in range(n + 1):                                               # boards
            s = L * k / n
            i = min(int(np.searchsorted(np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))], s, "right")) - 1, len(P) - 2)
            i = max(i, 0)
            x, y = P[i]; zz = z[i]
            hw2 = .06
            nx, ny = -(P[min(i + 1, len(P) - 1), 1] - y), (P[min(i + 1, len(P) - 1), 0] - x)
            nl = math.hypot(nx, ny) or 1; nx, ny = nx / nl * hw2, ny / nl * hw2
            _ds(m, "wood", (x - nx, y - ny, zz + .1), (x + nx, y + ny, zz + .1),
                (x + nx, y + ny, zz + FENCE_H), (x - nx, y - ny, zz + FENCE_H), col)
        _strip(m, "wood", P, z, FENCE_H * .35, FENCE_H * .35 + .09, "#6f5f4c")   # rails
        _strip(m, "wood", P, z, FENCE_H * .8, FENCE_H * .8 + .09, "#6f5f4c")
    else:                                                                      # bars on concrete base
        col = RUST if r.random() < .12 else METAL if r.random() < .5 else METAL_D
        _strip(m, "concrete", P, z, -.15, .42, CONCRETE)
        L = LineString(P).length
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        npost = max(2, int(round(s[-1] / 2.5)) + 1)
        for k in np.linspace(0, s[-1], npost):
            i = min(max(int(np.searchsorted(s, k, "right")) - 1, 0), len(P) - 2)
            m.box("metal", (P[i, 0], P[i, 1], z[i] + .42 + (FENCE_H - .46) / 2), (.08, .08, FENCE_H - .46),
                  color=col, bottom=False)
        nb = max(1, int(L / .5))
        for k in range(nb + 1):
            u = s[-1] * k / nb
            i = min(max(int(np.searchsorted(s, u, "right")) - 1, 0), len(P) - 2)
            x, y, zz = P[i, 0], P[i, 1], z[i] + .42
            dx, dy = P[min(i + 1, len(P) - 1), 0] - x, P[min(i + 1, len(P) - 1), 1] - y
            l2 = math.hypot(dx, dy) or 1; nx, ny = -dy / l2 * .022, dx / l2 * .022
            cb = RUST if r.random() < .15 else col
            _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz),
                (x + nx, y + ny, zz + FENCE_H - .46), (x - nx, y - ny, zz + FENCE_H - .46), cb)
        _strip(m, "metal", P, z, FENCE_H - .04, FENCE_H + .01, col)           # top rail


def build(cell, m, lod):
    F = _facts(cell)
    step = 2 if lod == 0 else 8
    for p in F["paths"]:                                   # worn paths house -> pavement
        m.drape(p["mat"], p["poly"], .10, step, p["col"])
    for d in F["drives"]:                                  # gravel driveways
        m.drape("gravel", d["poly"], .09, step)
    for f in F["fences"]:                                  # front-yard fences with gate gaps
        r = rng(f["id"], "fencebuild")
        for sg in f["segs"]:
            a = np.array(sg.coords[0], float); b = np.array(sg.coords[-1], float)
            L = float(np.linalg.norm(b - a))
            d = (b - a) / L
            # gate gaps: project each crossing point onto this segment
            cuts = []
            for gp in f["gate_pts"]:
                g = np.array(gp, float)
                tt = float(np.dot(g - a, d))
                if .4 < tt < L - .4 and np.linalg.norm(g - (a + d * tt)) < 1.2:
                    cuts.append(tt)
            pieces, s0 = [], 0.0
            for tt in sorted(cuts):
                if tt - GATE_W / 2 - s0 > 1.0:
                    pieces.append((s0, tt - GATE_W / 2))
                s0 = tt + GATE_W / 2
            if L - s0 > 1.0:
                pieces.append((s0, L))
            for (p0, p1) in pieces:
                P, z = _along(tuple(a + d * p0), tuple(a + d * p1))
                _fence(m, P, z, f["kind"], r, lod)
    for ln in F["lines"]:                                  # clothes lines in the back yards
        r = rng(ln["id"], "linebuild")
        t = ln["t"]; n = (-t[1], t[0])
        a = (ln["x"] - t[0] * 2.2, ln["y"] - t[1] * 2.2); b = (ln["x"] + t[0] * 2.2, ln["y"] + t[1] * 2.2)
        za, zb = ground(*a), ground(*b)
        if lod == 0:
            m.tube("metal", [(a[0], a[1], za), (a[0], a[1], za + LINE_H + .3)], .035, 4, METAL_D)
            m.tube("metal", [(b[0], b[1], zb), (b[0], b[1], zb + LINE_H + .3)], .035, 4, METAL_D)
            m.tube("metal_dark", [(a[0], a[1], za + LINE_H), (b[0], b[1], zb + LINE_H)], .012, 3)
            for k, col in enumerate(ln["cloth"]):
                u0, u1 = .15 + k * .45, .15 + k * .45 + .3
                p0 = (a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0)
                p1 = (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)
                zz0 = za + (zb - za) * u0 + LINE_H; zz1 = za + (zb - za) * u1 + LINE_H
                drop = r.uniform(.55, .8); sw = r.uniform(.06, .16)
                _ds(m, "fabric", (p0[0], p0[1], zz0), (p1[0], p1[1], zz1),
                    (p1[0] + n[0] * sw, p1[1] + n[1] * sw, zz1 - drop),
                    (p0[0] + n[0] * sw, p0[1] + n[1] * sw, zz0 - drop), col)


def place(cell):
    F = _facts(cell)
    for d in F["drives"]:
        yield "vehicles/" + d["car"], d["x"], d["y"], ground(d["x"], d["y"]) + .09, d["rot"], 1.0
    for bid, x, y in F["bins"]:
        yield "furniture/bin_steel", x, y, ground(x, y) + .06, 0.0, 1.0
    # containers by the two sheds on the west side, bags next to them
    for x, y in ((7469.5, 1218.5), (7474.5, 1243.0)):
        if F["inset"].contains(Point(x, y)) and not F["hs"].contains(Point(x, y)) and not F["lanes"].contains(Point(x, y)):
            yield "furniture/container_green", x, y, ground(x, y) + .06, rng("cont", x).choice([0, 90, 180, 270]), 1.0
            yield "furniture/trashbag", x + 1.2, y + .4, ground(x + 1.2, y + .4) + .06, 0.0, 1.0