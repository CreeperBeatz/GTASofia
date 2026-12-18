"""c-18_07 (Gorna banya West, 747-ma / Kamennitsa corner; the one retail house on Kamennitsa).

Villa plots as everywhere here, plus one low shop on Kamennitsa: a paved apron in
front of it, bins at the corners, a bus stop on the pavement (the furniture
module already places the sign). Drives, gates, clothes lines, back gardens and
one transformer kiosk follow the same rules as the neighbouring cells.
Heights all come from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-18_07"
P_LAUNDRY, P_GARDEN, P_GATE, P_CAR_GRASS = .4, .35, .6, .3
CAR_OLD = ["hatch", "saloon", "logan", "wagon", "compact", "punto"]
CAR_NEW = ["q7", "merc", "tucson", "minivan", "ducato"]
CLOTH = ["#d8d5cc", "#b9c4cc", "#c9b8a8", "#9aa5ad", "#c4c0b4"]
ROW = ["#77855a", "#8a9160", "#6f7d52"]


def _roads(cell, pad=45.0):
    near = sbox(*D.cells[cell]["bounds"]).buffer(pad)
    return [r for r in R.drivable() if R.line(r).intersects(near)]


def _polys(cell, pad=45.0):
    near = sbox(*D.cells[cell]["bounds"]).buffer(pad)
    return [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(near)]


def _frame(r, x, y):
    """Road record, its line, the point opposite (x, y) and the unit vector road -> house."""
    L = R.line(r)
    c = np.array(L.interpolate(L.project(Point(x, y))).coords[0])
    p = np.array([x, y])
    v = p - c
    d = float(np.hypot(*v))
    return L, c, v / max(d, 1e-6), d


def _free(pt, polys, boxg, margin=.4):
    if not boxg.buffer(-1.2).contains(Point(pt)):
        return False
    if R.in_lane(pt[0], pt[1], margin=.5):
        return False
    for _, q in polys:
        if q.buffer(margin).contains(Point(pt)):
            return False
    return True


def _house_front(b, roads):
    """Nearest road within 32 m: (record, line, centre point, unit road->house, setback m)."""
    cx, cy = b["centre"]
    best = None
    for r in roads:
        L, c, nrm, d = _frame(r, cx, cy)
        if d > 34 or d < 3.5:
            continue
        ring = min(L.distance(Point(v)) for v in b["ring"]) - r["width"] / 2
        if best is None or d < best[4]:
            best = (r, L, c, nrm, ring)
    return best


def _door_pt(b):
    ed = b.get("entrances") or []
    ring = b["ring"]
    if ed:
        i = ed[0].get("edge")
        if i is not None and i < len(ring):
            p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            L = float(np.hypot(*(q - p))) or 1
            t = min(max(ed[0].get("at", L / 2) / L, .1), .9)
            return p + (q - p) * t
    p, q = np.array(ring[0]), np.array(ring[1])
    return (p + q) / 2


def _main_edge_n(b):
    e = b.main_edge()
    ring = b["ring"]
    p, q = np.array(ring[e["i"]]), np.array(ring[(e["i"] + 1) % len(ring)])
    d = (q - p) / (np.hypot(*(q - p)) or 1)
    return d, np.array([d[1], -d[0]])          # along, outward


def _drive(b, m, lod, roads, polys, boxg, surf, r):
    """Gravel drive or paved apron from the street to the house. Returns end point or None."""
    fr = _house_front(b, roads)
    if fr is None:
        return None
    rec, L, c, nrm, ring_d = fr
    w = rec["width"]
    if ring_d < 4.5:
        return None
    door = _door_pt(b)
    ring = [np.array(v) for v in b["ring"]]
    end = min(ring, key=lambda v: float(np.hypot(*(v - (c + nrm * (w / 2))))))
    a = c + nrm * (w / 2 + .05)
    seg = LineString([a, end])
    for pid, q in polys:
        if pid == b["id"]:
            continue
        if q.buffer(.25).intersects(seg):
            return None
    y = b.get("year_est") or 0
    paved = y >= 1993
    mat, dz = ("paving_slab", .12) if paved else (("gravel", .03) if r.random() < .6 else ("asphalt_old", .02))
    d = end - a
    ln = float(np.hypot(*d)) or 1
    t = d / ln
    n2 = np.array([-t[1], t[0]])
    poly = Polygon([a + n2 * 1.5, a - n2 * 1.5, end - n2 * 1.3, end + n2 * 1.3])
    m.drape(mat, poly.intersection(boxg), dz, 2)
    if not paved and surf.get("pavement") is not None:            # concrete ramp over the pavement
        pm = surf["pavement"]
        mid = a + nrm * 1.2
        if pm.contains(Point(mid)):
            outer = a + nrm * (w / 2 + 2.0)
            m.drape("concrete", Polygon([a + n2 * 1.45, a - n2 * 1.45, outer - n2 * 1.45, outer + n2 * 1.45]).intersection(boxg), .15, 2, "#8f8c85")
    return a, end, t, ln


def _path(b, m, lod, roads, polys, boxg, surf, r):
    """Worn footpath from the pavement gate to the front door."""
    fr = _house_front(b, roads)
    if fr is None:
        return
    rec, L, c, nrm, ring_d = fr
    w = rec["width"]
    door = _door_pt(b)
    g = c + nrm * (w / 2 + 1.7)
    mid = (g + door) / 2 + np.array([-(door - g)[1], (door - g)[0]]) / (np.hypot(*(door - g)) or 1) * r.uniform(-.9, .9)
    line = LineString([g, mid, door])
    mat = "paving_slab" if (b.get("year_est") or 0) >= 1993 else "gravel"
    m.drape(mat, line.buffer(.42, cap_style=2, join_style=2).intersection(boxg), .035, 2)


def _gate(b, m, lod, roads, polys, boxg, r):
    """Gate posts and two low wings where the drive meets the street."""
    fr = _house_front(b, roads)
    if fr is None:
        return
    rec, L, c, nrm, ring_d = fr
    if ring_d < 7.5:
        return
    w = rec["width"]
    fo = w / 2 + 2.35
    gp = c + nrm * fo
    tdir = np.array([-nrm[1], nrm[0]])
    col = r.choice(["#5d666c", "#6d7073", "#8a7a68"])
    for sg in (1, -1):
        p0 = gp + tdir * sg * 1.75
        p1 = gp + tdir * sg * 4.1
        if not (_free(p0, polys, boxg) and _free(p1, polys, boxg)):
            continue
        z0 = ground(*p0)
        m.box("concrete", (p0[0], p0[1], z0 + .62), (.17, .17, 1.24), 0, "#b0aca3")
        for h in (.55, .95):
            m.tube("metal", [[p0[0], p0[1], z0 + h], [p1[0], p1[1], ground(*p1) + h]], .022, 4)
    # the two posts flanking the drive itself
    for sg in (1, -1):
        p0 = gp + tdir * sg * 1.7
        if _free(p0, polys, boxg):
            z0 = ground(*p0)
            m.box("concrete", (p0[0], p0[1], z0 + .68), (.2, .2, 1.36), 0, "#a8a49b")


def _laundry(b, m, lod, roads, polys, boxg, r):
    """Two poles and a line with a few cloths in the side yard."""
    ring = b["ring"]
    ed = b.main_edge()
    cand = []
    for i, e in enumerate(b["edges"]):
        if e["party"] > .5 or e["len"] < 5 or i == ed["i"]:
            continue
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        d = (q - p) / (np.hypot(*(q - p)) or 1)
        n = np.array([d[1], -d[0]])
        cand.append(((p + q) / 2, n, d))
    if not cand:
        return
    mid, n, d = r.choice(cand)
    at = mid + n * 2.5
    if not _free(at, polys, boxg, margin=.8):
        return
    z0 = ground(*at)
    for sg in (1, -1):
        p = at + d * sg * 2.0
        m.box("wood", (p[0], p[1], ground(*p) + .95), (.08, .08, 1.9), 0, "#9c8a6e")
    za, zb = ground(*(at + d * 2)), ground(*(at - d * 2))
    m.tube("metal", [[at[0] + d[0] * 2, at[1] + d[1] * 2, za + 1.86], [at[0] - d[0] * 2, at[1] - d[1] * 2, zb + 1.86]], .01, 4)
    for k in range(3):
        u = -1.2 + k * 1.2
        p = at + d * u
        zt = za + 1.86 + (zb - za) * ((u + 2) / 4)
        col = r.choice(CLOTH)
        a = [p[0] - d[0] * .3, p[1] - d[1] * .3, zt]
        bq = [p[0] + d[0] * .3, p[1] + d[1] * .3, zt]
        c2 = [bq[0], bq[1], zt - .8]
        a2 = [a[0], a[1], zt - .74]
        m.quad("fabric", a, bq, c2, a2, col)
        m.quad("fabric", a2, c2, bq, a, col)


def _garden(b, m, lod, roads, polys, boxg, r):
    """Fenced vegetable plot behind the house: posts, two wires, soil, crop rows."""
    fr = _house_front(b, roads)
    if fr is None:
        return
    rec, L, c, nrm, ring_d = fr
    ring = np.array(b["ring"])
    u = np.array([-nrm[1], nrm[0]])
    back = -nrm
    depth = float(np.abs((ring - ring.mean(0)) @ nrm).max())
    ctr = ring.mean(0) + back * (depth + 4.2)
    hu, hv = 2.6, 1.8
    rect = Polygon([ctr + u * hu + back * hv, ctr - u * hu + back * hv, ctr - u * hu - back * hv, ctr + u * hu - back * hv])
    if not boxg.buffer(-1.5).contains(rect.representative_point()):
        return
    for pid, q in polys:
        if q.buffer(.6).intersects(rect):
            return
    for rr in roads:
        if R.line(rr).buffer(rr["width"] / 2 + 1.2).intersects(rect):
            return
    m.drape("soil", rect, .05, 2)
    per = list(rect.exterior.coords)[:-1]
    posts = []
    for i in range(len(per)):
        a, bq = np.array(per[i]), np.array(per[(i + 1) % len(per)])
        n = int(math.hypot(*(bq - a)) / 1.5)
        for k in range(n):
            p = a + (bq - a) * (k / max(n, 1))
            posts.append(p)
    for p in posts:
        m.box("wood", (p[0], p[1], ground(*p) + .5), (.06, .06, 1.0), 0, "#9c8a6e")
    for h in (.45, .85):
        pts = [[p[0], p[1], ground(*p) + h] for p in per] + [[per[0][0], per[0][1], ground(*per[0]) + h]]
        m.tube("metal_dark", pts, .009, 3)
    for k in range(3):
        p = ctr + back * (hv - .5 - k * .9)
        ang = math.degrees(math.atan2(u[1], u[0]))
        m.box("grass", (p[0], p[1], ground(*p) + .08), (3.6, .3, .16), ang, ROW[k % 3])


def _apron(b, m, lod, roads, polys, boxg, r):
    """Worn dirt in front of a garage or shed door."""
    d, n = _main_edge_n(b)
    ring = b["ring"]
    e = b.main_edge()
    p, q = np.array(ring[e["i"]]), np.array(ring[(e["i"] + 1) % len(ring)])
    mid = (p + q) / 2
    ln = float(np.hypot(*(q - p)))
    if ln < 1.5:
        return
    out = mid + n * 2.2
    if R.in_lane(mid[0], mid[1], margin=1.0):
        return
    t = np.array([-n[1], n[0]])
    poly = Polygon([mid + t * ln * .4, mid - t * ln * .4, out - t * ln * .45, out + t * ln * .45])
    m.drape("gravel", poly.intersection(boxg), .03, 2)


def _shop_apron_geom(b, roads):
    """(mid, out, t, hw) of the paved apron in front of a shop, or None."""
    ring = b["ring"]
    e = b.main_edge()
    p, q = np.array(ring[e["i"]]), np.array(ring[(e["i"] + 1) % len(ring)])
    d = (q - p) / (np.hypot(*(q - p)) or 1)
    ln = float(np.hypot(*(q - p)))
    mid = (p + q) / 2
    n = np.array([d[1], -d[0]])          # outward for a CCW ring

    def roadside(v):
        pt = mid + v * 4
        return min((R.line(rr).distance(Point(*pt)) - rr["width"] / 2 for rr in roads), default=99)

    out = n if roadside(n) <= roadside(-n) else -n     # face the nearest street
    if ln < 6 or roadside(out) < .8:
        return None
    t = np.array([-out[1], out[0]])
    return mid, out, t, min(ln * .45, 6.5)


def _shopfront(b, m, lod, roads, polys, boxg, r):
    """Paved apron in front of the shop on Kamennitsa."""
    g = _shop_apron_geom(b, roads)
    if g is None:
        return
    mid, out, t, hw = g
    a0, a1 = mid + t * hw, mid - t * hw
    poly = Polygon([a0, a1, a1 + out * 2.6, a0 + out * 2.6])
    if not boxg.buffer(-.5).contains(poly.representative_point()):
        return
    m.drape("paving_slab", poly.intersection(boxg), .13, 2)


def _kiosk(m, boxg, polys, roads, r):
    """One grey-green transformer kiosk on a plinth, at the quiet edge of the plots."""
    best = None
    for x in np.arange(boxg.bounds[0] + 12, boxg.bounds[2] - 12, 7.0):
        for y in np.arange(boxg.bounds[1] + 12, boxg.bounds[3] - 12, 7.0):
            p = np.array([x + r.uniform(-2, 2), y + r.uniform(-2, 2)])
            if not _free(p, polys, boxg, margin=1.0):
                continue
            dr = min(R.line(rr).distance(Point(p)) - rr["width"] / 2 for rr in roads) if roads else 99
            if dr < 5.5 or dr > 22:
                continue
            if best is None or dr < best[1]:
                best = (p, dr)
    if best is None:
        return
    p = best[0]
    z0 = ground(*p)
    ang = r.uniform(0, 180)
    m.box("concrete", (p[0], p[1], z0 + .12), (2.3, 1.5, .24), ang, "#a8a49b")
    m.box("metal", (p[0], p[1], z0 + 1.15), (2.0, 1.2, 1.9), ang, "#8a9287")
    t = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    n = np.array([-t[1], t[0]])
    f = p + n * .61
    m.quad("metal_dark", [f[0] - t[0] * .45, f[1] - t[1] * .45, z0 + .3], [f[0] + t[0] * .45, f[1] + t[1] * .45, z0 + .3],
           [f[0] + t[0] * .45, f[1] + t[1] * .45, z0 + 1.75], [f[0] - t[0] * .45, f[1] - t[1] * .45, z0 + 1.75])
    m.box("metal_dark", (p[0], p[1], z0 + 2.14), (2.1, 1.3, .1), ang, "#6f7a70")


def build(cell, m, lod):
    if cell != CELL:
        return
    boxg = sbox(*D.cells[cell]["bounds"])
    roads = _roads(cell)
    polys = _polys(cell)
    surf = surfaces(cell)
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "yard")
        u = (b.get("cad") or {}).get("use")
        if b["kind"] in ("shed", "garage") or u in (180, 190):
            if lod == 0:
                _apron(b, m, lod, roads, polys, boxg, r)
            continue
        if b["kind"] == "retail" or u == 200:
            if lod == 0:
                _shopfront(b, m, lod, roads, polys, boxg, r)
                _drive(b, m, lod, roads, polys, boxg, surf, r)     # car park at the side
            continue
        if b["levels"] > 3:
            continue
        drive = None
        if lod == 0:
            drive = _drive(b, m, lod, roads, polys, boxg, surf, r)
            if drive:
                door = _door_pt(b)
                if float(np.hypot(*(door - drive[1]))) > 6.0:      # door is on another face: worn path from the drive
                    mid = (drive[0] + drive[1]) / 2
                    line = LineString([mid, (mid + door) / 2, door])
                    m.drape("gravel", line.buffer(.4, cap_style=2, join_style=2).intersection(boxg), .035, 2)
            else:
                _path(b, m, lod, roads, polys, boxg, surf, r)
            if drive and r.random() < P_GATE:
                _gate(b, m, lod, roads, polys, boxg, r)
            if r.random() < P_LAUNDRY:
                _laundry(b, m, lod, roads, polys, boxg, r)
            if r.random() < P_GARDEN:
                _garden(b, m, lod, roads, polys, boxg, r)
        else:
            fr = _house_front(b, roads)
            if fr is not None:
                rec, L, c, nrm, ring_d = fr
                w = rec["width"]
                ring = [np.array(v) for v in b["ring"]]
                end = min(ring, key=lambda v: float(np.hypot(*(v - (c + nrm * (w / 2))))))
                a = c + nrm * (w / 2 + .05)
                d = end - a
                ln = float(np.hypot(*d)) or 1
                t = d / ln
                n2 = np.array([-t[1], t[0]])
                m.drape("gravel", Polygon([a + n2 * 1.5, a - n2 * 1.5, end - n2 * 1.3, end + n2 * 1.3]).intersection(boxg), .03, 4)
    if lod == 0:
        _kiosk(m, boxg, polys, roads, rng(cell, "kiosk"))


def place(cell):
    """Cars on the aprons and along the grass strip, as everywhere in these plots."""
    if cell != CELL:
        return
    boxg = sbox(*D.cells[cell]["bounds"])
    roads = _roads(cell)
    polys = _polys(cell)
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "car")
        u = (b.get("cad") or {}).get("use")
        if b["kind"] in ("shed", "garage") or u in (180, 190) or b["levels"] > 3:
            continue
        fr = _house_front(b, roads)
        if fr is None:
            continue
        rec, L, c, nrm, ring_d = fr
        w = rec["width"]
        y = b.get("year_est") or 0
        pool = CAR_NEW if y >= 1993 else CAR_OLD
        if ring_d >= 4.5 and r.random() < .5:
            ring = [np.array(v) for v in b["ring"]]
            end = min(ring, key=lambda v: float(np.hypot(*(v - (c + nrm * (w / 2))))))
            a = c + nrm * (w / 2 + .05)
            p = a + (end - a) * .62
            if _free(p, polys, boxg, margin=1.2):
                ang = math.degrees(math.atan2(*(end - a)[::-1]))
                yield "vehicles/" + r.choice(pool), p[0], p[1], ground(*p) + .02, ang, 1.0
        elif ring_d < 4.5 and r.random() < P_CAR_GRASS:
            p = c + nrm * (w / 2 + 2.6 + r.uniform(0, 1.6))
            if _free(p, polys, boxg, margin=1.2):
                s = L.project(Point(*p))
                a1 = np.array(L.interpolate(max(s - .5, 0)).coords[0])
                a2 = np.array(L.interpolate(min(s + .5, L.length)).coords[0])
                ang = math.degrees(math.atan2(*(a2 - a1)[::-1]))
                yield "vehicles/" + r.choice(pool), p[0], p[1], ground(*p) + .02, ang, 1.0
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "retail" and (b.get("cad") or {}).get("use") != 200:
            continue
        g = _shop_apron_geom(b, roads)
        if g is None:
            continue
        mid, out, t, hw = g
        for sg in (1, -1):
            p = mid + t * sg * (hw - 1.2) + out * 1.7
            if _free(p, polys, boxg, margin=.9):
                yield "furniture/bin_steel", p[0], p[1], ground(*p) + .02, 0, 1.0
