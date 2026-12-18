"""c02_04 - north end of бул. Тодор Каблешков: the Kaufland retail strip, three
9-10 floor towers, the tram on Цар Борис III, the НЧ Вапцаров school, a row of
old garages and one genuinely unfinished 12-floor frame (Ай Джи Строй).
Details: worn paths across the middle grass, school and kiosk aprons, gravel
yards and drums at the garages, hoarding round the construction site."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "yard")

def _surface(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None

def _worn(m, sf, pts, width=1.7):
    run = []
    def flush():
        nonlocal run
        if len(run) > 1:
            m.ribbon("soil", run, width, lambda xs, ys: ground(xs, ys) + 0.085, color="#8c98c0")
        run = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(math.dist(a, b) / 2.0)))
        for k in range(n + 1):
            t = k / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            c = _surface(sf, *p)
            if R.in_lane(*p, margin=.2) or c in ("building", "carriageway", "water", "cut", "tram_bed"):
                flush()
            elif not run or math.dist(run[-1], p) > .05:
                run.append(p)
    flush()

def _hoard(m, ring, h=2.4, gate=()):
    r = list(ring)
    if math.dist(r[0], r[-1]) > 1e-6: r = r + [r[0]]
    rr = rng("c02_04", "hoard")
    COL = ["#5d6f63", "#66756a", "#586a60", "#6e7d72"]
    seg = 0
    for a, b in zip(r[:-1], r[1:]):
        n = max(1, int(round(math.dist(a, b) / 2.5)))
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            px, py = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
            qx, qy = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
            mx, my = (px + qx) / 2, (py + qy) / 2
            z = float(ground(mx, my))
            if seg not in gate:
                m.box("metal", (mx, my, z + h / 2), (math.dist((px, py), (qx, qy)), .05, h), ang,
                      color=rr.choice(COL), bottom=False)
            m.box("metal_dark", (px, py, z + (h + .15) / 2), (.09, .09, h + .15), 0, bottom=False)
            seg += 1

def _drum(m, x, y, color="#7c6a54"):
    z = float(ground(x, y))
    m.revolve("metal", [(0, 0), (.29, 0), (.29, .87), (.27, .9), (0, .9)], (x, y, z), sides=10, color=color)

def _fence(m, ring, h=1.15, gate=()):
    """low wooden garden fence: posts + two rails, gate = skipped edge indices"""
    r = list(ring)
    if math.dist(r[0], r[-1]) > 1e-6: r = r + [r[0]]
    for i, (a, b) in enumerate(zip(r[:-1], r[1:])):
        if i in gate: continue
        n = max(1, int(round(math.dist(a, b) / 2.5)))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            p = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            q = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            zp, zq = float(ground(*p)), float(ground(*q))
            m.box("wood", (p[0], p[1], zp + h / 2), (.08, .08, h), 0, color="#8b7355", bottom=False)
            for up in (h - .18, h - .62):
                m.tube("wood", [(*p, zp + up), (*q, zq + up)], .03, sides=4, caps=False, color="#96805f")

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)

    # worn paths across the middle grass (w542735409) between the towers
    _worn(m, sf, [(-1279.0, -719.5), (-1283.0, -727.0), (-1289.0, -734.0), (-1297.0, -740.0)])
    _worn(m, sf, [(-1262.0, -700.0), (-1252.0, -705.0), (-1243.0, -709.0), (-1236.0, -712.0)], width=1.5)
    # tower 4 -> the small garden (w1240238025)
    _worn(m, sf, [(-1232.0, -687.0), (-1228.0, -696.0), (-1223.0, -704.0), (-1218.0, -709.0)], width=1.5)
    # school front: path from the pavement to the entrance, then an apron
    _worn(m, sf, [(-1356.0, -614.0), (-1356.0, -618.0), (-1355.5, -622.0)], width=2.0)
    m.drape("paving_slab", Polygon([(-1362, -622), (-1349, -622), (-1349, -614), (-1362, -614)]), .135, step=2)
    # kiosk row by the school: small paved apron
    m.drape("paving_slab", Polygon([(-1356, -612), (-1345, -612), (-1345, -605), (-1356, -605)]), .135, step=2)

    # garage yard in the open wedge west of the garage row, between the service road
    # end and the Kableshkov road: gravel + two drums + one scrap corner
    m.drape("gravel", Polygon([(-1362.5, -742.5), (-1357.5, -742.5), (-1357.5, -731.5), (-1362.5, -731.5)]), .075, step=2)
    _drum(m, -1360.5, -739.0)
    _drum(m, -1360.0, -735.0, "#6f7a70")
    m.box("wood", (-1360.8, -732.8, float(ground(-1360.8, -732.8)) + .55), (2.2, 1.0, 1.1), 15, color="#7a6a4f", bottom=False)

    # hoarding round the Ай Джи Строй site (w991335715), gate at the SE corner
    _hoard(m, [(-1236.8, -613.6), (-1277.3, -643.3), (-1261.9, -662.2), (-1250.3, -652.6),
               (-1244.0, -654.6), (-1238.3, -652.2), (-1231.7, -645.0), (-1212.0, -663.9),
               (-1198.1, -648.0), (-1214.8, -629.6), (-1207.2, -624.1), (-1209.8, -618.2),
               (-1215.3, -612.6), (-1219.4, -615.3)], h=2.4, gate=(1, 2))

def place(cell):
    sf = surfaces(cell)
    def spot(x, y):
        c = _surface(sf, x, y)
        if c in _BLOCK or R.in_lane(x, y, .3): return None
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    def add(name, x, y, rot=0.0, sc=1.0):
        z = spot(x, y)
        if z is not None: out.append((name, x, y, round(z, 2), rot, sc))
    # benches: none exist in this cell yet
    add("furniture/bench", -1276.0, -722.0, 20)      # tower 10 fl, south
    add("furniture/bench", -1235.5, -690.0, 90)      # tower 4, south
    add("furniture/bench_iron", -1348.0, -620.5, 270)  # school apron
    add("furniture/bench", -1220.5, -724.0, 0)       # garden, south of the tower base
    add("furniture/bike_rack", -1352.0, -617.0, 0)   # school
    add("furniture/bike_rack", -1207.5, -766.0, 90)  # by the little kiosk on Каблешков
    add("furniture/bin_steel", -1204.5, -767.5, 0)
    add("furniture/bin_steel", -1345.5, -611.0, 0)   # kiosk row
    return out