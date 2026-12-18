"""c30_-23 — Simeonovo North villa quarter (Симеоново – север).

Small plots between winding residential streets (Жул Паскин, Шумако, Елизабет Кларк,
Елиас Канети). The generic modules give houses, roads and trees; what they leave empty
is the yard front: low garden fences (whitewashed plaster, precast panels, wire on
concrete posts) with a gap at the gate, a worn gravel path from gate to the porch,
a few clothes lines and vegetable patches, and the kindergarten yard with its
playground. Heights from ground(x, y); nothing in the traffic lanes.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as SBox
from ks import D, ground, rng, surfaces, Mesh, Wall
from ks import roads as R

# ---- sizes in metres ----
FENCE_OFF = 1.1          # fence line stands this far outside the house wall
GATE_W = 2.2             # gate gap in the fence
WALL_H = (0.9, 1.1)      # plaster wall height
PANEL_H = (1.5, 1.7)     # precast panel fence
WIRE_H = (1.1, 1.25)     # wire fence on posts
POST_STEP = 2.3          # fence posts / panels per run
PATH_W = 1.2             # worn path width
WALLC = ["#e6e0d2", "#ddd6c6", "#e2dccd", "#d9d2c2", "#e8e2d4"]
COPING = "#beb8ab"
PANELC = ["#c9c5ba", "#bfbbae", "#d0ccc0", "#c4c0b4"]
POSTC = "#b0aca0"
METAL = "#8d9194"
CLOTH = ["#d8d4c6", "#b9c2b0", "#c9a9a0", "#e0d8c0"]


def _free(x, y, pad=.6):
    """True where a person-sized object may stand: out of the lanes, out of buildings, in the cell."""
    if R.in_lane(x, y, pad): return False
    for b in D.buildings:
        if b.poly().distance(Point(x, y)) < .4: return False
    return True


def _in_other(x, y, b, pad=.3):
    """True if the point stands inside a building that is not b."""
    p = Point(x, y)
    for o in D.buildings:
        if o is not b and o.poly().buffer(-pad).contains(p): return True
    return False


def _pieces(a, b, step):
    """Split a-b into <=step metres pieces; yields ((x0, y0), (x1, y1))."""
    L = math.dist(a, b)
    n = max(1, round(L / step))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        yield (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), \
              (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)


def _wall_run(m, p, q, h, col):
    """One plaster panel with a coping: a thin prism."""
    d = np.array([q[0] - p[0], q[1] - p[1]])
    L = np.linalg.norm(d)
    if L < .3: return
    u = d / L
    n = np.array([-u[1], u[0]]) * .08
    ring = [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]),
            (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])]
    z0 = min(ground(*p), ground(*q)) - .15
    m.prism("plaster", ring, z0, ground(*p) + h, color=col)
    m.prism("plaster", ring, ground(*p) + h, ground(*p) + h + .07, color=COPING)


def _panel_run(m, p, q, h, col):
    d = np.array([q[0] - p[0], q[1] - p[1]])
    L = np.linalg.norm(d)
    if L < .3: return
    u = d / L
    n = np.array([-u[1], u[0]]) * .03
    ring = [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]),
            (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])]
    z0 = min(ground(*p), ground(*q)) - .1
    m.prism("concrete_panel", ring, z0, ground(*p) + h, color=col)


def _wire_run(m, p, q, h):
    """One wire bay: two concrete posts and two rails."""
    z = ground(*p)
    m.box("concrete", (p[0], p[1], z + h / 2 - .1), (.09, .09, h + .1), color=POSTC)
    qz = ground(*q)
    m.box("concrete", (q[0], q[1], qz + h / 2 - .1), (.09, .09, h + .1), color=POSTC)
    for hv in (.45, h - .15):
        m.tube("metal_dark", [(p[0], p[1], z + hv), (q[0], q[1], qz + hv)], .015, 4)


def _fence(m, a, b, kind, r, house, clip, gate=False):
    """Fence a-b; pieces in a traffic lane, inside another building or outside the cell are left out."""
    L = math.dist(a, b)
    if L < 2.5: return
    if gate:
        g0, g1 = .5 - GATE_W / 2 / L, .5 + GATE_W / 2 / L
        runs = [(a, b, 0.0, g0), (a, b, g1, 1.0)]
    else:
        runs = [(a, b, 0.0, 1.0)]
    h = r.choice(WALL_H) if kind == "wall" else r.choice(PANEL_H) if kind == "panel" else r.choice(WIRE_H)
    col = r.choice(WALLC) if kind == "wall" else r.choice(PANELC)
    for a0, b0, t0, t1 in runs:
        if t1 - t0 < .05: continue
        p = (a0[0] + (b0[0] - a0[0]) * t0, a0[1] + (b0[1] - a0[1]) * t0)
        q = (a0[0] + (b0[0] - a0[0]) * t1, a0[1] + (b0[1] - a0[1]) * t1)
        for p, q in _pieces(p, q, POST_STEP):
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            if R.in_lane(mx, my, .5): continue
            if _in_other(mx, my, house): continue
            if not clip.covers(Point(mx, my)): continue
            if kind == "wall": _wall_run(m, p, q, h, col)
            elif kind == "panel": _panel_run(m, p, q, h, col)
            else: _wire_run(m, p, q, h)


def _path(m, gate, b, clip):
    """Worn gravel path from the gate to a hand's width before the wall."""
    g = Point(gate)
    ex = b.poly().exterior
    near = ex.interpolate(ex.project(g))
    d = math.dist(gate, (near.x, near.y))
    if d < 1.0: return
    k = max(0.0, (d - .5)) / d                      # stop .5 m short of the wall
    end = (gate[0] + (near.x - gate[0]) * k, gate[1] + (near.y - gate[1]) * k)
    if _in_other(end[0], end[1], b, pad=.0): return
    if not clip.covers(Point(end[0], end[1])): return
    for part in R.clear([(gate[0], gate[1], 0), (end[0], end[1], 0)], .3):
        if len(part) < 2: continue
        m.drape("gravel", LineString([(p[0], p[1]) for p in part]).buffer(PATH_W / 2, cap_style=2), .05, step=2, color="#c8c0b2")


