"""c-2_41 — Obelya south, the railway halt corner: main line + depot spurs.

No shared ground module draws ground-level rail_rail (tram.py takes rail_tram
only, structures.py only bridges), so this cell draws its clipped share of the
rail records: ballast, sleepers, rail heads, and on the electrified main line
the catenary masts and contact wire.  Extra detail here:

  - the old halt platform beside w26670938 (train_station): low concrete slab,
    worn ochre edge line, a shelter, two benches and a bin (place())
  - white X crossbucks where the depot line crosses Обелско шосе and the
    service track at (-2075, 6655)

Standalone file: the rail helpers are copied here on purpose.
"""
import math

import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as RO

# ---- constants (standard gauge 1435) -----------------------------------------
GAUGE = 1.435
RAIL_W = 0.07
RAIL_OFF = GAUGE / 2 + RAIL_W / 2        # 0.7525 m
BALLAST_W = 3.3
BALLAST_DZ = 0.08                        # ballast top above terrain (grass at 0.06)
SLEEP_L, SLEEP_W = 2.5, 0.22
SLEEP_DZ = 0.28                          # sleeper head above terrain
RAIL_DZ = 0.44                           # rail head above terrain
SLEEP_PITCH = 1.0
Z_STEP = 0.012                           # per-record z step (switch overlaps)
WIRE_DZ = 5.94                           # contact wire above rd z (5.5 over rail)
MAST_EVERY = 55.0                        # catenary mast spacing, m
MAST_OFF = 3.4                           # mast distance from track centre
POLE_H = 8.2
WIRE_SAG = 0.28
PLAT_NEAR, PLAT_FAR = 2.2, 5.8           # platform edges from track centre
PLAT_TOP = 0.72                          # platform surface above rd z
PLAT_HALF = 18.0                         # platform half length around the halt
YELLOW = "#c9a227"
CROSS_AT = ((-2099.0, 6713.0), (-2075.0, 6655.0))   # level crossings, road side
CROSS_OFF = 5.2


def _clip_seg(ax, ay, bx, by, x0, y0, x1, y1):
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q < 0: return None
        else:
            r = q / p
            if p < 0:
                if r > t1: return None
                if r > t0: t0 = r
            else:
                if r < t0: return None
                if r < t1: t1 = r
    return t0, t1


def _clip_run(pts, zs, x0, y0, x1, y1):
    runs, cur, curz = [], [], []
    for i in range(len(pts) - 1):
        ab = _clip_seg(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], x0, y0, x1, y1)
        if ab is None:
            if len(cur) > 1: runs.append((cur, curz))
            cur, curz = [], []
            continue
        t0, t1 = ab
        za, zb = zs[i], zs[i + 1] if i + 1 < len(zs) else zs[i]
        pa = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t0, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t0)
        pb = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t1, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t1)
        if not cur or math.hypot(cur[-1][0] - pa[0], cur[-1][1] - pa[1]) > 1e-6:
            cur.append(pa); curz.append(za + (zb - za) * t0)
        cur.append(pb); curz.append(za + (zb - za) * t1)
    if len(cur) > 1: runs.append((cur, curz))
    return runs


def _resample(pts, zs, seg=8.0):
    """Split a run so no segment is longer than `seg`, interpolating z.
    Long straight records leave the flat ballast ribbon cutting across terrain
    bumps, where the yard paving drapes (up to +0.13) show through the bed."""
    out_p, out_z = [pts[0]], [zs[0]]
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L <= 1e-9: continue
        s0 = 0.0
        while s0 < L - 1e-9:
            step = min(seg, L - s0)
            t1 = (s0 + step) / L
            out_p.append((a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1))
            out_z.append(zs[i] + (zs[i + 1] - zs[i]) * t1)
            s0 += step
    return out_p, out_z


