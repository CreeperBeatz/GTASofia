"""c03_33 - the courtyards of бл. 5, 6, 7 (Модерно предградие, panel estate, ~1975-85).

What the generic modules leave empty here: the worn desire paths people actually take from
each staircase to the pavement, a washing corner with sagging clothes lines, benches and
bins by the staircases, a gravel apron in front of the garage rows. All geometry is
lod-0 only; benches, bins and containers come from the shared furniture props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = 1.5           # worn path people actually walk: barely more than two footsteps
PATH_DZ = .075         # above the yard patches (.06), under the building apron (.08)
PATH_STEP = 1.0        # sampling of the walk
PATH_MAX = 26.0        # nobody walks further to the pavement than this
POLE_H = 2.15          # clothes-line poles
LINE_H = 2.02          # wire height
SAG = .28              # how much the wire sags
FURN_DZ = .06          # furniture stands on the grass


def _sf(cell):
    return _sf.__dict__.setdefault("c", {}).setdefault(cell, _prep(cell))


def _prep(cell):
    sf = surfaces(cell)
    for g in sf.values():
        shapely.prepare(g)
    return sf


def _union(cell, *kinds):
    sf = _sf(cell)
    u = shapely.unary_union([sf[k] for k in kinds if k in sf and not sf[k].is_empty])
    shapely.prepare(u)
    return u


def _entrances(cell):
    """[(x, y, outward normal)] of every staircase entrance of the blocks."""
    out = []
    for b in D.in_cell("buildings", cell):
        bb = D.by_id[b["id"]]
        if "бл" not in (bb["addr"] or ""):
            continue
        Rr = bb["ring"]
        for e in bb["entrances"] or []:
            i = e["edge"]
            p, q = Rr[i], Rr[(i + 1) % len(Rr)]
            L = math.dist(p, q)
            if L < 1e-6:
                continue
            a = min(e["at"], L)
            x = p[0] + (q[0] - p[0]) * a / L
            y = p[1] + (q[1] - p[1]) * a / L
            n = bb["edges"][i]["normal"]
            out.append((x + n[0] * 1.4, y + n[1] * 1.4, (n[0], n[1])))
    return out


def _blocked(cell, x, y):
    sf = _sf(cell)
    pt = Point(x, y)
    for k in ("building", "carriageway", "water", "cut", "tram_bed", "playground", "pitch"):
        if k in sf and sf[k].contains(pt):
            return True
    return False


def _clip(cell, g):
    """Nothing of mine may sit inside a building or the water: cut those out."""
    sf = _sf(cell)
    u = shapely.unary_union([sf[k] for k in ("building", "water", "cut") if k in sf and not sf[k].is_empty])
    q = g.difference(u)
    return q if not q.is_empty else None


def _desire(cell, m, p0, dirv, r, w=PATH_W, length=PATH_MAX):
    """A worn path from p0 along dirv, stopping where the car drives or a building starts."""
    blocked = _union(cell, "carriageway", "building", "water", "cut", "tram_bed", "wood", "pitch", "playground")
    ang = math.atan2(dirv[1], dirv[0]) + r.uniform(-.18, .18)
    d = (math.cos(ang), math.sin(ang))
    side = (-d[1], d[0])
    ph = r.random() * 6
    pts = []
    for t in np.arange(2.0, length, PATH_STEP):
        off = math.sin(t * .35 + ph) * .5
        x = p0[0] + d[0] * t + side[0] * off
        y = p0[1] + d[1] * t + side[1] * off
        if blocked.contains(Point(x, y)) or R.in_lane(x, y, .2):
            break
        pts.append((x, y))
    if len(pts) < 4:
        return
    bx = cell_box(cell)
    line = LineString([p0] + pts)
    poly = _clip(cell, line.buffer(w / 2 + r.uniform(-.1, .3), cap_style=1).intersection(bx))
    if poly is None:
        return
    m.drape("soil", poly, PATH_DZ, step=2, color="#d9cfba")
    # a worn spot where the path crosses the gate of the staircase
    q = line.interpolate(min(6, line.length))
    spot = _clip(cell, q.buffer(1.7 + r.random()).intersection(bx))
    if spot is not None:
        m.drape("soil", spot, PATH_DZ + .005, step=2, color="#b9a98c")


def _free(cell, x, y):
    """True where nothing of mine may not stand: clear of buildings, roads, water and the cell edge."""
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    if not (bx0 + .4 < x < bx1 - .4 and by0 + .4 < y < by1 - .4):
        return False
    return not _blocked(cell, x, y)


def _clothesline(m, cell, x, y, ang_deg, L=7.5):
    """Two poles and a sagging wire with a couple of cloths: the yard washing corner.
    Skipped silently when any pole or the wire would land in a building or the road."""
    c, s = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
    x0, y0 = x - c * L / 2, y - s * L / 2
    x1, y1 = x + c * L / 2, y + s * L / 2
    for t in np.arange(0, 1.01, .125):
        if not _free(cell, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) or R.in_lane(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, .4):
            return
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for px, py, pz in ((x0, y0, z0), (x1, y1, z1)):
        m.box("metal_dark", (px, py, pz + POLE_H / 2), (.07, .07, POLE_H), 0, "#63665e")
    n = 8
    top, pts = [], []
    for i in range(n + 1):
        t = i / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pz = z0 + (z1 - z0) * t + LINE_H - 4 * SAG * t * (1 - t)
        pts.append((px, py, pz))
    m.tube("metal_dark", pts, .012, 4, "#7a7d72")
    r = rng(round(x, 1), round(y, 1), "cloth")
    for t0, wd, hgt, col in ((.22, 1.3, .95, "#b9c2c6"), (.5, 1.0, .8, "#c9bda6"), (.72, 1.5, 1.1, "#a9b3a2")):
        if r.random() < .3:
            continue
        i = int(t0 * n)
        a, b = pts[i], pts[min(i + 1, n)]
        m.quad("fabric", (a[0], a[1], a[2]), (b[0], b[1], b[2]),
               (b[0], b[1] + .06, b[2] - hgt), (a[0], a[1] + .06, a[2] - hgt), col)


def build(cell, m, lod):
    if lod != 0:
        return
    r = rng(cell, "yard")
    # ---- worn paths from every staircase out to the pavement
    for x, y, n in _entrances(cell):
        L = 10 + r.random() * 16
        _desire(cell, m, (x, y), n, r, length=L)
    # ---- two more paths across the courtyard: бл.5 to бл.7, garage row to бл.6
    ents = _entrances(cell)
    for i, j in ((0, 6), (10, 15)):
        if i < len(ents) and j < len(ents):
            a, b = ents[i], ents[j]
            d = (b[0] - a[0], b[1] - a[1])
            L = math.hypot(*d)
            if 12 < L < 60:
                _desire(cell, m, (a[0], a[1]), (d[0] / L, d[1] / L), r, w=1.8, length=L)
    # ---- washing corner: wires along the facades, well out into the courtyard
    ents = _entrances(cell)
    for ei, off in ((2, 14), (8, 13), (13, 12)):
        if ei >= len(ents):
            continue
        x, y, n = ents[ei]
        cx, cy = x + n[0] * off, y + n[1] * off
        ang = math.degrees(math.atan2(n[0], -n[1])) + r.uniform(-6, 6)   # across the facade
        _clothesline(m, cell, cx, cy, ang, 7 + r.random() * 2)
    # ---- gravel apron in front of the garage rows (they open on the service road)
    for gx, gy, ang in ((-1023, 5124.5, 0), (-1029, 5150.5, 0), (-1052, 5161.0, 0), (-1072, 5176.5, 0)):
        p = _clip(cell, sbox(gx - 7, gy - 2.2, gx + 7, gy + 2.2))
        if p is not None:
            m.drape("gravel", p, .06, step=2, color="#b7b2a6")


def place(cell):
    r = rng(cell, "furn")
    for x, y, n in _entrances(cell):
        # a bench or a bin one step off the staircase, never in the walk
        t = 3.5 + r.random() * 2
        bx, by = x + n[0] * t, y + n[1] * t
        if R.in_lane(bx, by, .4) or _blocked(cell, bx, by):
            continue
        rot = math.degrees(math.atan2(n[1], n[0])) + r.uniform(-10, 10)   # the sitter looks out over the yard
        z = ground(bx, by) + FURN_DZ
        if r.random() < .5:
            yield "furniture/bench", bx + n[1] * 1.6, by - n[0] * 1.6, z, rot + r.uniform(-8, 8), .95 + .1 * r.random()
        else:
            yield "furniture/bin_steel", bx, by, z, r.uniform(0, 360), 1.0
    # one container group by the substations, out of the walks
    for cx, cy in ((-1092, 5041), (-1092, 5165)):
        if not R.in_lane(cx, cy, .4) and not _blocked(cell, cx, cy):
            yield "furniture/container", cx, cy, ground(cx, cy) + FURN_DZ, 90, 1.0