def _clothesline(m, c, ang, r):
    """Two posts and a sagging line with a couple of cloths, side yard."""
    u = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    z = ground(*c)
    for s in (-2.2, 2.2):
        p = (c[0] + u[0] * s, c[1] + u[1] * s)
        m.tube("wood", [(p[0], p[1], ground(*p)), (p[0], p[1], ground(*p) + 2.0)], .05, 5)
    p0 = (c[0] - u[0] * 2.2, c[1] - u[1] * 2.2)
    p1 = (c[0] + u[0] * 2.2, c[1] + u[1] * 2.2)
    m.tube("pvc", [(p0[0], p0[1], ground(*p0) + 1.95), (p1[0], p1[1], ground(*p1) + 1.95)], .012, 4)
    for t in (.3, .55, .78):
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        zz = ground(x, y) + 1.9
        w = .8
        n = np.array([-u[1], u[0]]) * w / 2
        m.quad("fabric", (x - n[0], y - n[1], zz), (x + n[0], y + n[1], zz),
               (x + n[0], y + n[1], zz - 1.1), (x - n[0], y - n[1], zz - 1.1), color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod > 0:                      # yard fences are invisible from far
        return
    r = rng(cell, 'yd')
    clip = SBox(*D.cells[cell]["bounds"])
    for b in D.in_cell('buildings', cell):
        if b.kind not in ("house", "apartments") and not (b.kind == "yes" and (b.levels or 1) <= 2):
            continue
        if b.area < 40: continue
        es = [e for e in b.edges if e.get("party", 0) <= .5 and e["len"] >= 5]
        if not es: continue
        es.sort(key=lambda e: -e["len"])
        e = es[0]
        i = e["i"]
        a, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        n = e["normal"]
        a2 = (a[0] + n[0] * FENCE_OFF, a[1] + n[1] * FENCE_OFF)
        q2 = (q[0] + n[0] * FENCE_OFF, q[1] + n[1] * FENCE_OFF)
        kind = r.choice(["wall", "wall", "panel", "wire"])
        _fence(m, a2, q2, kind, r, b, clip, gate=True)
        gate = ((a2[0] + q2[0]) / 2, (a2[1] + q2[1]) / 2)
        if not R.in_lane(*gate, .2):
            _path(m, gate, b, clip)
        # a side yard now and then: clothes line or vegetable patch
        rr = rng(b.id, 'yard')
        if rr.random() < .3 and len(es) > 1:
            e2 = es[1]
            n2 = e2["normal"]
            cx, cy = b.centre
            ang = math.degrees(math.atan2(n2[1], n2[0]))
            px, py = cx + n2[0] * 5.5, cy + n2[1] * 5.5
            u = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
            e0 = (px - u[0] * 2.4, py - u[1] * 2.4)
            e1 = (px + u[0] * 2.4, py + u[1] * 2.4)
            if _free(px, py, 1.0) and _free(*e0, 1.0) and _free(*e1, 1.0):
                _clothesline(m, (px, py), ang, rr)
        if rr.random() < .3:
            e2 = es[-1]
            n2 = e2["normal"]
            cx, cy = b.centre
            px, py = cx + n2[0] * 6.0, cy + n2[1] * 6.0
            if _free(px, py, 2.0):
                u = np.array([n2[0], n2[1]])
                w = np.array([-u[1], u[0]])
                ring = [(px - u[0] * 3 + w[0] * 2, py - u[1] * 3 + w[1] * 2),
                        (px + u[0] * 3 + w[0] * 2, py + u[1] * 3 + w[1] * 2),
                        (px + u[0] * 3 - w[0] * 2, py + u[1] * 3 - w[1] * 2),
                        (px - u[0] * 3 - w[0] * 2, py - u[1] * 3 - w[1] * 2)]
                g = Polygon(ring).intersection(clip)
                if not g.is_empty:
                    m.drape("soil", g, .07, step=2)


# ------------------------------------------------------------------ props
def place(cell):
    r = rng(cell, 'pr')
    # kindergarten yard (w171990448): playground on the side away from Шумако
    k = D.by_id.get("w171990448")
    if k:
        cx, cy = k.centre
        for name, dx, dy, rot in (("furniture/swing", 9, 2.5, 20), ("furniture/slide", 11, -2, 200),
                                  ("furniture/climbing_frame", 8, -4.5, 90), ("furniture/bench", 5.5, 4.5, 160),
                                  ("furniture/bench_iron", 12.5, 2, 250)):
            x, y = cx + dx, cy + dy
            if _free(x, y, 1.0):
                yield name, x, y, ground(x, y), rot, 1.0
    # waste bins by the garage rows and the small apartment blocks
    for bid, dx, dy in (("w171989846", -4, 4.5), ("w171989846", 3, 4.5), ("w398989755", -5, 3.5),
                        ("w171989839", 4, 5), ("w171989806", 5, 4)):
        b = D.by_id.get(bid)
        if not b: continue
        x, y = b.centre[0] + dx, b.centre[1] + dy
        if _free(x, y, .8):
            yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    # a bench or two where the streets meet, under the big trees
    for x, y, rot in ((4252, -6129, 115), (4266, -6120, 295)):
        if _free(x, y, 1.0):
            yield "furniture/bench_iron", x, y, ground(x, y), rot, 1.0