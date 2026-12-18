"""c08_-10, the Boyana villa quarter at the foot of Vitosha (Голяма могила / Детски мир / Сири дол).

The houses stand 6-12 m back from narrow 6 m streets behind their own gardens; the map data
has no plot lines, so the garden edges are derived here: a fence line parallel to the street
at the plot depth of each house, with a gate where the front path crosses, a worn path and a
concrete apron to the door, hedges and flowerbeds along the fence. Fences are a mix of the
real things: brick or plaster plinth with metal rails, plastered garden wall with a coping,
plank fence, corrugated sheet for the yards, and plain hedges where that is all there is.
Stands alone: gen/cells files must not import each other.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- colours, all muted / sun-faded
PLASTER = ["#e9e3d3", "#ece4d2", "#e4dcc6", "#ddd5c0", "#e6e0d0", "#d9d2bc"]   # lime-wash white, what most garden walls here are
OCHRE = ["#d9c9a8", "#cbb08e", "#d3b49c"]                                       # the fewer sun-faded ochre plots
WOOD = ["#8a7a68", "#7a6a56", "#9a8a74", "#6e5f4e"]
METAL, METAL_D = "#70767a", "#5d666c"
COPING = "#a49e93"
HEDGE_C = ["#4a5d3a", "#556b3f", "#3f5233"]
PATH_MAT = ["paving_slab", "paving_slab", "concrete", "gravel"]
PATH_COL = ["#b7b2a6", "#b1aba0", "#a8a297"]                       # worn slabs, not new concrete
DRIVE_COL = ["#a5a096", "#aca69a", "#9b9488"]
CARHL = {"punto": 2.0, "compact": 1.9, "hatch": 2.0, "hatch5": 2.2, "logan": 2.15, "suzuki": 1.8, "saloon": 2.2,
         "merc": 2.2, "wagon": 2.3, "tucson": 2.2, "q7": 2.3, "minivan": 2.3, "vaz": 2.0}   # half length of each model
DRIVE_MAT = ["concrete", "concrete", "paving_slab", "gravel"]
FENCE_H = {"rail": 1.15, "wall": 1.62, "wood": 1.78, "mesh": 1.65}


def _tan(ln, s):
    p0, p1 = ln.interpolate(max(0, s - .5)), ln.interpolate(min(ln.length, s + .5))
    t = np.asarray(p1.coords[0]) - np.asarray(p0.coords[0])
    return t / max(1e-9, np.linalg.norm(t))


def _nor(ln, s):
    t = _tan(ln, s)
    return np.array([-t[1], t[0]])


def _side(ln, p):
    """+1 left of the line, -1 right: which side of the street a point is on."""
    xy = np.asarray(p.coords[0] if hasattr(p, "coords") else p, dtype=float)
    s = ln.project(Point(xy))
    t = _tan(ln, s)
    return 1.0 if float(t[0] * (xy[1] - ln.interpolate(s).y) - t[1] * (xy[0] - ln.interpolate(s).x)) > 0 else -1.0


def _offset(ln, side, F, step):
    """The line of the street pushed F metres to one side, sampled every step metres."""
    out = []
    for s in np.arange(0, ln.length + 1e-6, step):
        n = _nor(ln, s)
        out.append(tuple(np.asarray(ln.interpolate(s).coords[0]) + n * side * F))
    n = _nor(ln, ln.length)
    out.append(tuple(np.asarray(ln.interpolate(ln.length).coords[0]) + n * side * F))
    return out


def _slice(ls, a, b, step=1.0):
    """Part of a line between arclengths a..b, following the line itself."""
    ss = np.arange(a, b + 1e-6, step)
    ss = np.unique(np.r_[ss, b]) if b - a > 1e-6 else np.array([a, b])
    return LineString([ls.interpolate(s) for s in ss])


def _rect(p, q, t):
    p = (p.x, p.y) if hasattr(p, "x") else p
    q = (q.x, q.y) if hasattr(q, "x") else q
    d = np.asarray([q[0] - p[0], q[1] - p[1]]); d /= max(1e-9, np.linalg.norm(d))
    n = np.array([-d[1], d[0]]) * t / 2
    a, b = np.asarray(p, dtype=float), np.asarray(q, dtype=float)
    return [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)]


def _plan(cell):
    """Everything this cell adds, decided once per building so build() and place() agree."""
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0], bx[1], bx[2], bx[3])
    pav = surfaces(cell).get("pavement")
    blds = D.in_cell("buildings", cell)
    polys = {b["id"]: Polygon(b.ring) for b in blds}
    roads = [(R.line(r), r["width"]) for r in R.drivable() if R.line(r).distance(clip) < 60]
    lanes = shapely.union_all([ln.buffer(w / 2 - .1 + .15, cap_style=2) for ln, w in roads])
    houses = shapely.union_all([p.buffer(.45) for p in polys.values()])
    shapely.prepare(lanes); shapely.prepare(houses)
    out = dict(fences=[], hedges=[], grounds=[], tufts=[], props=[], cars=[])
    for b in blds:
        f = _garden(b, clip, pav, roads, lanes, houses, polys, blds)
        for k in out: out[k] += f[k] if f else []
    return out


def _garden(b, clip, pav, roads, lanes, houses, polys, blds):
    """Fence line, gate, path, drive, hedges of one house: or None if it has no street garden."""
    r = rng(b["id"], "garden")
    poly = polys[b["id"]]
    if not poly.intersects(clip): return None
    near = [(ln.distance(poly), ln, w) for ln, w in roads if ln.distance(poly) < 45]
    if not near: return None
    _, ln, w = min(near, key=lambda t: t[0])
    c = Point(b["centre"][:2])
    side = _side(ln, c)
    # the free street-facing edge carries the front door, so the gate stands in front of it
    q = ln.interpolate(ln.project(c))
    best, bs = None, .15
    for e in b["edges"]:
        if e["party"] > .5: continue
        i = e["i"]
        mid = (np.asarray(b["ring"][i]) + np.asarray(b["ring"][(i + 1) % len(b["ring"])])) / 2
        v = np.asarray(q.coords[0]) - mid
        s = float(np.dot(e["normal"], v) / max(1e-6, np.linalg.norm(v)))
        if s > bs: bs, best = s, (mid, e)
    if best is None: return None
    emid, e = best
    wall_d = ln.distance(Point(emid))
    F = w / 2 + .6 + r.uniform(0, .5)
    if F > wall_d - 1.6:                                   # house almost at the street
        F = max(w / 2 + .4, wall_d - 1.6)
        if F < w / 2 + .2: return None
    if pav is not None:                                   # never fence across the pavement: step inwards until clear
        for _ in range(4):
            pts = _offset(ln, side, F, 2.0)
            if not shapely.intersects(pav.buffer(.2), LineString(pts)): break
            F += .5
        else: return None
        if F > wall_d - 1.2: return None
    else:
        pts = _offset(ln, side, F, 2.0)
    # span along the street: this frontage plus a little garden, cut at the neighbours
    sm = ln.project(c)
    a0 = min(ln.project(Point(p)) for p in b["ring"]) - 2.5
    a1 = max(ln.project(Point(p)) for p in b["ring"]) + 2.5
    for o in blds:
        if o["id"] == b["id"]: continue
        oc = Point(o["centre"][:2])
        if _side(ln, oc) != side or ln.distance(oc) > 32: continue
        so = ln.project(oc)
        if so > a1: a1 = min(a1, (so + sm) / 2)
        elif so < a0: a0 = max(a0, (so + sm) / 2)
    for o in D.buildings:                                 # also neighbours in the next cell
        if o["id"] == b["id"]: continue
        oc = Point(o["centre"][:2])
        if poly.distance(oc) > 25 or _side(ln, oc) != side: continue
        so = ln.project(oc)
        if so > a1: a1 = min(a1, (so + sm) / 2)
        elif so < a0: a0 = max(a0, (so + sm) / 2)
    if a1 - a0 < 4: return None
    keep = [p for p in pts if a0 <= ln.project(Point(p)) <= a1]
    if len(keep) < 2: return None
    line = LineString(keep).intersection(clip)
    if line.is_empty: return None
    line = line.difference(lanes)
    nb = [Polygon(o["ring"]).buffer(.5) for o in D.buildings if o["id"] != b["id"] and Point(o["centre"][:2]).distance(c) < 30]
    if nb: line = line.difference(shapely.union_all(nb))
    line = line.difference(houses)
    runs = [list(map(tuple, g.coords)) for g in shapely.get_parts(line) if g.geom_type == "LineString" and g.length > 2.5]
    if not runs: return None
    # the gate: a gap in the fence in front of the door, split every run at it
    sd = ln.project(Point(emid))
    kind = r.choices(["rail", "wall", "wood", "mesh", "hedge"], [.38, .30, .17, .08, .07])[0]
    gap = 2.2 if kind == "wall" else 2.6
    t = _tan(ln, sd)
    nf = np.array([-t[1], t[0]]) * side                       # from the fence towards the house
    gc = np.asarray(ln.interpolate(sd).coords[0]) + nf * F    # gate in the middle of the street-facing edge
    gd = t                                                    # along the fence
    gate_ok = clip.buffer(-.3).covers(Point(*(gc - gd * gap / 2))) and clip.buffer(-.3).covers(Point(*(gc + gd * gap / 2)))
    gp, gq = tuple(gc - gd * gap / 2), tuple(gc + gd * gap / 2)
    fr = []
    for run in runs:
        ls = LineString(run); L = ls.length
        a, bb = (ls.project(Point(gp)), ls.project(Point(gq))) if gate_ok else (0, 0)
        if not gate_ok or bb - a < .4:
            fr.append(run); continue
        for g in (_slice(ls, 0, a), _slice(ls, bb, L)):
            if g.length > 2.5: fr.append(list(map(tuple, g.coords)))
    if not fr: return None
    wc = r.choice(PLASTER) if r.random() < .65 else r.choice(OCHRE)      # wall / rail plinth tone, per plot
    fences = dict(runs=fr, kind=kind, col=wc, hk=r.uniform(.94, 1.06),   # every plot's wall a little higher or lower
                  wcol=r.choice(WOOD), mcol=r.choice([METAL, METAL_D, "#7d6a58"]),
                  gates=[(gp, gq)] if gate_ok else [])
    res = dict(fences=[fences], hedges=[], grounds=[], tufts=[], props=[], cars=[])
    # hedges just inside the fence, unless the hedge is the boundary itself
    if kind == "hedge" or r.random() < .5:
        off = .1 if kind == "hedge" else .8
        for run in fr:
            hr = LineString([tuple(np.asarray(p) + nf * off) for p in run]).difference(houses)
            for g in shapely.get_parts(hr):
                if g.geom_type == "LineString" and g.length > 3:
                    res["hedges"].append(dict(pts=list(map(tuple, g.coords)), h=r.uniform(1.0, 1.3), col=r.choice(HEDGE_C)))
    # gate leaf, flowerbeds, path and drive
    if gate_ok:
        for s in (-1, 1):
            if r.random() < .55:
                bp = gc + gd * s * (gap / 2 + 1.2) + nf * 1.0
                bed = sbox(-.9, -.7, .9, .7)
                bed = shapely.affinity.rotate(bed, math.degrees(math.atan2(gd[1], gd[0])), origin=(0, 0))
                bed = shapely.affinity.translate(bed, bp[0], bp[1]).intersection(clip).difference(houses)
                if bed.is_empty: continue
                res["grounds"].append(("soil", bed, None, None))
                rp = bed.representative_point()
                for _ in range(3):
                    res["tufts"].append((float(rp.x + r.uniform(-.7, .7)), float(rp.y + r.uniform(-.5, .5)), r.uniform(.35, .6)))
        door = emid - np.asarray(e["normal"]) * .2
        if clip.buffer(-.6).covers(Point(door)):     # houses straddling the cell edge keep their path in the neighbour
            res["grounds"].append(("path", LineString([tuple(gc - nf * .7), tuple(gc + nf * .3), tuple(door)]), r.choice(PATH_MAT), r.choice(PATH_COL)))
        res["props"].append(dict(kind="postbox", at=tuple(gc + nf * .5 + gd * 1.6), rot=math.degrees(math.atan2(-nf[1], -nf[0]))))
        if r.random() < .25:
            res["props"].append(dict(kind="bollards", at=tuple(gc - nf * .5), d=tuple(gd)))
        if r.random() < .55:                                  # a shrub or two beside the gate
            for s in (-1, 1):
                if r.random() < .6:
                    sp = gc + gd * s * (gap / 2 + .9) + nf * .6
                    res["props"].append(dict(kind="shrub", at=tuple(sp), sc=r.uniform(.8, 1.25)))
        deep = wall_d - F                                    # only deep plots have room for a car in the yard
        model = r.choice(["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "q7", "minivan", "vaz"])
        hl = CARHL[model]
        car = None
        if deep >= 2 * hl + 1.0 and r.random() < .45:
            din = r.uniform(hl + .4, deep - hl - .5)
            at = gc + nf * din
            cq = shapely.affinity.translate(shapely.affinity.rotate(sbox(-hl, -.95, hl, .95),
                  math.degrees(math.atan2(-nf[1], -nf[0])), origin=(0, 0)), at[0], at[1])
            near = [Polygon(o["ring"]) for o in D.buildings if Point(o["centre"][:2]).distance(c) < 30]
            if not any(cq.intersects(p) for p in near):      # neighbours' corners reach towards the street too
                car = dict(at=tuple(at), din=din, rot=math.degrees(math.atan2(-nf[1], -nf[0])), model=model)
                res["cars"].append(car)
        if car:                                              # a worn apron under the car in the yard
            res["grounds"].append(("drive", LineString([tuple(gc - nf * .7), tuple(gc + nf * (car["din"] + .6))]), r.choice(DRIVE_MAT), r.choice(DRIVE_COL)))
        elif clip.buffer(-.6).covers(Point(door)) and r.random() < .6:
            res["grounds"].append(("drive", LineString([tuple(gc - nf * .7), tuple(gc + nf * .4), tuple(door)]), r.choice(DRIVE_MAT), r.choice(DRIVE_COL)))
    return res


# ---- the pieces
def _fence(m, f):
    kind = f["kind"]
    if kind == "hedge": return
    for run in f["runs"]:
        ls = LineString(run); L = ls.length
        n = max(1, int(math.ceil(L / 2.6)))
        pts = [ls.interpolate(L * i / n) for i in range(n + 1)]
        zg = [ground(p.x, p.y) for p in pts]
        for i in range(n):
            p, q = pts[i], pts[i + 1]
            z0 = min(zg[i], zg[i + 1]) - .25
            h = FENCE_H[kind] * f.get("hk", 1)
            if kind == "rail":
                m.prism("plaster", _rect(p, q, .30), z0, z0 + .5, color=f["col"], top_color=COPING)
                for hgt in (.8, 1.1):
                    m.tube("rail", [(p.x, p.y, zg[i] + hgt), (q.x, q.y, zg[i + 1] + hgt)], .022, 4, color=f["mcol"])
            elif kind == "wall":
                m.prism("plaster", _rect(p, q, .24), z0, z0 + h, color=f["col"], top_color=COPING)
            elif kind == "wood":
                m.prism("wood", _rect(p, q, .06), z0, z0 + h, color=f["wcol"])
            else:
                m.prism("metal", _rect(p, q, .04), z0, z0 + h, color=f["mcol"])
        if kind == "rail":
            for p, z in zip(pts, zg):
                m.box("concrete", (p.x, p.y, z + .58), (.22, .22, 1.16), 0, f["col"])
        elif kind in ("wood", "mesh"):
            mat = "wood" if kind == "wood" else "metal"
            for p, z in zip(pts, zg):
                m.box(mat, (p.x, p.y, z + .9), (.10, .10, 1.8), 0, f["wcol"] if kind == "wood" else f["mcol"])


def _hedge(m, h):
    ls = LineString(h["pts"]); L = ls.length
    n = max(1, int(math.ceil(L / 1.8)))
    for i in range(n):
        p = ls.interpolate(L * i / n); q = ls.interpolate(L * (i + 1) / n)
        off = np.array([-(q.y - p.y), q.x - p.x]); off /= max(1e-9, np.linalg.norm(off)); off *= .3
        z0 = ground(p.x, p.y) - .05; z1 = z0 + h["h"]
        a = (p.x + off[0], p.y + off[1]); b = (q.x + off[0], q.y + off[1])
        c = (q.x - off[0], q.y - off[1]); d = (p.x - off[0], p.y - off[1])
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        m.quad("hedge", (*a, z0), (*b, z0), (*b, z1), (*a, z1), h["col"], uv)
        m.quad("hedge", (*c, z0), (*d, z0), (*d, z1), (*c, z1), h["col"], uv)
        m.quad("hedge", (*a, z1), (*b, z1), (*c, z1), (*d, z1), h["col"], uv)


def _tuft(m, x, y, s, r):
    z = ground(x, y)
    for k in range(2):
        a = r.uniform(0, math.pi)
        dx, dy = math.cos(a) * s, math.sin(a) * s
        m.quad("leaf", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + s * .8), (x - dx, y - dy, z + s * .8), "#4a5d3a", [(0, 0), (1, 0), (1, 1), (0, 1)])


def _gate(m, p0, p1, f):
    a, b = np.asarray(p0), np.asarray(p1)
    d = b - a; L = float(np.linalg.norm(d)); d /= max(1e-9, L)
    ang = math.degrees(math.atan2(d[1], d[0]))
    za, zb = ground(*p0), ground(*p1)
    if f["kind"] == "wood":
        m.box("wood", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (za + zb) / 2 + .75), (L, .06, 1.5), ang, f["wcol"])
    else:
        for hgt in (.15, 1.35):
            m.tube("rail", [(p0[0], p0[1], za + hgt), (p1[0], p1[1], zb + hgt)], .025, 4, color=f["mcol"])
        for k in range(1, 6):
            t = k / 6
            x, y = p0[0] + d[0] * L * t, p0[1] + d[1] * L * t
            m.tube("rail", [(x, y, za + .15), (x, y, za + 1.35)], .018, 4, color=f["mcol"])
    for p, z in ((p0, za), (p1, zb)):
        m.box("concrete", (p[0], p[1], z + .6), (.26, .26, 1.2), ang, COPING)


def build(cell, m, lod):
    if lod: return
    P = _plan(cell)
    for f in P["fences"]:
        _fence(m, f)
        for (p0, p1) in f["gates"]: _gate(m, p0, p1, f)
    for h in P["hedges"]: _hedge(m, h)
    for kind, geom, mat, col in P["grounds"]:
        if kind == "soil":
            m.drape("soil", geom, dz=.08, step=2)
        else:
            wid, dz = (1.15, .12) if kind == "path" else (3.0, .09)
            m.ribbon(mat, list(map(tuple, geom.coords)), wid, lambda xs, ys: ground(xs, ys) + dz, color=col)
    for t in P["tufts"]:
        _tuft(m, t[0], t[1], t[2], rng(t[0], t[1], "tuft"))


def place(cell):
    P = _plan(cell)
    box = sbox(*D.cells[cell]["bounds"])
    for p in P["props"]:
        x, y = p["at"]
        if not box.covers(Point(x, y)): continue
        if p["kind"] == "postbox":
            yield "furniture/postbox", x, y, ground(x, y), p["rot"], 1.0
        elif p["kind"] == "bollards":
            d = np.asarray(p["d"])
            for s in (-1.7, 1.7):
                xx, yy = x + d[0] * s, y + d[1] * s
                if not box.covers(Point(xx, yy)): continue
                yield "furniture/bollard", xx, yy, ground(xx, yy), 0, 1.0
        elif p["kind"] == "shrub":
            yield "trees/shrub", x, y, ground(x, y), 0, p["sc"]
    for c in P["cars"]:                                          # wheels on whatever surface the apron has
        x, y = c["at"]
        if not box.covers(Point(x, y)): continue
        z = ground(x, y) + .06
        for kind, geom, mat, col in P["grounds"]:
            if kind in ("path", "drive") and geom.buffer(1.5 if kind == "drive" else .9).covers(Point(x, y)):
                z = ground(x, y) + (.13 if kind == "path" else .10)
                break
        yield "vehicles/" + c["model"], x, y, z, c["rot"], 1.0