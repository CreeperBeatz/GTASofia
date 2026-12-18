"""c48_08 - Slatina-Bulgarplod wholesale base, west part: the yard between the big
hall, the 8-floor office and the eatery row. Worn worker paths from the entrances
to the hall apron, oil stains on the apron, bins and benches by the doors, and
lamps on the service road (the map data has no light poles here)."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c48_08"
BOX = (7800, 0, 8000, 200)
HALL = "w166203706"
SVC = ((7953, 254), (7765, 32))          # service road past the office / eatery


def _free(cell):
    """Ground people walk on but no car drives on: yard / industrial / grass, minus buildings."""
    s = surfaces(cell)
    parts = [s[k] for k in ("yard", "industrial", "grass") if k in s]
    if not parts:
        return None
    g = unary_union(parts).intersection(sbox(*BOX))
    hs = [b.poly() for b in D.buildings if b.poly().intersects(g)]
    return g.difference(unary_union(hs).buffer(0.4)) if hs else g


def _z(x, y):
    return float(ground(x, y))


def _wallwear(m, cell, r, lod):
    """Grime on the hall walls that face this yard. The shared utility hall weathering
    is tuned for small garages - on a 166 m wall its streaks are invisible. So: a
    splash band at the base, rain streaks below the glazing band, larger sun-faded
    patches, faded posters and downpipes every few tens of metres. The wall with the
    loading doors keeps its doors clear."""
    from ks import Wall
    b = D.by_id[HALL]
    s = surfaces(cell)
    ring = list(b.ring)
    if sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
           for i in range(len(ring))) < 0:
        ring = ring[::-1]                                    # CCW: Wall faces outwards
    E = {e["i"]: e for e in (b.get("edges") or [])}
    dwall = None                                             # utility.road_wall: doors live there
    if E:
        free = [i for i, e in E.items() if e.get("party", 1) < .5 and i < len(ring)]
        rd = lambda i: E[i].get("road_dist") if E[i].get("road_dist") is not None else 99
        cand = [i for i in free if rd(i) < 60] or free
        dwall = min(cand, key=rd) if cand else None
    mat = "concrete_panel" if lod == 0 else "flat"
    gv = b.zg - b.z0
    for i in range(len(ring)):
        if i == dwall:
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        seg = LineString([p, q]).intersection(sbox(*BOX))    # clip: the hall runs past this cell
        if seg.geom_type == "LineString":
            parts = [seg]
        elif seg.geom_type == "MultiLineString":
            parts = list(seg.geoms)
        else:
            parts = []
        for g in parts:
            if g.length < 6:
                continue
            w = Wall(g.coords[0], g.coords[-1], b.z0, b.z1)
            mid = w.at(w.L / 2, 0, 1.2)
            if not any(k in s and s[k].contains(Point(mid[0], mid[1])) for k in ("yard", "industrial", "grass")):
                continue
            vtop = w.H - (min(1.4, w.H * .32) + .6) if w.H > 3.4 else w.H - .3   # under the glazing band
            ns = max(2, int(w.L / 8))
            for k in range(ns):                                  # rain streaks from the band down
                pu = max(.2, min(w.L - 1.0, w.L * (k + r.uniform(.1, .9)) / ns - .35))
                pw = r.uniform(.4, .9); hgt = r.uniform(3.0, min(6.5, vtop - 1.0))
                m.panel(mat, w, pu, vtop - hgt, pw, hgt, .04, r.choice(["#8a8579", "#918b7f", "#847f74"]))
            nc = max(1, int(w.L / 6))
            for k in range(nc):                                  # splash dirt at the foot of the wall
                if r.random() < .2:
                    continue
                cu = max(0.0, min(w.L - 2.0, w.L * (k + r.uniform(.1, .9)) / nc - 1.0))
                cw = r.uniform(2.0, min(6.0, w.L - cu))
                cp = w.at(cu + cw / 2, 0, .1)
                vg = max(0.0, ground(cp[0], cp[1]) - b.z0 - .15)
                m.panel(mat, w, cu, vg, cw, r.uniform(.5, .9), .06, r.choice(["#7f7a6e", "#878175"]))
            for k in range(max(1, int(w.L / 25))):               # larger sun-faded patches
                m.panel(mat, w, r.uniform(.5, max(.6, w.L - 4.5)), gv + r.uniform(.8, 3.0),
                        r.uniform(2.2, 4.2), r.uniform(1.0, 2.4), .08, r.choice(["#8f897c", "#9a9486"]))
            for k in range(max(1, int(w.L / 60))):               # faded posters at eye level
                pu = max(.5, min(w.L - 1.2, w.L * (k + .5) / max(1, int(w.L / 60)) + r.uniform(-4, 4)))
                m.panel("flat", w, pu, gv + r.uniform(.9, 1.5), .55, .75, .10,
                        r.choice(["#c8c2b4", "#b9ae9a", "#a8b0ac"]))
            nd = max(1, int(w.L / 30))                           # downpipes, feet just under the ground
            for k in range(nd):
                pu = max(.4, min(w.L - .5, w.L * (k + .5) / nd + r.uniform(-2.5, 2.5)))
                pp = w.at(pu, 0, .1)
                v0 = max(0.0, ground(pp[0], pp[1]) - b.z0 - .5)
                m.block("metal", w, pu, v0, .09, w.H - .4 - v0, .05, .16, "#8e8b83")


def _along(p0, p1, ts, off):
    x0, y0 = p0; x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    return [(x0 + dx * t + nx * off, y0 + dy * t + ny * off) for t in ts]


def build(cell, m, lod):
    r = rng(cell, "yard")
    free = _free(cell)
    if free is None or free.is_empty:
        return
    hall = D.by_id[HALL].poly()
    hb = hall.centroid
    p_o = D.by_id["w225064470"].poly().representative_point()
    p_e = D.by_id["w166203940"].poly().representative_point()
    q_o = hall.exterior.interpolate(hall.exterior.project(p_o))
    q_e = hall.exterior.interpolate(hall.exterior.project(p_e))
    # worker paths: office and eatery entrances down to the hall apron + apron link
    apron = LineString([(q_o.x, q_o.y), (q_e.x, q_e.y)])
    mid = apron.interpolate(.5, normalized=True)
    out = np.array([mid.x - hb.x, mid.y - hb.y]); out = out / (np.linalg.norm(out) or 1)
    link = LineString([(q_o.x + out[0] * 4, q_o.y + out[1] * 4),
                       (q_e.x + out[0] * 4, q_e.y + out[1] * 4)])
    for line, w in ((LineString([(p_o.x, p_o.y), (q_o.x, q_o.y)]), 2.0),
                    (LineString([(p_e.x, p_e.y), (q_e.x, q_e.y)]), 2.2),
                    (link, 2.4)):
        g = free.intersection(line.buffer(w / 2, cap_style=2, join_style=2))
        if not g.is_empty:
            m.drape("soil", g, .07, step=2.0)
    # oil / rust stains on the apron where trucks load
    for _ in range(7):
        c = apron.interpolate(r.random(), normalized=True)
        o = np.array([c.x - hb.x, c.y - hb.y]); o = o / (np.linalg.norm(o) or 1)
        x = c.x + o[0] * r.uniform(1.0, 3.5); y = c.y + o[1] * r.uniform(1.0, 3.5)
        rr = r.uniform(.7, 1.6)
        ring = [(x + rr * math.cos(a) * r.uniform(.7, 1.3), y + rr * math.sin(a) * r.uniform(.7, 1.3))
                for a in np.linspace(0, 2 * math.pi, 7, endpoint=False)]
        g = free.intersection(Polygon(ring))
        if not g.is_empty:
            m.drape("gravel", g, .05, step=2.0, color="#7d7a72")
    # grime on the hall walls facing the yard
    _wallwear(m, cell, rng(cell, "wear"), lod)


def _ok(x, y):
    """Outside the traffic lane and outside any building, or None."""
    if R.in_lane(x, y, margin=.4):
        p = R.push_out(x, y, gap=.8)
        if p is None:
            return None
        x, y = p
    for b in D.buildings:
        if b.cell == CELL and b.poly().buffer(-.3).contains(Point(x, y)):
            return None
    return x, y


def place(cell):
    hall = D.by_id[HALL].poly().centroid
    # lamps on the service road, on the side away from the hall
    for x, y in _along(*SVC, (.3, .48, .66, .78), -3.2):
        if math.hypot(x - hall.x, y - hall.y) < 120:
            continue
        p = _ok(x, y)
        if p:
            yield "lights/lamp_steel", p[0], p[1], _z(*p), 0.0, 1.0
    # bins by the office and the eatery doors and on the apron
    for x, y in ((7806, 104), (7846, 146), (7856, 131)):
        p = _ok(x, y)
        if p:
            yield "furniture/bin_steel", p[0], p[1], _z(*p), 0.0, 1.0
    # benches where people wait by the doors
    for x, y, rot in ((7803, 108, 215), (7850, 141, 235), (7836, 96, 235)):
        p = _ok(x, y)
        if p:
            yield "furniture/bench_iron", p[0], p[1], _z(*p), rot, 1.0