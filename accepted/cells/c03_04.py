"""c03_04 - the old core of Бъкстон: бл.6 (1963, Бс-2-63) and бл.7 panels,
бл.8 (14 fl) and бл.31Б (18 fl) towers, a row of 1990s-2000s flats and brick
buildings, small houses on Майор Горталов, allotment gardens to the west and
two empty construction sites.
Details: worn paths through the panel courtyards, playground equipment,
clothes lines, garden fences, one hoarded site."""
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
            if R.in_lane(*p, margin=.2) or c in ("building", "carriageway", "water", "cut"):
                flush()
            elif not run or math.dist(run[-1], p) > .05:
                run.append(p)
    flush()

def _hoard(m, ring, h=2.2, gate=()):
    r = list(ring)
    if math.dist(r[0], r[-1]) > 1e-6: r = r + [r[0]]
    rr = rng("c03_04", "hoard")
    COL = ["#75838a", "#6d7f85", "#7c888e", "#68787e"]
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

def _clothes(m, a, b):
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(*p, z), (*p, z + 2.3)], .035, sides=5, color="#6f7a80")
    for h in (1.75, 2.1):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                za + (zb - za) * t + h - .18 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 6)]
        m.tube("metal_dark", pts, .012, sides=4, caps=False)

def _fence(m, ring, h=1.15, gate=()):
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

    # courtyard paths: бл.6 -> playground -> бл.7, and бл.6 west -> бл.7 north
    _worn(m, sf, [(-1030.0, -768.0), (-1028.5, -773.5), (-1027.0, -779.5)])
    _worn(m, sf, [(-1033.0, -776.5), (-1024.0, -777.0), (-1014.0, -778.0), (-1004.0, -778.5), (-1001.0, -778.0)], width=1.5)
    # бл.8 south door -> past the bungalow towards the moderns
    _worn(m, sf, [(-1088.0, -742.0), (-1086.0, -734.0), (-1083.0, -726.0), (-1080.0, -716.0), (-1078.0, -708.0)], width=1.5)
    # between бл.7 and the industrial hall at Ген. Суворов
    _worn(m, sf, [(-1035.0, -790.0), (-1030.0, -786.0), (-1026.0, -782.0)], width=1.5)
    # house of Майор Горталов 12 (w363225540) to its gate
    _worn(m, sf, [(-1067.0, -701.0), (-1067.5, -696.0), (-1068.0, -691.0)], width=1.4)

    # two steel doors and a few crates on the blank west wall of the hall
    # (edge 0 of w313223034, along Ген. Суворов) so 26 m of concrete get a human scale
    ha, hb = (-1049.3, -779.9), (-1058.4, -804.1)
    hang = math.degrees(math.atan2(hb[1] - ha[1], hb[0] - ha[0]))
    def hall_pt(t, off=0.0):
        return (ha[0] + (hb[0] - ha[0]) * t - .94 * off, ha[1] + (hb[1] - ha[1]) * t + .35 * off)
    for t, wd, ht, col in ((.40, 1.0, 2.2, "#5d6f63"), (.76, 1.7, 2.5, "#67727f")):
        px, py = hall_pt(t, .07)
        z = float(ground(px, py))
        m.box("metal", (px, py, z + ht / 2), (wd, .1, ht), hang, color=col, bottom=False)
        cx, cy = hall_pt(t, .36)
        m.box("metal_dark", (cx, cy, z + ht + .07), (wd + .5, .62, .06), hang, bottom=False)
    for t, off, col, ra, zz in ((.58, .75, "#7a6a4f", 6, .4), (.62, 1.5, "#8b7355", -9, .4), (.62, 1.5, "#7a6a4f", 2, 1.15)):
        px, py = hall_pt(t, off)
        z = float(ground(px, py))
        m.box("wood", (px, py, z + zz), (.9 if zz < 1 else .7, .7, .8), hang + ra, color=col, bottom=False)

    # clothes lines in the courtyards of the panels (kept out of the tower footprints)
    _clothes(m, (-1016.0, -762.0), (-1011.0, -765.0))
    _clothes(m, (-1004.5, -746.5), (-1001.0, -748.5))
    _clothes(m, (-1094.5, -740.0), (-1090.5, -742.0))
    # (the allotment zone west of bl.8 is a road junction with no plots left to fence)

    # empty construction site (w1535190966) gets its hoarding
    _hoard(m, [(-1122.0, -709.3), (-1140.5, -696.5), (-1160.3, -725.7), (-1141.6, -739.6)], gate=(0,))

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
    # playground by бл.6 (w1584012589)
    add("furniture/swing", -1007.6, -757.5, 250)
    add("furniture/slide", -1010.8, -770.5, 70)
    # the tiny playground by the бл.8 car park (w1232709619)
    add("furniture/seesaw", -1111.0, -742.0, 15)
    add("furniture/spring_rider", -1109.5, -744.5, 200, .9)
    # bins by the stair doors of бл.6 / бл.8 (the 12 existing benches stay)
    add("furniture/bin_steel", -1030.5, -745.0, 0)
    add("furniture/bin_steel", -1084.0, -744.5, 90)
    add("furniture/bike_rack", -1024.0, -748.0, 90)   # бл.6 west side
    add("furniture/bike_rack", -1090.5, -745.0, 0)    # бл.8 south
    return out