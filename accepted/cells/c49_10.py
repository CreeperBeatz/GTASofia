"""c49_10 — the railway fringe of the depot: a dead-end siding with a buffer stop,
the fan of yard tracks to the west edge, the double-track main line stub in the
SW corner, three НКЖИ service sheds and the unclassified road that feeds them.

The generic modules leave the railway invisible: ground/tram.py only draws D.tram
and rail_tram ways, so every rail_rail way here (the yard siding, the two stubs
of the main line) gets no ballast, no sleepers, no rails at all. This file draws
them house-style — the same constants and call patterns as ground/tram.py, but
with the 1435 gauge of a real railway, not the 1009 tram gauge — adds the worn
gravel spurs from the sheds to the mapped depot footpath, a buffer stop and a
stack of spent sleepers at the dead end, and the street lighting and waste the
data does not carry. Positions come from D, heights from ground().
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.mesh import _offset

CELL = "c49_10"
ROAD_ID = "w221397680"        # the unclassified road through the cell
FOOT_ID = "w1267149701"       # the depot footpath from the road to the SW corner

# --- track, in the style of ground/tram.py but metre gauge 1435
GAUGE = 1.435
RAIL_W = 0.07
RAIL_OFF = GAUGE / 2 + RAIL_W / 2          # 0.7525, rail centre from track centre
SLEEP_L, SLEEP_W, SLEEP_H = 2.6, 0.26, 0.16
SLEEP_PITCH = 0.65
SLEEP_Z0 = 0.02                            # sleeper top sits this far above the ballast
RAIL_BED_H = 0.11                          # rail head above the sleeper head
BALLAST_DZ = 0.08                          # above grass (0.06), yard pads (<=0.055) and the apron (0.08)
RAIL_TINT = "#7d7469"
RAIL_PROF = [(-RAIL_W / 2, 0), (-RAIL_W / 2, RAIL_BED_H), (RAIL_W / 2, RAIL_BED_H), (RAIL_W / 2, 0)]
DUP_R = 2.0                                # centre lines closer than this are one track mapped twice

# --- worn gravel spurs from the sheds to the footpath
SPUR_W = 1.9
SPUR_DZ = 0.09                             # over the grass (0.06) and the apron (0.08), under the pavement (0.13)
SPUR_COL = "#a89a86"
SPUR_MAX = 30.0                            # no spur longer than this

# --- the road and its missing furniture
LAMP_OFF = 4.5                             # m from centre line: on the pavement, outside the 3.15 lane buffer
LAMP_FRACS = (0.12, 0.40, 0.66, 0.90)
CONT_OFF = (3.9, 4.3, 4.7, 5.1, 5.6, 6.1, 6.6, 7.2)


def _box():
    return cell_box(CELL)


def _line(rid):
    r = next((q for q in D.roads if q["id"] == rid), None)
    return LineString([p[:2] for p in r["pts"]]) if r and len(r.get("pts") or []) > 1 else None


# ---------------------------------------------------------------- the railway
def _rail_parts():
    """Rail ways crossing this cell, clipped to it. A way mapped twice a couple of
    metres apart (w106404537 / w700350745 overlap along their whole length) is one
    track: keep the longer. Tracks that only share a junction point stay."""
    bx = _box()
    ways = []
    for r in D.roads:
        if r["kind"] != "rail_rail" or len(r.get("pts") or []) < 2:
            continue
        g = LineString([p[:2] for p in r["pts"]])
        if not g.intersects(bx):
            continue
        clip = g.intersection(bx)
        for q in shapely.get_parts(clip):
            if q.geom_type == "LineString" and q.length > 2:
                ways.append((r["id"], g, q.simplify(0.05)))
    keep = []
    for i, (idi, g, a) in enumerate(ways):
        dup = False
        for j, (_idj, _gj, b) in enumerate(ways):
            if i == j or b.length <= a.length:
                continue                       # only the shorter of a pair is dropped
            n = max(2, int(a.length / 2.0))
            hits = sum(1 for k in range(n + 1) if b.distance(a.interpolate(a.length * k / n)) < DUP_R)
            if hits / (n + 1) > 0.75:
                dup = True
                break
        if not dup:
            keep.append((idi, g, a))
    return keep


def _sleepers(m, part, g, lid):
    """Concrete sleepers, top face only, on the global arc-length pitch of the
    full way so the rows continue across cells (same trick as ground/tram.py)."""
    s0, s1 = g.project(Point(part.coords[0])), g.project(Point(part.coords[-1]))
    for k in range(math.ceil(s0 / SLEEP_PITCH), math.floor(s1 / SLEEP_PITCH) + 1):
        s = k * SLEEP_PITCH
        p = g.interpolate(s)
        if part.distance(p) > 0.4:
            continue
        d = np.asarray([g.interpolate(min(g.length, s + 0.5)).x - p.x, g.interpolate(min(g.length, s + 0.5)).y - p.y])
        l = max(1e-9, math.hypot(*d)); d /= l
        nrm = np.array([-d[1], d[0]])
        zt = ground(p.x, p.y) + BALLAST_DZ + SLEEP_Z0 + SLEEP_H
        w, h = SLEEP_W / 2, SLEEP_L / 2
        Q = lambda a, b: (p.x + d[0] * a + nrm[0] * b, p.y + d[1] * a + nrm[1] * b)
        f = rng(lid + "#" + str(k), "slp").uniform(0.84, 1.06)
        col = "#%02x%02x%02x" % (min(255, int(0xa2 * f)), min(255, int(0x9d * f)), min(255, int(0x92 * f)))
        m.quad("concrete", (*Q(-w, -h), zt), (*Q(w, -h), zt), (*Q(w, h), zt), (*Q(-w, h), zt), color=col)


def _track(m, part, g, lid, lod):
    r2 = np.asarray(part.coords)[:, :2]
    z = lambda xs, ys: ground(xs, ys) + BALLAST_DZ + SLEEP_Z0 + SLEEP_H
    if lod == 0:
        _sleepers(m, part, g, lid)
        for sgn in (1, -1):
            m.sweep("rail", RAIL_PROF, _offset(r2, sgn * RAIL_OFF), z=z, color=RAIL_TINT)
    else:
        for sgn in (1, -1):
            m.ribbon("rail", r2, RAIL_W, z, offset=sgn * RAIL_OFF, color=RAIL_TINT)


def _dead_end(m, parts, road):
    """A yard part that ends in the open, more than 2.5 m inside the cell and
    touched by no other way (the switch points are shared): the end of w1477768840
    at 8100,442. A buffer stop and a stack of spent sleepers make it read as the
    end of a line, not a bug."""
    bx = _box()
    ends = {}
    for idi, _g, p in parts:
        for e in (p.coords[0], p.coords[-1]):
            ends.setdefault((round(e[0], 1), round(e[1], 1)), []).append(idi)
    for k, ids in ends.items():
        if len(ids) != 1 or not bx.buffer(-2.5).contains(Point(k)):
            continue
        e = np.asarray(k, float)
        part = next(p for _i, _g, p in parts if (round(p.coords[0][0], 1), round(p.coords[0][1], 1)) == k
                    or (round(p.coords[-1][0], 1), round(p.coords[-1][1], 1)) == k)
        far = np.asarray(part.coords[0] if (round(part.coords[-1][0], 1), round(part.coords[-1][1], 1)) == k
                         else part.coords[-1], float)
        d = e - far
        d /= max(1e-9, math.hypot(*d))
        n = np.array([-d[1], d[0]])
        if road.distance(Point(*(e + n * 3.0))) < road.distance(Point(*(e - n * 3.0))):
            n = -n                                     # the stack goes away from the road
        ze = ground(e[0], e[1])
        for sgn in (1, -1):                            # two posts, one beam
            p = e + n * sgn * RAIL_OFF
            m.box("metal_dark", (p[0], p[1], ze + BALLAST_DZ + 0.45), (0.16, 0.16, 0.9), 0.0, color="#5d5348")
        m.box("metal_dark", (e[0], e[1], ze + BALLAST_DZ + 0.82), (0.16, RAIL_OFF * 2 + 0.5, 0.22),
              math.degrees(math.atan2(d[1], d[0])) + 90, color="#6e463a")
        base = e + n * 3.4 + d * 5.5                   # spent sleepers stacked beside the end
        ang = math.degrees(math.atan2(d[1], d[0]))
        rr = rng(CELL, "pile")
        for du, dn, lz in ((-0.5, -0.5, 0), (0.5, -0.5, 0), (0.0, 0.55, 0), (-0.25, 0.0, 1), (0.3, 0.1, 1)):
            p = base + np.array([math.cos(math.radians(ang)) * du - math.sin(math.radians(ang)) * dn,
                                 math.sin(math.radians(ang)) * du + math.cos(math.radians(ang)) * dn])
            m.box("concrete", (p[0], p[1], ground(p[0], p[1]) + BALLAST_DZ + SLEEP_H / 2 + lz * SLEEP_H),
                  (SLEEP_W, SLEEP_L, SLEEP_H), ang + 90 + rr.uniform(-3, 3), color=rr.choice(
                      ("#9b978c", "#918d82", "#a29e93", "#8b877c")), bottom=False)


def _yard(m, lod):
    parts = _rail_parts()
    if not parts:
        return
    road = _line(ROAD_ID)
    bed = shapely.union_all([p.buffer(1.9, cap_style=2) for _i, _g, p in parts])
    m.drape("ballast", bed, BALLAST_DZ, 16 if lod else 4)
    for idi, g, part in parts:
        _track(m, part, g, idi, lod)
    if lod == 0 and road is not None:
        _dead_end(m, parts, road)


# ---------------------------------------------------------------- worn spurs
def _spurs(m, lod):
    """Gravel worn from the shed doors to the mapped depot footpath. Only the
    sheds within SPUR_MAX of it; the third shed stands alone and keeps its own
    concrete apron."""
    foot = _line(FOOT_ID)
    if foot is None:
        return
    strips = []
    for b in D.in_cell("buildings", CELL):
        c = np.asarray(b.centre, float)
        poly = b.poly()
        q = foot.interpolate(foot.project(poly.representative_point()))
        q = np.asarray([q.x, q.y])
        if poly.distance(Point(q)) > SPUR_MAX:
            continue
        hit = poly.boundary.intersection(LineString([tuple(c), (q[0], q[1])]))
        pts = [np.asarray(p.coords[0]) for p in getattr(hit, "geoms", [hit]) if p.geom_type == "Point"]
        if not pts:
            continue
        B = min(pts, key=lambda p: math.dist(p, tuple(c)))
        u = (q - B) / max(1e-9, math.dist(B, tuple(q)))
        B = B + u * 0.9                              # start clear of the 0.7 m apron
        strips.append(LineString([B, q]).buffer(SPUR_W / 2, cap_style=2))
    if not strips:
        return
    m.drape("gravel", shapely.union_all(strips), SPUR_DZ, 2.5 if lod == 0 else 5.0, color=SPUR_COL)


def build(cell, m, lod):
    if lod > 1:
        return
    _yard(m, lod)
    _spurs(m, lod)


# ---------------------------------------------------------------- what the place is missing
def _cls(S, p):
    """Surface class a point stands on, or None."""
    pt = Point(p)
    for k, g in S.items():
        if hasattr(g, "contains") and g.contains(pt):
            return k
    return None


def place(cell):
    road = _line(ROAD_ID)
    if road is None:
        return
    bx = _box().buffer(-2.5)
    foot = _line(FOOT_ID)
    S = surfaces(cell)
    trees = [(p["x"], p["y"]) for p in (D.points.get("tree") or []) if p.get("cell") == CELL]
    parts = [(idi, p) for idi, _g, p in _rail_parts()]
    sheds = np.asarray([b.centre for b in D.in_cell("buildings", CELL)], float)
    bc = sheds.mean(axis=0)

    def frame(s):
        q = road.interpolate(s)
        q2 = road.interpolate(min(road.length, s + 0.5))
        d = np.asarray([q2.x - q.x, q2.y - q.y])
        d /= max(1e-9, math.hypot(*d))
        n = np.array([-d[1], d[0]])
        if np.dot(bc - np.asarray([q.x, q.y]), n) < 0:
            n = -n                                     # the side the sheds stand on
        return np.asarray([q.x, q.y]), d, n

    def clear(p, track_min=2.5, tree_min=3.0, foot_min=2.5):
        if not bx.contains(Point(p)):
            return False
        if R.in_lane(p[0], p[1], 0.3):
            return False
        if foot is not None and foot.distance(Point(p)) < foot_min:
            return False
        if any(math.dist(p, _p) < tree_min for _p in trees):
            return False
        return all(Point(p).distance(c) > track_min for _i, c in parts)

    # --- street lighting along the depot side of the road
    s0 = road.project(Point(8005, 575))
    s1 = road.project(Point(8115, 478))
    for f in LAMP_FRACS:
        s = s0 + (s1 - s0) * f
        p, d, n = frame(s)
        p = p + n * LAMP_OFF
        if not clear(p, track_min=6.0):
            continue
        z = ground(p[0], p[1]) + (0.13 if _cls(S, p) == "pavement" else 0.06)
        rot = math.degrees(math.atan2(-n[1], -n[0]))    # arm over the road
        yield "lights/lamp_steel", p[0], p[1], z, rot, 1.0

    # --- waste by the footpath entrance: one container, bins, bags
    s_c = road.project(Point(8103, 466))
    cont = None
    for off in CONT_OFF:
        p, d, n = frame(s_c)
        p = p + n * off
        cls = _cls(S, p)
        if cls not in ("grass", "bare", "yard", "industrial"):
            continue
        if not clear(p, track_min=4.0):
            continue
        cont = (p, d, n)
        break
    if cont is None:
        return
    p, d, n = cont
    z = ground(p[0], p[1]) + 0.06
    rot = math.degrees(math.atan2(d[1], d[0]))
    yield "furniture/container", p[0], p[1], z, rot, 1.0
    for k in (-3.2, 2.9):
        s2 = s_c + k
        if s2 < 0 or s2 > road.length:
            continue
        q, _d2, _n2 = frame(s2)
        q = q + _n2 * min(CONT_OFF[-1], 4.6)
        if clear(q, track_min=4.0, foot_min=2.0):
            rr = rng(CELL, "bin")
            yield "furniture/bin_steel", q[0], q[1], ground(q[0], q[1]) + 0.06, rot + rr.uniform(-25, 25), 1.0
            if rr.random() < 0.7:
                t = q + _n2 * 1.1
                yield "furniture/trashbag", t[0], t[1], ground(t[0], t[1]) + 0.06, rr.uniform(0, 360), 1.0