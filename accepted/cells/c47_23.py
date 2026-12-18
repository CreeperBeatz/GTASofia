"""c47_23 - villa quarter off Vasil Levski east: streets Konstantin Fotinov, Baba Tonka,
Stanislav Dospevski, Han Kradom, Velbuzhd. 1-3 storey houses with front gardens, rows of
garages and a few small brick blocks of the 1947-85 years.

The generic modules leave the front yards empty (no mapped lines, areas or paths here), so
this file lays what a resident's ground really looks like:
  - worn footpaths from every front door across the grass to the pavement (soil, +11 cm,
    so they show over the yard patches and sink under the pavement slab),
  - concrete aprons in front of the garage doors, with a few cars parked on them,
  - clothes lines, raised flower beds and tyre planters in the gardens,
  - the front doors the brick blocks lack (no entrances mapped): one per block at a bay
    joint, so no window is covered.
All heights come from ground(x, y); nothing stands in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R
from parts.entrances import entrance

# vertex colour can only DARKEN the soil texture (russet #7a6851 underneath), so a footpath
# needs a near-white cool tint: #dce9f6 lands at ~#695f4e, worn earth, not an oil stain.
PATH_TINT = ("#dce9f6", "#d0dcea", "#c6d2de")
CONC = "#8f8c86"               # weathered concrete, same as the ground module's aprons
PATH_Z = .11                   # over yard patches (.06), under the pavement slab (.13)
PATH_W = 1.05
STOP = ("carriageway", "pavement", "path_paved", "path_unpaved", "tram_bed", "water",
        "cut", "parking", "steps", "cycleway", "building")
FABRIC = ["#c8c2b4", "#7a8894", "#a86860", "#d8d2c0", "#8a94a0"]
FLOWER = ["#b04a3c", "#d8b23c", "#c06a86", "#e0dcc8", "#7a4a8c"]
TYRE = "#26282a"

# the eight blocks that get the brick archetype in this cell (gen/overrides/c47_23.json)
BRICK = ("w178167066", "w178168999", "w178262661", "w178164599", "w178169021",
         "w426919045", "w178167086", "w426919084")


def _wall_at(b, i):
    ring = b["ring"]
    p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
    L = float(np.hypot(*(q - p)))
    d = (q - p) / L
    return p, d, L, np.array([d[1], -d[0]])       # origin, along, length, outward normal


def _free_edge(b, min_len=6.5):
    """The edge facing the street, as the house/brick archetypes pick their door wall."""
    e = [e for e in (b["edges"] or []) if e["party"] < .5 and e["len"] >= min_len]
    if not e: return None
    return max(e, key=lambda e: e["len"] * (2.2 if e.get("road_dist", 99) < 20 else 1.4 if "road_dist" in e else 1))


def _house_door(b):
    """(point, outward normal) of the front door the house archetype cuts, or None."""
    e = _free_edge(b)
    if not e: return None
    p, d, L, nrm = _wall_at(b, e["i"])
    bay = 3.4 + .8 * min(1.0, max(0.0, (Polygon(b["ring"]).area - 160) / 120))
    n = max(1, round(L / bay))
    if n < 3: return None
    s = L / n
    du = (n // 2) * s + (s - 1.0) / 2 + .5
    return p + d * du, nrm


def _brick_door(b, cb, S, others):
    """(point, outward normal, u along the wall, edge) of a stair door at a bay joint.
    The wall farthest from a road is preferred: the entrance steps and lamp must not
    reach into a traffic lane, and a street wall of these blocks sits close to the kerb."""
    cands = [e for e in (b["edges"] or []) if e["party"] < .5 and e["len"] >= 6.5]
    if not cands: return None
    for e in sorted(cands, key=lambda e: -e.get("road_dist", 99)):
        p, d, L, nrm = _wall_at(b, e["i"])
        n = max(1, round(L / 3.2)); s = L / n
        u = (n // 2) * s
        q0 = p + d * u
        ok = True
        for t in (.6, 1.4, 2.2):
            q = q0 + nrm * t
            if (not cb.buffer(-.6).contains(Point(q)) or R.in_lane(q[0], q[1], .25)
                    or _class_at(S, q[0], q[1]) in STOP or any(g.contains(Point(q)) for g in others)):
                ok = False; break
        if ok: return q0, nrm, u, e
    return None


def _class_at(S, x, y):
    for k, g in S.items():
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return k
    return None


def _ribbon(m, pts, w, zoff, mat, colors, r):
    """Worn strip along a polyline, each corner on the terrain; per-segment tint so the
    strip mottles like a real worn path instead of reading as one painted band."""
    for a, b in zip(pts[:-1], pts[1:]):
        u = b - a; L = float(np.hypot(*u))
        if L < .05: continue
        u = u / L; nv = np.array([-u[1], u[0]]) * (w / 2)
        a1, a2, b1, b2 = a - nv, a + nv, b - nv, b + nv
        m.quad(mat, (a1[0], a1[1], ground(a1[0], a1[1]) + zoff), (b1[0], b1[1], ground(b1[0], b1[1]) + zoff),
               (b2[0], b2[1], ground(b2[0], b2[1]) + zoff), (a2[0], a2[1], ground(a2[0], a2[1]) + zoff),
               r.choice(colors))


def _walk_out(start, nrm, cb, S, others, trees, lights):
    """Points of a footpath from the door outward until hard surface, lane, building or edge."""
    pts = [np.array(start, float) + nrm * .45]
    t = .45
    while t < 26.0:
        t += .8
        q = pts[0] + nrm * t
        if not cb.buffer(-.6).contains(Point(q)): break
        if R.in_lane(q[0], q[1], .25): break
        if any(g.contains(Point(q)) for g in others): break
        if any(math.hypot(q[0] - p["x"], q[1] - p["y"]) < .8 for p in trees): break
        if any(math.hypot(q[0] - p["x"], q[1] - p["y"]) < .5 for p in lights): break
        if _class_at(S, q[0], q[1]) in STOP: break
        pts.append(q)
    return pts


def _clear(x, y, w, d, cb, S, others):
    """True when a rectangle (centre x,y, half w along d, half .9 across) stays on soft ground."""
    nv = np.array([-d[1], d[0]])
    for a in (-1, 1):
        for b in (-1, 1):
            q = np.array([x, y]) + d * (a * w) + nv * (b * .9)
            if not cb.buffer(-.6).contains(Point(q)): return False
            if R.in_lane(q[0], q[1], .25): return False
            if any(g.contains(Point(q)) for g in others): return False
            if _class_at(S, q[0], q[1]) in STOP: return False
    return True


def _clothesline(m, x, y, d, r):
    L = 5.5
    tops = []
    for s in (0.0, L):
        px, py = x + d[0] * s, y + d[1] * s
        z = ground(px, py)
        m.box("wood", (px, py, z + 1.15), (.08, .08, 2.3), math.degrees(math.atan2(d[1], d[0])), "#7a6a56")
        tops.append((px, py, z + 2.22))
    m.tube("metal_dark", [tops[0], tops[1]], .012, 4, "#4a4d50")
    for k in range(r.randint(0, 3)):
        u = r.uniform(.6, L - 1.3); wd = r.uniform(.55, .8); hgt = r.uniform(.7, 1.0)
        a = np.array([tops[0][0] + d[0] * u, tops[0][1] + d[1] * u, tops[0][2]])
        b = a + np.array([d[0] * wd, d[1] * wd, 0.0])
        m.quad("fabric", (a[0], a[1], a[2]), (b[0], b[1], b[2]), (b[0], b[1], b[2] - hgt), (a[0], a[1], a[2] - hgt), r.choice(FABRIC))


def _flowerbed(m, x, y, d, r):
    """2.4 x 1.2 raised bed: wood boards, soil, a few flower heads."""
    nv = np.array([-d[1], d[0]])
    hw, hh = 1.2, .6
    ang = math.degrees(math.atan2(d[1], d[0]))
    for cx, cy, sx, sy in ((0, -hh, 2 * hw, .07), (0, hh, 2 * hw, .07), (-hw, 0, .07, 2 * hh), (hw, 0, .07, 2 * hh)):
        px, py = x + d[0] * cx + nv[0] * cy, y + d[1] * cx + nv[1] * cy
        m.box("wood", (px, py, ground(px, py) + .10), (sx, sy, .20), ang, "#8a7a64")
    m.polygon("soil", [(x + d[0] * a + nv[0] * b, y + d[1] * a + nv[1] * b)
                       for a, b in ((-hw + .06, -hh + .06), (hw - .06, -hh + .06), (hw - .06, hh - .06), (-hw + .06, hh - .06))],
              lambda xs, ys: ground(xs, ys) + .12, color="#6a5844")
    for k in range(r.randint(5, 9)):
        a = r.uniform(-hw + .25, hw - .25); b = r.uniform(-hh + .2, hh - .2)
        px, py = x + d[0] * a + nv[0] * b, y + d[1] * a + nv[1] * b
        s = r.uniform(.14, .24); z = ground(px, py) + .2
        m.quad("soil", (px - s, py - s, z), (px + s, py - s, z), (px + s, py + s, z), (px - s, py + s, z), r.choice(FLOWER))


def _tyres(m, x, y, d, r):
    """A row of four old tyres half sunk, as a garden edge."""
    for k in range(4):
        a = (k - 1.5) * .78
        px, py = x + d[0] * a, y + d[1] * a
        z = ground(px, py)
        ring = [(px + .33 * math.cos(t), py + .33 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
        m.tube("rubber", [(a[0], a[1], z + .10) for a in ring], .13, 6, TYRE)


def build(cell, m, lod):
    if lod: return                                     # far views: the yard reads fine without
    S = surfaces(cell)
    cb = cell_box(cell)
    bs = D.in_cell("buildings", cell)
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    lights = [p for p in D.points.get("light_pole", []) if p.get("cell") == cell]
    polys = {b["id"]: Polygon(b["ring"]) for b in bs}
    shapely.prepare(list(polys.values()))

    for b in bs:
        bid, kind = b["id"], b["kind"]
        r = rng(bid, "yard")
        others = [g for oid, g in polys.items() if oid != bid]
        if bid in BRICK:
            site = _brick_door(b, cb, S, others)
            if site:
                p, nrm, u, e = site
                i = e["i"]; ring = b["ring"]
                w = Wall(ring[i], ring[(i + 1) % len(ring)], b.z0, b.z1)
                entrance(m, w, u, b.zg - b.z0, 0, "brick", rng(bid, "door"))
        else:
            site = _house_door(b)
        if site and kind in ("house", "yes", "apartments", "residential"):
            p, nrm = site[0], site[1]
            pts = _walk_out(p, nrm, cb, S, others, trees, lights)
            if len(pts) >= 3:
                _ribbon(m, pts, PATH_W * r.uniform(.9, 1.15), PATH_Z, "soil", PATH_TINT, r)
            if kind == "house":
                if r.random() < .16:
                    lat = np.array([-nrm[1], nrm[0]]) * r.choice([-1, 1]) * r.uniform(2.5, 4.0)
                    x, y = p[0] + nrm[0] * r.uniform(4.5, 7.0) + lat[0], p[1] + nrm[1] * r.uniform(4.5, 7.0) + lat[1]
                    if _clear(x, y, 3.2, nrm, cb, S, others):
                        _clothesline(m, x - nrm[0] * 2.75, y - nrm[1] * 2.75, nrm, r)
                elif r.random() < .14:
                    lat = np.array([-nrm[1], nrm[0]]) * r.choice([-1, 1]) * r.uniform(2.0, 3.5)
                    x, y = p[0] + nrm[0] * 1.7 + lat[0], p[1] + nrm[1] * 1.7 + lat[1]
                    if _clear(x, y, 1.3, nrm, cb, S, others):
                        _flowerbed(m, x, y, np.array([-nrm[1], nrm[0]]), r)
                elif r.random() < .10:
                    lat = np.array([-nrm[1], nrm[0]]) * r.choice([-1, 1]) * r.uniform(2.5, 4.0)
                    x, y = p[0] + nrm[0] * 1.3 + lat[0], p[1] + nrm[1] * 1.3 + lat[1]
                    if _clear(x, y, 1.7, nrm, cb, S, others):
                        _tyres(m, x, y, np.array([-nrm[1], nrm[0]]), r)

        if kind in ("garage", "garages"):
            e = [e for e in (b["edges"] or []) if e["party"] < .5 and e["len"] >= 2.7]
            if not e: continue
            e = min(e, key=lambda e: e.get("road_dist", 99))
            p, d, L, nrm = _wall_at(b, e["i"])
            depth = 3.4
            while depth > 1.2:
                mid = p + d * (L / 2) + nrm * depth
                if not (R.in_lane(mid[0], mid[1], .25) or _class_at(S, mid[0], mid[1]) in STOP
                        or any(g.contains(Point(mid)) for g in others)):
                    break
                depth -= .6
            if depth < 1.4: continue
            cols = max(2, int(L / 1.6))
            for k in range(cols):
                u0, u1 = L * k / cols + .05, L * (k + 1) / cols - .05
                a1, a2 = p + d * u0, p + d * u1
                b1, b2 = a1 + nrm * depth, a2 + nrm * depth
                m.quad("concrete", (a1[0], a1[1], ground(*a1) + .11), (b1[0], b1[1], ground(*b1) + .11),
                       (b2[0], b2[1], ground(*b2) + .11), (a2[0], a2[1], ground(*a2) + .11), CONC)


CARS = ("punto", "hatch", "logan", "wagon", "suzuki", "compact", "saloon", "merc", "tucson", "hatch5", "vaz", "minivan")


def place(cell):
    """A few cars nose-in on the garage aprons, where the garages' own yards hold them."""
    S = surfaces(cell)
    cb = cell_box(cell)
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("garage", "garages"): continue
        r = rng(b["id"], "cars")
        e = [e for e in (b["edges"] or []) if e["party"] < .5 and e["len"] >= 2.7]
        if not e: continue
        e = min(e, key=lambda e: e.get("road_dist", 99))
        p, d, L, nrm = _wall_at(b, e["i"])
        n = max(1, int(L // 3.0))
        for k in range(n):
            if r.random() > .55: continue
            u = (k + .5) * L / n
            x, y = p[0] + d[0] * u + nrm[0] * 2.0, p[1] + d[1] * u + nrm[1] * 2.0
            if not cb.contains(Point(x, y)): continue
            if R.in_lane(x, y, .4): continue
            if _class_at(S, x, y) in STOP: continue
            yield "vehicles/" + r.choice(CARS), x, y, ground(x, y) + .10, math.degrees(math.atan2(-nrm[1], -nrm[0])) + r.uniform(-6, 6), 1.0