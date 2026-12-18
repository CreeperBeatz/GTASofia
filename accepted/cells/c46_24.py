"""c46_24 - the village-like quarter of Letostroy / Lepenets / Pop Gruyo / Selimitza.

What the shared modules leave empty here: the front yards. Every house sits on an open
lawn: no worn path from the gate to the door, no low garden fence at the street edge,
no clothes lines, no aprons in front of the garage rows, no transformer hut. This file
adds those, small and few, the way the place really is: 1 m wide worn paths of slabs or
dirt, plaster or tube fences 0.9-1.1 m high with a gap at the gate, clothes lines in the
side yards, concrete aprons in front of the garages, one transformer hut on the lawn.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.1          # worn path width, m
GATE_W = 1.8          # opening left in the fence at the gate
FENCE_H = (0.85, 1.1) # low garden fence height range
MARCH = 0.25          # step of the outward search for the street edge of the yard
FENCE_SET = 0.5       # fence stands this far in front of the pavement / lane edge
SLAB, DIRT = .6, .4   # share of paths of concrete slabs (rest: worn dirt)


def _u(sur, *cls):
    g = [sur[k] for k in cls if k in sur and sur[k] is not None and not sur[k].is_empty]
    return shapely.union_all(g) if g else shapely.MultiPolygon()


def _wall(b, i):
    r = b.ring
    return Wall(r[i], r[(i + 1) % len(r)], 0, 0)


def _out(b, sur, u, n, t_max=9.0, stop=None):
    """March outwards from (u along the wall, n = outward normal); return the distance
    up to the first point that hits pavement / road / another building or a traffic lane."""
    o = np.asarray(u[:2], dtype=float)
    stop = stop if stop is not None else _u(sur, "pavement", "path_paved", "carriageway", "building")
    t = 0.0
    while t < t_max:
        t += MARCH
        p = o + n * t
        if stop.contains(Point(*p)) or R.in_lane(p[0], p[1], .6):
            return max(t - MARCH, 0.0)
    return t_max


def _seg_ok(pts, hard, box, lane=.45, clr=.25):
    """Every point of a fence / cloth line must stand inside the cell, out of the
    traffic lane and clear of the neighbours' walls."""
    x0, y0, x1, y1 = box
    for x, y in pts:
        if x < x0 + 2.2 or x > x1 - 2.2 or y < y0 + 2.2 or y > y1 - 2.2: return False
        if R.in_lane(x, y, lane): return False
        if any(poly.distance(Point(x, y)) < clr for poly in shapely.get_parts(hard)): return False
    return True


# ------------------------------------------------------------------ worn front paths
def _paths(m, b, sur, hard, r):
    eds = b.get("entrances") or []
    if not eds: return
    e = eds[0]
    w = _wall(b, e["edge"])
    d = w.at(e["at"], 0, 0.05)
    door = np.asarray(d[:2], dtype=float)
    n = w.n
    t = _out(b, sur, door, n)
    if t < 1.2: return
    t = min(t, 7.0)
    pts = [door, door + n * t]
    box = cell_box(b["cell"]).bounds
    strip = LineString(pts).buffer(PATH_W / 2, cap_style=2)
    strip = strip.intersection(shapely.box(*box)).intersection(_u(sur, "yard", "grass"))
    if strip.is_empty or strip.area < 1.0: return
    mat = "paving" if r.random() < SLAB else "soil"
    m.drape(mat, strip, .03, 1.0)


