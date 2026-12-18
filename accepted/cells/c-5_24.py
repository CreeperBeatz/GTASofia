"""Cell c-5_24: the bottom of the slope where the Sukhodolska reka (Суходолска река)
crosses the cell from W to ESW in a shallow carved depression, plus the trail junction
and the stone shelter at the west edge. The ground module has no water surface here, so
the channel is drawn by this file: a wet gravel bed ribbon over the terrain and a narrow
water ribbon on top of it, both following the mapped river line, with bank stones at lod 0.
A gravel pad under the shelter, a bench at the trail junction and an info board complete it."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as R

BED_W = 7.0           # gravel bed width
WATER_W = 1.4         # water ribbon width; narrow so the graze-angle sky mirror reads as a
                      # trickle in gravel, not as a pale concrete kerb
BED_DZ = 0.17         # grass surface lies at +0.06: bed forms a low berm, water on top
WATER_DZ = 0.21
BED = "#6e6759"       # dry gravel bank of the channel
WATER = "#2e4d5c"     # deep-water body: matte dark teal, so the ribbon reads as water in shade
WATER_SHINE = "#6d97ab"  # narrow mirror thread on top: a trickle of sky sparkle, not a kerb
STONE = ("#6e675c", "#7a7368", "#665f55", "#847c6e")


def _river(cell):
    """The mapped river line inside the cell, resampled every 3 m with its z list interpolated."""
    for l in D.in_cell("lines", cell):
        if l.get("kind") == "waterway=river" and l.get("pts"):
            P = np.array(l["pts"], float)
            d = np.hypot(*(np.diff(P, axis=0).T))
            cum = np.concatenate([[0.0], np.cumsum(d)])
            zs = np.array(l.get("z") or [0.0] * len(P), float)
            ls = LineString(P)
            out = []
            for s in np.arange(0, cum[-1], 3.0):
                p = ls.interpolate(s)
                out.append((p.x, p.y, float(np.interp(s, cum, zs))))
            p = ls.interpolate(cum[-1])
            out.append((p.x, p.y, float(np.interp(cum[-1], cum, zs))))
            return LineString([(x, y) for x, y, _ in out])
    return None


def _normals(ls, s, L):
    a, b = ls.interpolate(max(0, s - 1)), ls.interpolate(min(L, s + 1))
    dx, dy = b.x - a.x, b.y - a.y
    n = math.hypot(dx, dy) or 1
    return -dy / n, dx / n


def _water_poly(ls, inner, r, jitter):
    """Water ribbon with jittered half-widths so the edges are not a straight kerb line."""
    L = ls.length
    left, right = [], []
    for s in np.arange(0, L + 0.1, 2.0):
        s = min(s, L)
        p = ls.interpolate(s)
        nx, ny = _normals(ls, s, L)
        wl = WATER_W / 2 * r.uniform(0.7, 1.3) if jitter else WATER_W / 2
        wr = WATER_W / 2 * r.uniform(0.7, 1.3) if jitter else WATER_W / 2
        left.append((p.x + nx * wl, p.y + ny * wl))
        right.append((p.x - nx * wr, p.y - ny * wr))
    poly = Polygon(left + right[::-1])
    return poly.intersection(inner)


def _stones(m, ls, r, inner):
    """Bank stones along the water line, breaking up the ribbon at street level."""
    L = ls.length
    for s in np.arange(2.0, L - 2.0, 3.0):
        if r.random() < 0.3:
            continue
        p = ls.interpolate(s)
        nx, ny = _normals(ls, s, L)
        side = 1 if r.random() < 0.5 else -1
        off = side * r.uniform(0.8, 2.2)
        x, y = p.x + nx * off, p.y + ny * off
        if not inner.buffer(-1.0).contains(shapely.Point(x, y)):
            continue
        w, d, h = r.uniform(0.4, 0.9), r.uniform(0.3, 0.7), r.uniform(0.18, 0.34)
        m.box("stone", (x, y, ground(x, y) + h * 0.5 - 0.08), (w, d, h), r.uniform(0, 180), r.choice(STONE))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "river")
    bx = cell_box(cell)
    x0, y0, x1, y1 = bx.bounds
    inner = sbox(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5)
    ls = _river(cell)
    if ls is not None:
        step = 2 if lod == 0 else 8
        bed = ls.buffer(BED_W / 2, cap_style=1, join_style=1).intersection(inner)
        wat = _water_poly(ls, inner, r, jitter=(lod == 0))
        if not bed.is_empty:
            m.drape("gravel", bed, BED_DZ, step, BED)
        if not wat.is_empty:
            # matte dark body (the water shader mirrors the sky at a graze and turns white)
            m.drape("flat", wat, WATER_DZ, step, WATER)
            # narrow mirror thread on top so the trickle still glints
            if lod == 0:
                core = _water_poly(ls, inner, r, jitter=False).buffer(-0.45, join_style=1)
                core = core.intersection(inner)
                if not core.is_empty:
                    m.drape("water", core, WATER_DZ + 0.03, 2, WATER_SHINE)
        if lod == 0:
            _stones(m, ls, r, inner)
    # gravel pad under the stone shelter at the west edge
    pad = Polygon([(-2800.6, 3326.8), (-2799.4, 3328.2), (-2795.6, 3325.6), (-2796.6, 3323.6)])
    m.drape("gravel", pad.intersection(inner), 0.10, 3, "#b0a48e")


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -2795.0, 3320.5, 20),     # trail junction by the shelter
        ("furniture/info_board", -2796.5, 3306.0, 200),    # trail junction markers
        ("furniture/bin_steel", -2794.0, 3318.5, 0),
    ):
        if R.in_lane(x, y, 0.4):
            continue
        yield n, x, y, ground(x, y) + 0.07, rot + r.uniform(-6, 6), 0.9 + 0.2 * r.random()