def _rail_runs(box, kinds=("rail_rail",)):
    x0, y0, x1, y1 = box
    out = []
    for rd in D.roads:
        if rd["kind"] not in kinds or rd.get("tunnel") or rd.get("bridge"): continue
        pts = rd.get("pts") or []
        if len(pts) < 2: continue
        pts = [(float(p[0]), float(p[1])) for p in pts]
        if max(p[0] for p in pts) < x0 or min(p[0] for p in pts) > x1: continue
        if max(p[1] for p in pts) < y0 or min(p[1] for p in pts) > y1: continue
        zs = rd["z"]
        zs = [float(z) for z in zs] if isinstance(zs, list) else [float(zs)] * len(pts)
        runs = _clip_run(pts, zs, x0, y0, x1, y1)
        if runs:
            # resample to <=8 m so flat ribbons follow the terrain, then lift
            # vertices whose rail data sits below the ground +0.12 (yard patches,
            # grass) so the ballast bed (top +0.20) stands over the halt
            # forecourt's paved drapes (yard paving +0.055, PAVE_Z +0.13)
            runs = [_resample(p, z) for p, z in runs]
            runs = [(p, [max(z, ground(x, y) + .20 - BALLAST_DZ)
                         for (x, y), z in zip(p, z)]) for p, z in runs]
            tags = rd.get("tags") or {}
            out.append(dict(id=rd["id"], runs=runs, elec=tags.get("electrified") == "contact_line"))
    return out


# ---- run geometry helpers -----------------------------------------------------
def _run_len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:]))


def _run_at(pts, s):
    """Point, unit tangent and z at arc length s along a run."""
    acc = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= acc + L or b is pts[-1]:
            t = (s - acc) / L if L > 0 else 0.0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), \
                   ((b[0] - a[0]) / L if L else 1.0), (b[1] - a[1]) / L if L else 0.0, t
        acc += L
    return pts[-1], 1.0, 0.0, 1.0


def _run_z(zs, pts, s):
    # zs is per-vertex of the CLIPPED run (same length as pts); s = arc length
    if len(zs) != len(pts) or not pts: return zs[0] if zs else 0.0
    acc = 0.0
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= acc + L or i == len(pts) - 2:
            u = (s - acc) / L if L else 0.0
            return zs[i] + (zs[i + 1] - zs[i]) * u
        acc += L
    return zs[-1]


def _sleepers(m, pts, zs, zc):
    segs, total = [], 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append(L); total += L
    if total < SLEEP_PITCH or not segs: return
    n = int(total / SLEEP_PITCH)
    si, along = 0, 0.0
    for k in range(n):
        s = (k + .5) * SLEEP_PITCH
        while si < len(segs) - 1 and s > along + segs[si]:
            along += segs[si]; si += 1
        if si >= len(segs) or segs[si] <= 0: continue
        t = (s - along) / segs[si]
        a, b = pts[si], pts[si + 1]
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        tx, ty = (b[0] - a[0]) / segs[si], (b[1] - a[1]) / segs[si]
        z = zs[si] + (zs[si + 1] - zs[si]) * t + SLEEP_DZ + zc
        h, l = SLEEP_W / 2, SLEEP_L / 2
        e1x, e1y = tx * h, ty * h
        e2x, e2y = -ty * l, tx * l
        m.quad("concrete",
               (px - e1x - e2x, py - e1y - e2y, z),
               (px + e1x - e2x, py + e1y - e2y, z),
               (px + e1x + e2x, py + e1y + e2y, z),
               (px - e1x + e2x, py - e1y + e2y, z),
               color="#6e6a61")


def _ballast(m, run, zc, across=False):
    """The gravel bed.  Across a carriageway it is dropped to a flat low mound
    (ground + 0.16) so nothing stands above the checker's 0.2 m lane threshold,
    whatever the record's z stagger is."""
    pts, zs = run
    if across: zs = [ground(x, y) + .12 for (x, y) in pts]
    m.ribbon("ballast", pts, BALLAST_W, zs, color="#8f887b")


def _track(m, run, zc, lod):
    """Sleepers and rail heads — only off the carriageway."""
    pts, zs = run
    if lod == 0: _sleepers(m, pts, zs, zc)
    for s in (-RAIL_OFF, RAIL_OFF):        # rail heads: two narrow bright ribbons
        m.ribbon("rail", pts, RAIL_W * 1.4, [z + RAIL_DZ + zc for z in zs], offset=s,
                 color="#7d7469")