# ------------------------------------------------------------------ low garden fences
def _fence(m, b, sur, hard, r, cell):
    """A low fence at the street edge of the yard, with a gap at the gate.
    plaster with a coping, or metal tube posts and rails. Returns the fence line
    (a, b, n) so place() can put shrubs along it."""
    eds = b.get("entrances") or []
    w = _wall(b, eds[0]["edge"]) if eds else _wall(b, (b.main_edge() or {}).get("i", 0))
    L = w.L
    if L < 4.0: return
    u = w.at(L / 2, 0, 0)[:2]
    t = _out(b, sur, np.asarray(u, dtype=float), w.n)
    d = t - FENCE_SET
    if d < 1.3 or d > 6.5: return
    box = cell_box(cell).bounds
    gate = w.at(eds[0]["at"], 0, d)[:2] if eds else None
    segs = []
    if gate:
        gu = min(max(e["at"] for e in eds[:1]), L - 1.0)
        g0, g1 = gu - GATE_W / 2, gu + GATE_W / 2
        if g0 > .6: segs.append((.35, g0))
        if g1 < L - .6: segs.append((g1, L - .35))
    else:
        segs.append((.35, L - .35))
    # every segment must stay inside the cell, out of the traffic lane, clear of walls
    keep = []
    for u0, u1 in segs:
        if u1 - u0 < 1.0: continue
        samples = [w.at(u0 + (u1 - u0) * k / 12, 0, d)[:2] for k in range(13)]
        if not _seg_ok(samples, hard, box): continue
        keep.append((u0, u1))
    if not keep: return
    kind = r.random()
    h = r.uniform(*FENCE_H)
    for u0, u1 in keep:
        p0, p1 = w.at(u0, 0, d), w.at(u1, 0, d)
        zg = ground((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        if kind < .5:                                            # plaster wall, coping on top
            col = r.choice(["#d8d4c6", "#cfc9ba", "#dcd6c4"])
            m.wall("plaster", Wall(p0[:2], p1[:2], zg - .1, zg + h), color=col)
            m.box("concrete", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zg + h + .04),
                  (u1 - u0, .34, .08), w.angle, "#a9a49a")
            n = max(2, int((u1 - u0) / 2.6) + 1)                 # posts break the long run
            for k in range(n):
                q = w.at(u0 + (u1 - u0) * k / (n - 1), 0, d)
                m.box("concrete", (q[0], q[1], zg + h / 2 - .05), (.16, .16, h + .1), w.angle, "#b3ac9c")
        elif kind < .8:                                          # metal tube: posts + two rails
            for k in range(int((u1 - u0) / 2.2) + 2):
                uu = min(u0 + k * 2.2, u1)
                q = w.at(uu, 0, d)
                m.box("metal", (q[0], q[1], zg + h / 2), (.06, .06, h), w.angle, "#6d7073")
            for hh in (.55, h - .12):
                m.tube("metal", [(*w.at(u0, 0, d)[:2], zg + hh), (*w.at(u1, 0, d)[:2], zg + hh)], .022, 5, "#6d7073")
    return w, d


# ------------------------------------------------------------------ clothes lines
def _lines(m, b, r, cell, hard):
    """A wire between two poles in the side yard, with two cloths hanging."""
    party = {e["i"]: e for e in (b.get("edges") or [])}
    cand = [i for i, w in enumerate([_wall(b, i) for i in range(len(b.ring))])
            if w.L > 6 and not (party.get(i) and party[i]["party"] > .5)]
    if not cand: return
    box = cell_box(cell).bounds
    w = r.choice([_wall(b, i) for i in cand])
    d = 1.6
    # poles and wire must stay inside the cell, out of the lane and out of sheds
    samples = [w.at(u, 0, d)[:2] for u in (1.2, w.L / 2, w.L - 1.2)]
    if not _seg_ok(samples, hard, box): return
    zs = []
    for u in (1.2, w.L - 1.2):
        p = w.at(u, 0, d)
        zg = ground(p[0], p[1])
        m.tube("metal", [(p[0], p[1], zg - .05), (p[0], p[1], zg + 2.2)], .03, 5, "#8b8f92")
        zs.append(zg + 2.15)
    p0, p1 = w.at(1.2, 0, d), w.at(w.L - 1.2, 0, d)
    m.tube("metal", [(p0[0], p0[1], zs[0]), (p1[0], p1[1], zs[1])], .012, 4, "#9aa0a4")
    for k in (0.3, 0.55):                                        # two cloths, muted
        u = 1.2 + (w.L - 2.4) * k
        q = w.at(u, 0, d)
        c = r.choice(["#a8574d", "#7d8288", "#b9b1a0", "#5e6970"])
        wd = 1.1
        m.quad("fabric", (q[0], q[1], zs[0] - .05), (*w.at(u + wd, 0, d)[:2], zs[0] - .05),
               (*w.at(u + wd, 0, d)[:2], zs[0] - 1.25), (q[0], q[1], zs[0] - 1.25), c)


# ------------------------------------------------------------------ garage / shed courts
def _aprons(m, sur, hard, cell):
    box = cell_box(cell).bounds
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("garages", "garage", "shed", "warehouse", "carport"): continue
        r = rng(b["id"], "court")
        g = Polygon(b.ring).buffer(2.0, join_style=2).difference(_u(sur, "building", "carriageway", "pavement"))
        g = g.intersection(shapely.box(*box))
        if g.is_empty or g.area < 8: continue
        mat = {"garages": "paving", "garage": "paving", "shed": "gravel",
               "warehouse": "asphalt_old", "carport": "gravel"}[b["kind"]]
        m.drape(mat, g, .02, 2.0)


# ------------------------------------------------------------------ transformer hut
def _huts(m, sur, hard):
    """One small concrete substation on the open lawn, away from lanes and houses."""
    r = rng("c46_24", "hut")
    spots = [sur.get("yard"), sur.get("grass")]
    spot = None
    for _ in range(80):
        x, y = r.uniform(7405, 7595), r.uniform(3205, 3395)
        p = Point(x, y)
        if not any(g is not None and g.contains(p) for g in spots): continue
        if R.in_lane(x, y, 2.0): continue
        if any(poly.distance(p) < 2.5 for poly in shapely.get_parts(hard)): continue
        spot = (x, y)
        break
    if not spot: return
    x, y = spot
    zg = ground(x, y)
    rot = r.uniform(0, 180)
    m.box("concrete", (x, y, zg + .12), (2.6, 1.8, .24), rot, "#8f8b82")          # plinth
    m.box("concrete", (x, y, zg + 1.3), (2.4, 1.6, 2.1), rot, "#b3aea2")          # body
    m.box("concrete", (x, y, zg + 2.42), (2.6, 1.8, .14), rot, "#9d9990")         # roof slab
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for off in (-.55, .55):                                                        # two door leaves
        dx, dy = x + c * off * 1.0 - s * .82, y + s * off * 1.0 + c * .82
        m.box("metal", (dx, dy, zg + 1.25), (1.0, .06, 1.9), rot, "#7d8286")
    for k in range(3):                                                             # vent slits
        dx, dy = x - c * 1.22, y - s * 1.22
        m.box("metal_dark", (dx - s * (k - 1) * .5, dy + c * (k - 1) * .5, zg + 1.9), (.06, .4, .12), rot, "#3a3d40")


def build(cell, m, lod):
    sur = surfaces(cell)
    hard = _u(sur, "building")
    if lod >= 1:
        _aprons(m, sur, hard, cell)
        return
    r = rng(cell, "yard")
    for b in D.in_cell("buildings", cell):
        k = b["kind"]
        if k in ("garages", "garage", "shed", "warehouse", "carport"): continue
        rr = rng(b["id"], "yard2")
        _paths(m, b, sur, hard, rr)
        if rr.random() < .75:
            _fence(m, b, sur, hard, rr, cell)
        if rr.random() < .18:
            _lines(m, b, rr, cell, hard)
    _aprons(m, sur, hard, cell)
    _huts(m, sur, hard)


# ------------------------------------------------------------------ props
def place(cell):
    """Benches under the trees by the gravel street, bins by a few gates, shrub rows
    along two fences, fruit trees in side yards."""
    sur = surfaces(cell)
    hard = _u(sur, "building")
    r = rng(cell, "props")

    # benches: on the lawn by the two trees at the bend of 577-ма
    for (x, y, tx, ty) in ((7508.5, 3352.0, 7522.0, 3366.0), (7516.0, 3326.0, 7531.0, 3340.0)):
        if not _free(x, y, sur, hard): continue
        rot = math.degrees(math.atan2(ty - y, tx - x))
        yield "furniture/bench", x, y, ground(x, y), rot, .95 + .1 * r.random()

    # bins beside four gates (on the yard or the pavement, never in the lane)
    n = 0
    for b in D.in_cell("buildings", cell):
        if n >= 4: break
        eds = b.get("entrances") or []
        if not eds or b["kind"] in ("garages", "garage", "shed", "warehouse"): continue
        w = _wall(b, eds[0]["edge"])
        p = w.at(eds[0]["at"], 0, 0)
        x, y = p[0] + w.n[0] * 1.5, p[1] + w.n[1] * 1.5
        if not _free(x, y, sur, hard, clear=.5, ok=("yard", "grass", "pavement")): continue
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
        n += 1

    # shrub rows along two fences and fruit trees in side yards
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("garages", "garage", "shed", "warehouse"): continue
        rr = rng(b["id"], "yard2")
        if rr.random() < .75 and b.get("entrances"):
            w = _wall(b, b["entrances"][0]["edge"])
            if w.L > 6:
                d, gu = 2.6, b["entrances"][0]["at"]
                for u in np.arange(1.0, w.L - .5, 1.6):
                    if abs(u - gu) < 1.3: continue                  # keep the gate clear
                    p = w.at(float(u), 0, d)
                    if _free(p[0], p[1], sur, hard, clear=.4):
                        yield "trees/shrub" if rr.random() < .6 else "trees/shrub_b", \
                              p[0], p[1], ground(p[0], p[1]), r.uniform(0, 360), .32 + .14 * rr.random()
        if rr.random() < .22:
            party = {e["i"]: e for e in (b.get("edges") or [])}
            cand = [i for i in range(len(b.ring))
                    if _wall(b, i).L > 5 and not (party.get(i) and party[i]["party"] > .5)]
            if cand:
                w = _wall(b, r.choice(cand))
                p = w.at(w.L * .5, 0, 2.6)
                if _free(p[0], p[1], sur, hard, clear=1.2):
                    yield "trees/fruit", p[0], p[1], ground(p[0], p[1]), r.uniform(0, 360), .9 + .25 * rr.random()


def _free(x, y, sur, hard, clear=0.0, ok=("yard", "grass")):
    if R.in_lane(x, y, .3): return False
    p = Point(x, y)
    if hard.contains(p): return False
    if clear and any(poly.distance(p) < clear for poly in shapely.get_parts(hard)): return False
    for k in ok:
        g = sur.get(k)
        if g is not None and g.contains(p): return True
    return False