def _lane(box):
    """Drivable carriageways near this cell, a little wider than the checker's
    lane, so track pieces never stand in a traffic lane."""
    near = shapely.box(*box).buffer(30)
    gs = [RO.line(r).buffer(r.get("width", 6) / 2 + .4, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
          and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else None


def _split(run, lane):
    """(off-carriageway pieces, across-carriageway pieces) of one clipped run.
    The lane is grown by the ballast half width plus a margin, so even the
    corners of the wide ribbons stay clear of the carriageway."""
    pts, zs = run
    if lane is None: return [run], []
    lane = lane.buffer(BALLAST_W / 2 + .2)
    g = LineString(pts)
    def pieces(geom):
        res = []
        for q in getattr(geom, "geoms", [geom]):
            if q.geom_type != "LineString" or q.length < .5: continue
            cs = [(float(c[0]), float(c[1])) for c in q.coords]
            zz = [_run_z(zs, pts, g.project(Point(c))) for c in cs]
            res.append((cs, zz))
        return res
    return pieces(g.difference(lane)), pieces(g.intersection(lane))


# ---- oriented quads (normal may point either way; we choose) ------------------
def _q(m, mat, a, b, c, d, want, color=None):
    """Quad a-b-c-d whose normal points as close as possible to `want` (x, y, z)."""
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    if nx * want[0] + ny * want[1] + nz * want[2] < 0:
        m.quad(mat, a, d, c, b, color)
    else:
        m.quad(mat, a, b, c, d, color)


# ---- catenary ------------------------------------------------------------------
def _mast_side(run, others):
    """Which side (±1, +1 = left of travel) the masts go: away from a parallel
    electrified track, so the pair is wired from the outside."""
    pts, zs = run
    L = _run_len(pts)
    (qx, qy), tx, ty, _ = _run_at(pts, L * .5)
    best, bd = None, 15.0
    for opts in others:
        for k in range(0, 12):
            (ox, oy), _, _, _ = _run_at(opts, _run_len(opts) * k / 11)
            d = math.hypot(ox - qx, oy - qy)
            if d < bd: bd, best = d, (ox, oy)
    if best is None: return -1
    cross = tx * (best[1] - qy) - ty * (best[0] - qx)
    return -1 if cross > 0 else 1


def _catenary(m, run, zc, exclude, others, lane_exp):
    """Poles + arms + contact wire with sag between supports (lod 0 only)."""
    pts, zs = run
    L = _run_len(pts)
    if L < 20: return
    side = _mast_side(run, others)
    (px0, py0), tx, ty, _ = _run_at(pts, 0.0)
    nx, ny = -ty, tx
    stations = []
    s = 12.0
    while s < L - 6:
        (x, y), _, _, _ = _run_at(pts, s)
        mx, my = x + nx * side * MAST_OFF, y + ny * side * MAST_OFF
        if all(math.hypot(mx - ex, my - ey) > 4.5 for ex, ey in exclude) \
                and not (lane_exp is not None and lane_exp.contains(Point(mx, my))):
            stations.append((s, mx, my))
        s += MAST_EVERY
    if not stations: return
    # wire: along the track at WIRE_DZ, sagging between masts
    wire = []
    bounds = [0.0] + [st[0] for st in stations] + [L]
    for s0, s1 in zip(bounds[:-1], bounds[1:]):
        n = 5 if s1 - s0 > 20 else 2
        for k in range(n + 1):
            u = k / n
            s = s0 + (s1 - s0) * u
            (x, y), _, _, _ = _run_at(pts, s)
            sag = WIRE_SAG * 4 * u * (1 - u) if 0 < u < 1 else 0.0
            wire.append((x, y, _run_z(zs, pts, s) + WIRE_DZ - sag + zc))
    m.tube("metal_dark", wire, 0.02, sides=3, caps=False, color="#565a5e")
    for s, mx, my in stations:
        (x, y), _, _, _ = _run_at(pts, s)
        z = _run_z(zs, pts, s) + zc
        m.tube("concrete", [(mx, my, z), (mx, my, z + POLE_H)], 0.11, sides=3, color="#9b9994")
        m.tube("metal_dark", [(mx, my, z + POLE_H - .15), (x, y, z + POLE_H - .15)], .03, sides=3,
               caps=False, color="#565a5e")
        m.tube("metal_dark", [(x, y, z + POLE_H - .15), (x, y, z + WIRE_DZ + .05)], .014, sides=3,
               caps=False, color="#565a5e")


# ---- level crossing crossbucks ------------------------------------------------
def _crossbuck(m, x, y, tx, ty):
    z = ground(x, y)
    m.tube("metal_dark", [(x, y, z), (x, y, z + 2.5)], .045, sides=4, color="#6a6d70")
    nx, ny = -ty, tx
    for a in (0.62, -0.62):
        ux, uy = tx * math.cos(a), ty * math.cos(a)
        uz = math.sin(a)
        wx, wy = -tx * math.sin(a), -ty * math.sin(a)
        wz = math.cos(a)
        l, w = 0.44, 0.06
        p = (x, y, z + 2.15)
        c0 = (p[0] - ux * l - wx * w, p[1] - uy * l - wy * w, p[2] - uz * l - wz * w)
        c1 = (p[0] + ux * l - wx * w, p[1] + uy * l - wy * w, p[2] + uz * l - wz * w)
        c2 = (p[0] + ux * l + wx * w, p[1] + uy * l + wy * w, p[2] + uz * l + wz * w)
        c3 = (p[0] - ux * l + wx * w, p[1] - uy * l + wy * w, p[2] - uz * l + wz * w)
        m.quad("flat", c0, c1, c2, c3, color="#e9e7e1")
        m.quad("flat", c3, c2, c1, c0, color="#e9e7e1")


def _crossings(m, recs, lane_exp):
    for cx, cy in CROSS_AT:
        best, bd, bt = None, 1e9, None
        for rec in recs:
            for run in rec["runs"]:
                pts = run[0]
                for k in range(0, 24):
                    s = _run_len(pts) * k / 23
                    (x, y), tx, ty, _ = _run_at(pts, s)
                    d = math.hypot(x - cx, y - cy)
                    if d < bd: bd, best, bt = d, (x, y), (tx, ty)
        if best is None or bd > 4.0 or bt is None: continue
        tx, ty = bt
        nx, ny = -ty, tx
        for s in (-1, 1):
            q = RO.push_out(best[0] + nx * s * CROSS_OFF, best[1] + ny * s * CROSS_OFF, gap=.7)
            if q: _crossbuck(m, q[0], q[1], tx, ty)


# ---- the halt platform ---------------------------------------------------------
def _platform(cell, recs):
    """(samples, u, zs) for the platform beside the station building, or None.
    samples: [(cx, cy, cz, ex1, ey1, ez1, ex2, ey2, ez2), ...] near/far edges."""
    b = D.by_id.get("w26670938")
    if b is None: return None
    sx, sy = b.centre[0], b.centre[1]
    best, bd = None, 1e9
    for rec in recs:
        if not rec["elec"]: continue
        for run in rec["runs"]:
            pts, zs = run
            L = _run_len(pts)
            for k in range(0, 40):
                s = L * k / 39
                (x, y), _, _, _ = _run_at(pts, s)
                d = math.hypot(x - sx, y - sy)
                if d < bd: bd, best = d, (rec, run, s)
    if best is None or bd > 40: return None
    rec, run, s0 = best
    pts, zs = run
    L = _run_len(pts)
    s_a, s_b = max(1.0, s0 - PLAT_HALF), min(L - 1.0, s0 + PLAT_HALF)
    (cx, cy), _, _, _ = _run_at(pts, s0)
    ux, uy = sx - cx, sy - cy
    ul = math.hypot(ux, uy) or 1.0
    ux, uy = ux / ul, uy / ul
    samples = []
    n = max(4, int((s_b - s_a) / 3.0))
    for k in range(n + 1):
        s = s_a + (s_b - s_a) * k / n
        (x, y), _, _, _ = _run_at(pts, s)
        z = _run_z(zs, pts, s)
        samples.append((x, y, z,
                        x + ux * PLAT_NEAR, y + uy * PLAT_NEAR, z + PLAT_TOP,
                        x + ux * PLAT_FAR, y + uy * PLAT_FAR, z + PLAT_TOP))
    return samples, (ux, uy)


def _draw_platform(m, samples):
    H = 1.0
    for i in range(len(samples) - 1):
        a = samples[i]; b = samples[i + 1]
        # top surface
        _q(m, "paving_slab", (a[3], a[4], a[5]), (a[6], a[7], a[8]), (b[6], b[7], b[8]), (b[3], b[4], b[5]),
           (0, 0, 1), color="#b3ab9d")
        # track-side wall (faces the track: -u) and back wall (+u)
        _q(m, "concrete", (a[3], a[4], a[5]), (b[3], b[4], b[5]), (b[3], b[4], b[5] - H), (a[3], a[4], a[5] - H),
           (-(b[6] - a[6]), -(b[7] - a[7]), 0))
        _q(m, "concrete", (a[6], a[7], a[8]), (b[6], b[7], b[8]), (b[6], b[7], b[8] - H), (a[6], a[7], a[8] - H),
           ((b[6] - a[6]), (b[7] - a[7]), 0))
    # end caps
    a, b = samples[0], samples[-1]
    _q(m, "concrete", (a[3], a[4], a[5]), (a[6], a[7], a[8]), (a[6], a[7], a[8] - H), (a[3], a[4], a[5] - H),
       (a[3] - b[3], a[4] - b[4], 0))
    _q(m, "concrete", (b[3], b[4], b[5]), (b[6], b[7], b[8]), (b[6], b[7], b[8] - H), (b[3], b[4], b[5] - H),
       (b[3] - a[3], b[4] - a[4], 0))
    # worn ochre edge line on the track side
    edge = [(a[3], a[4]) for a in samples]
    m.ribbon("marking", edge, 0.18, [a[5] + 0.02 for a in samples], color=YELLOW)


# ---- entry points ---------------------------------------------------------------
def build(cell, m, lod):
    box = D.cells[cell]["bounds"]
    recs = _rail_runs(box)
    lane = _lane(box)
    lane_exp = lane.buffer(BALLAST_W / 2 + .2) if lane is not None else None
    elec_runs = [run[0] for rec in recs if rec["elec"] for run in rec["runs"]]
    plat = _platform(cell, recs)
    exclude = [(s[0], s[1]) for s in plat[0]] if plat else []
    for i, rec in enumerate(recs):
        zc = i * Z_STEP
        for run in rec["runs"]:
            outs, ins = _split(run, lane)
            for piece in outs: _ballast(m, piece, zc)
            for piece in ins: _ballast(m, piece, zc, across=True)
            for piece in outs: _track(m, piece, zc, lod)
            for piece in ins:                       # flat crossing: rails only
                pts, zs = piece
                for s in (-RAIL_OFF, RAIL_OFF):
                    m.ribbon("rail", pts, RAIL_W * 1.4,
                             [ground(x, y) + .16 for (x, y) in pts],
                             offset=s, color="#8d867b")
            if rec["elec"] and lod == 0:
                _catenary(m, run, zc, exclude, [p for p in elec_runs if p is not run[0]], lane_exp)
    if plat and lod == 0: _draw_platform(m, plat[0])
    if lod == 0: _crossings(m, recs, lane_exp)


def place(cell):
    box = D.cells[cell]["bounds"]
    recs = _rail_runs(box)
    plat = _platform(cell, recs)
    if not plat: return []
    samples, u = plat
    mid = samples[len(samples) // 2]
    sx, sy = mid[0] + u[0] * 4.0, mid[1] + u[1] * 4.0
    sz = mid[2] + PLAT_TOP
    rot = math.degrees(math.atan2(-u[1], -u[0]))       # shelter opens to the track
    out = [("furniture/shelter", sx, sy, sz, rot, 1.0)]
    for k in (-1, 1):
        b = samples[max(0, min(len(samples) - 1, len(samples) // 2 + k * 2))]
        out.append(("furniture/bench", b[0] + u[0] * 4.6, b[1] + u[1] * 4.6, b[2] + PLAT_TOP,
                    math.degrees(math.atan2(-u[1], -u[0])), 1.0))
    out.append(("furniture/bin_steel", sx + u[0] * 1.2, sy + u[1] * 1.2, sz, rot, 1.0))
    return out