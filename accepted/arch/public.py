"""Public buildings: schools, kindergartens, hospitals, government offices,
sports halls and Orthodox churches.

Params: wall_color, wall_color2, accent (church trim/dome), accent2 (church dome),
roof_color, roof ("flat" "gabled" "hipped"), levels, height, style.
Schools: the main-edge entrance gets a two-post porch, an "УЧИЛИЩЕ" sign, a
notice board and a muted ground-floor colour band, so it reads as a school.
Churches: cross-plan body inside the outline with apse, striped brick-and-stone
walls, arched windows, drum, dome (copper-green or lead), cross, west bell tower.
A building is a church by kind (church, chapel, temple, cathedral, and the
building register's "religious"), by name (храм, църква, ...) or by its religion
tag; Jewish and Muslim houses of worship and funeral halls stay generic blocks.
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Wall, Opening, rng
from parts.windows import facade
from parts.roofs import pitched_roof
from signs import sign_uv

# ---- colours (muted, sun-faded) ----
SCHOOL = ["#d9cda6", "#cfc3a6", "#d8cdb4", "#ccbda2", "#d6bfa0", "#c9c4b4", "#d3c8b0"]
KINDER = ["#e0d3ae", "#dcc9a4", "#d8cdb4"]
KINDER_PANEL = ["#c39a58", "#b06f58", "#6d8f72", "#5c7f9b", "#a67c50", "#b0a058", "#967086"]
HOSPITAL = ["#d8d8d0", "#ccd0ca", "#d5d5cd", "#c9cdd0", "#d2d4cc"]
GOV = ["#d8cdb4", "#cfc7b5", "#d6c9ae", "#c9c2b2"]
SPORTS = ["#c9ccc8", "#c4c7c2", "#cfd0c9", "#bfc4c4"]
BRICK = ["#a4573e", "#9d5a44", "#aa6046", "#96523c"]
STONE = "#d6cbb8"
TRIM_PLASTER = "#cbb894"                             # warmer trim on pale plaster walls
PILASTER = ["#d0c6ae", "#c9bfa6", "#d5cbb6"]
PLINTH = "#a29a89"
COPPER = "#5d9484"
LEAD = "#9aa2a8"
ROOF_METAL = ["#7fa892", "#98a1a8", "#8d999f", "#a8684c"]
GLASS = "#4c5a66"
DARKGLASS = "#3a4650"
WHITE = "#e2dccd"
GOLD = "#c39a45"
TILE = ["#9a4f3a", "#a65a41", "#8c4636"]


def _area(ring):
    return sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring))) / 2


def _tri_out(m, mat, pts, outv, color):
    """Triangle through pts (3 triplets), winding fixed so its normal agrees with outv."""
    p0, p1, p2 = (np.asarray(p, float) for p in pts)
    if np.dot(np.cross(p1 - p0, p2 - p0), outv) < 0:
        p1, p2 = p2, p1
    m.tri(mat, np.array([p0, p1, p2]), None, color)


def _ring_walls(ring, holes, z0, z1, party=None):
    """(edge index or None, party?, Wall) for outline and courtyard walls; every Wall faces outwards."""
    R = list(ring)
    for i in range(len(R)):
        yield i, bool((party or {}).get(i)), Wall(R[i], R[(i + 1) % len(R)], z0, z1)
    for h in holes or []:
        h = [tuple(p[:2]) for p in h]
        if _area(h) > 0:
            h = h[::-1]
        for i in range(len(h)):
            yield None, False, Wall(h[i], h[(i + 1) % len(h)], z0, z1)


class _Mass:
    """Ring + box + poly, so parts.roofs works on any volume."""
    def __init__(self, ring, holes=None):
        self.ring = list(ring)
        self.holes = holes or []
        xs = [p[0] for p in self.ring]; ys = [p[1] for p in self.ring]
        # rotated-rectangle sizes: roofs need the real width, not the axis-aligned bbox
        try:
            rc = np.array(Polygon(self.ring).minimum_rotated_rectangle.exterior.coords)
            self.box = [float(np.linalg.norm(rc[1] - rc[0])), float(np.linalg.norm(rc[2] - rc[1]))]
        except Exception:
            self.box = [max(xs) - min(xs), max(ys) - min(ys)]
        self.area = abs(_area(self.ring))

    def poly(self):
        return Polygon(self.ring, self.holes)

    def __getitem__(self, k):
        return getattr(self, k)

    def __contains__(self, k):
        return hasattr(self, k)


def masses(b, P):
    """(ring, holes, zg, z1, levels, roof_kind) for every volume to model."""
    h = P.get("height") or b.height or max(3.4 * (b.levels or 1), 3.4)
    parts = [p for p in (b.parts or []) if p.get("ring")]
    maxH = max([float(p.get("height") or 0) for p in parts] or [0])
    if parts and maxH + 1.5 < h:
        parts = []                      # parts don't explain the eaves: model the whole outline instead
    out = []
    for p in parts:
        ph = p.get("height") or 3.4 * (p.get("levels") or 1)
        zg = b.zg + (p.get("min_height") or 0)
        out.append((p["ring"], p.get("holes") or [], zg, zg + ph, p.get("levels") or 2, p.get("roof")))
    if parts:
        # outline area no part covers becomes a low annex, so the footprint is covered
        try:
            from shapely.ops import unary_union
            minH = min(float(p.get("height") or 0) or 3.4 for p in parts)
            miss = Polygon(b.ring, b.holes or []).difference(
                unary_union([Polygon(p["ring"], p.get("holes") or []) for p in parts]))
            ah = min(7.0, max(3.2, minH * .55))
            for g in ([miss] if miss.geom_type == "Polygon" else list(getattr(miss, "geoms", []))):
                if g.is_empty or g.area < 15:
                    continue
                out.append((list(g.exterior.coords)[:-1], [list(hh.coords)[:-1] for hh in g.interiors],
                            b.zg, b.zg + ah, 1, None))
        except Exception:
            pass
    if not out:
        roof = P.get("roof") or (b.roof or {}).get("shape")
        lv = P.get("levels") or b.levels or max(1, round(h / 3.2))
        out = [(b.ring, b.holes or [], b.zg, b.zg + h, lv, roof)]
    return out


def flat_top(m, ring, holes, z, lod, r, color=None, parapet=.55, details=True):
    """Waterproofed flat roof with parapet, stair box and vents."""
    color = color or "#8b8a86"
    m.polygon("flat" if lod == 2 else "roof_bitumen", ring, z, holes or (), color)
    if lod == 2:
        return
    P = Polygon(ring, holes)
    q = P.buffer(-.28, join_style=2)
    band = P.difference(q)
    pc = "#bdb9af"
    if lod == 0 and not band.is_empty and band.area > .5:
        m.shape("concrete", band, z + parapet, pc)
        m.prism("concrete", list(P.exterior.coords)[:-1], z, z + parapet,
                [list(h.coords)[:-1] for h in P.interiors], top=False, color=pc)
    if details and P.area > 250:
        p = P.representative_point()
        m.box("plaster", (p.x, p.y, z + 1.1), (3.4, 2.8, 2.2), 0, "#b5b1a8")
        for k in range(3):
            x = p.x + math.cos(k * 2.1 + 1) * P.length * .1
            y = p.y + math.sin(k * 2.1 + 1) * P.length * .05
            if P.contains(Polygon([(x - .4, y - .4), (x + .4, y - .4), (x + .4, y + .4), (x - .4, y + .4)])):
                m.box("metal_dark", (x, y, z + .45), (.7, .7, .9), 0, "#8f8c85")


def red_cross(m, w, u, v, s=.95):
    """White panel with a red cross on a wall (hospitals, clinics)."""
    m.panel("flat", w, u - s / 2, v - s / 2, s, s, .04, "#eceae2")
    m.block("flat", w, u - .12, v - .34, .24, .68, .04, .11, "#c03a2e")
    m.block("flat", w, u - .34, v - .12, .68, .24, .04, .11, "#c03a2e")


def entrance_big(m, w, u, gw, lod, r, portal=None, ramp=False):
    """Wide entrance: double door, side lights, canopy on columns, steps (+ramp)."""
    if lod == 2:
        return
    pc = portal or "#c6bda9"
    if lod == 1:
        m.panel("door", w, u - .95, gw, 1.9, 2.3, .02, "#54432f")
        m.block("concrete", w, u - 1.7, gw + 2.55, 3.4, .18, 0, 1.6, "#b7b3a9")
        return
    m.block("stone", w, u - 1.45, gw, .3, 3.05, 0, .14, pc)
    m.block("stone", w, u + 1.15, gw, .3, 3.05, 0, .14, pc)
    m.block("stone", w, u - 1.45, gw + 2.75, 2.9, .32, 0, .14, pc)
    m.panel("door", w, u - 1.05, gw, 2.1, 2.5, .04, "#5a4632")
    m.panel("glass", w, u - .92, gw + 1.4, .8, 1.0, .05, "#6d7d8a")
    m.panel("glass", w, u + .12, gw + 1.4, .8, 1.0, .05, "#6d7d8a")
    m.block("concrete", w, u - 2.0, gw + 3.2, 4.0, .17, 0, 1.9, "#b5b1a8")
    for s in (-1, 1):
        m.block("concrete", w, u + s * 1.6 - .1, gw, .2, 3.2, 1.5, 1.7, "#a9a59b")
    for k in range(3):
        m.block("concrete", w, u - 1.9 + .25 * k, gw - .51 + .17 * k, 3.8 - .5 * k, .17, 0, 1.75 - .5 * k, "#aca89e")
    if ramp:
        Wd, drop = 1.5, .55
        L = min(5.0, w.L - (u + 2.1) - .3)          # keep the ramp on its wall
        u0 = u + 2.1
        if L < 2.5 and u - 2.4 >= 2.8:              # not enough room right: go left instead
            L = min(5.0, u - 2.4)
            u0 = u - 2.1 - L
        if L >= 2.5:
            m.quad("paving", w.at(u0, gw, 0), w.at(u0 + L, gw - drop, 0), w.at(u0 + L, gw - drop, Wd), w.at(u0, gw, Wd), "#b3ada1")
            for n0 in (0, Wd):
                tri = [w.at(u0, gw, n0), w.at(u0 + L, gw - drop, n0), w.at(u0, gw - drop, n0)]
                m.tri("concrete", np.array(tri if n0 == 0 else tri[::-1]), None, "#a5a199")


SCHOOL_BAND = ["#b08d5e", "#9c9070", "#a5795c", "#8f978b"]        # muted ground-floor bands
NOTICE_COLS = ["#ece8dc", "#e2e8e6", "#dfe6e4", "#e6ddc8", "#dde4dd", "#d5dcde"]


def school_entrance(m, w, u, gw, lod, st, side):
    """School main entrance: porch on two posts, canopy with an УЧИЛИЩЕ sign,
    steps. side: +1/-1 bay left blank for the notice board (0: none)."""
    if lod >= 2:
        return
    if lod == 1:
        m.panel("door", w, u - .95, gw, 1.9, 2.3, .02, "#54432f")
        m.block("concrete", w, u - 1.85, gw + 2.95, 3.7, .16, 0, 1.6, "#b5b1a8")
        for sd in (-1, 1):
            m.block("concrete", w, u + sd * 1.65 - .11, gw, .22, 2.95, 0, 1.5, "#b0aca2")
        return
    pc = "#c9c0ab"
    off = min(2.0, max(1.55, w.L / 2 - .5))
    m.block("concrete", w, u - off - .45, gw + 2.95, 2 * off + .9, .18, 0, 1.95, "#b5b1a8")   # canopy slab
    for sd in (-1, 1):
        m.block("plaster", w, u + sd * off - .15, gw - .5, .3, 3.29, 1.5, 1.8, "#c2beb2")     # square post
        m.block("plaster", w, u + sd * off - .22, gw + 2.63, .44, .16, 1.44, 1.86, pc)        # capital
        m.block("plaster", w, u + sd * off - .21, gw - .5, .42, .2, 1.43, 1.87, "#aca89e")    # base
    m.block("plaster", w, u - 1.37, gw, .24, 2.9, 0, .13, pc)                                 # door surround
    m.block("plaster", w, u + 1.13, gw, .24, 2.9, 0, .13, pc)
    m.block("plaster", w, u - 1.37, gw + 2.66, 2.74, .24, 0, .13, pc)
    m.panel("door", w, u - 1.05, gw, 2.1, 2.55, .04, "#5a4632")
    m.panel("glass", w, u - .92, gw + 1.5, .8, 1.0, .05, "#6d7d8a")
    m.panel("glass", w, u + .12, gw + 1.5, .8, 1.0, .05, "#6d7d8a")
    for k in range(3):                                                                          # steps
        m.block("concrete", w, u - 1.9 + .25 * k, gw - .51 + .17 * k, 3.8 - .5 * k, .17, 0, 1.8 - .55 * k, "#aca89e")
    sh = min(.9, st - 2.6)                                                                      # sign above the canopy
    if sh >= .55:
        sw = min(4 * sh, w.L - 1.0, 2 * off + .9)
        u0, v0 = min(max(u - sw / 2, .5), w.L - sw - .5), gw + 3.3
        m.block("flat", w, u0 - .08, v0 - .07, sw + .16, sh + .14, 0, .1, "#e6e3da")
        m.quad("sign", w.at(u0, v0, .11), w.at(u0 + sw, v0, .11),
               w.at(u0 + sw, v0 + sh, .11), w.at(u0, v0 + sh, .11), uv=sign_uv("amenity=school"))
        for uu in (u0 + sw * .22, u0 + sw * .78):
            m.block("metal_dark", w, uu - .04, v0 - .2, .08, .2, 0, .08, "#3c4147")
    if side:                                                                                    # notice board on the blank bay
        bu = u + side * 3.1
        if .8 < bu - .95 and bu + .95 < w.L - .8:
            bv = gw + .95
            m.block("metal_dark", w, bu - .95, bv, 1.9, 1.35, 0, .07, "#41464c")
            m.panel("flat", w, bu - .84, bv + .1, 1.68, 1.13, .08, "#b39a6a")                  # cork face
            nr = rng(round(w.p[0], 1), round(w.p[1], 1), "notice")
            for i in range(6):
                nu = bu - .74 + (i % 3) * .5 + nr.uniform(-.04, .04)
                nv = bv + .17 + (i // 3) * .55 + nr.uniform(-.03, .03)
                m.panel("flat", w, nu, nv, .42, .48, .09, nr.choice(NOTICE_COLS))
            m.block("metal_dark", w, bu - 1.05, bv + 1.35, 2.1, .06, 0, .28, "#3f444a")        # hood


def ribbon_wall(m, w, lod, color, floors, gw, st, margin=.8):
    """Continuous band of glazed windows per floor (hospitals, sports halls)."""
    ops = []
    for f in range(floors):
        v0 = gw + f * st + .95
        hh = min(1.6, st - 1.55)
        if hh < .8 or v0 + hh > w.H - margin:
            continue
        ops.append(Opening(.45, v0, max(.5, w.L - .9), hh, .16))
    if lod == 2:
        m.wall("flat", w, color=color)
        return
    m.wall("plaster", w, ops, color)
    if lod == 1:
        for o in ops:
            m.panel("glass", w, o.u, o.v, o.w, o.h, .02, "#5c6a76")
        return
    for o in ops:
        m.panel("glass", w, o.u, o.v, o.w, o.h, -.14, GLASS)
        for u in np.arange(o.u + .1, o.u + o.w - .1, 1.45):
            m.block("metal", w, u, o.v, .07, o.h, -.16, -.02, "#41474d")
        m.block("concrete", w, o.u - .06, o.v + o.h, o.w + .12, .14, 0, .07, "#c9c5bb")


# =====================================================================
# generic blocks (schools, kindergartens, hospitals, government, sports)
# =====================================================================
def block(b, m, ring, holes, zg, z1, levels, roof, lod, r, P, party, ent, is_main):
    z0 = b.z0; gw = zg - z0; H = z1 - zg
    kind = (b.kind or "").lower(); nm = (b.name or "").lower()
    kinder = kind == "kindergarten" or "градин" in nm
    hosp = kind in ("hospital", "clinic") or "болниц" in nm or "сбал" in nm or "клиник" in nm
    sports = kind in ("sports_centre", "sports_hall", "stadium")
    school = kind == "school" or "училищ" in nm
    levels = max(1, min(int(levels or 2), max(1, round(H / 2.4))))
    st = H / levels
    pal = KINDER if kinder else HOSPITAL if hosp else SPORTS if sports else GOV
    colr = rng(b.id, "col", round(zg, 1))
    color = P.get("wall_color") or colr.choice(pal)
    color2 = P.get("wall_color2")
    accent = P.get("accent") or (KINDER_PANEL[rng(b.id, "acc").randrange(len(KINDER_PANEL))] if kinder else "#b9b0a0")
    wstyle = "white" if kinder else colr.choice(["white", "white", "brown", "dark"])
    # colour panels on kindergartens: fixed layout, identical in every lod
    panels = {}
    if kinder:
        pr = rng(b.id, "kpanels")
        for f in range(1, levels):
            for k in range(14):
                if pr.random() < .2:
                    panels[(f, k)] = pr.choice(KINDER_PANEL)
    mass = _Mass(ring, holes)
    for ei, isp, w in _ring_walls(ring, holes, z0, z1, party):
        if w.L < .05:
            continue
        if lod == 2:
            m.wall("flat", w, color=color)
            continue
        if isp or w.L < 1.2:
            m.wall("plaster", w, color=color)
            continue
        front = is_main and ei in ent
        n_bay = max(1, round(w.L / 3.3)); s = w.L / n_bay
        u_e = (ent.get(ei) if ent.get(ei) is not None else w.L / 2) if front else 0
        bay = min(n_bay - 1, max(0, int(u_e / s))) if front else -1
        ent_side = (1 if bay + 1 < n_bay else -1 if bay - 1 >= 0 else 0) if front and school else 0
        if front:
            if school:
                school_entrance(m, w, (bay + .5) * s, gw, lod, st, ent_side)
            else:
                entrance_big(m, w, (bay + .5) * s, gw, lod, r, accent, ramp=hosp and not holes)
        if hosp:
            ribbon_wall(m, w, lod, color, levels, gw, st)
        elif sports:
            ribbon_wall(m, w, lod, color, 1, gw + (levels - 1) * st, st, margin=.4)
        else:
            skip = (lambda f, k: (f == 0 and k == bay) or (f == 0 and k == bay + ent_side)
                    or panels.get((f, k)) is not None)
            facade(m, w, lod, r, "plaster", color, levels, n_bay, st, gw,
                   ww=min(1.6, s - .7), wh=min(1.85, st - 1.3), sillh=.85, style=wstyle, skip=skip)
            if lod == 0 and not (hosp or sports or kinder):
                wk = ei if ei is not None else round(w.p[0], 1)     # AC units, never on party or panel bays
                for f in range(levels):
                    for k in range(n_bay):
                        if not skip(f, k) and rng(b.id, "ac", wk, f, k).random() < .13:
                            m.block("metal", w, (k + .5) * s - .31, gw + f * st + .3, .62, .44, .07, .36, "#b6b4ad")
            if lod == 0:
                for (f, k), c in panels.items():
                    if k < n_bay:
                        u0, v0 = k * s + .12, gw + f * st + .15
                        pw, ph0 = s - .24, st - .3
                        m.panel("plaster", w, u0, v0, pw, ph0, .04, c)
                        gww, gwh = min(1.4, pw - .9), min(1.5, ph0 - 1.0)     # window inside the panel
                        gu, gv = u0 + (pw - gww) / 2, v0 + (ph0 - gwh) / 2
                        m.block("plaster", w, gu - .09, gv - .09, gww + .18, .09, .04, .13, WHITE)
                        m.block("plaster", w, gu - .09, gv + gwh, gww + .18, .09, .04, .13, WHITE)
                        m.block("plaster", w, gu - .09, gv, .09, gwh, .04, .13, WHITE)
                        m.block("plaster", w, gu + gww, gv, .09, gwh, .04, .13, WHITE)
                        m.panel("glass", w, gu, gv, gww, gwh, .13, DARKGLASS)
        if lod == 0:
            if school:                                    # muted colour band round the ground floor
                bc = rng(b.id, "sband").choice(SCHOOL_BAND)
                ue = (bay + .5) * s
                segs = [(0, ue - 1.6), (ue + 1.6, w.L)] if front else [(0, w.L)]
                for a0, a1 in segs:
                    a0, a1 = max(0.0, a0), min(w.L, a1)
                    if a1 - a0 > .5:
                        m.block("plaster", w, a0, gw, a1 - a0, .75, 0, .07, bc)
            else:
                m.block("stone", w, 0, gw, w.L, .6, 0, .07, PLINTH)
            if sports:
                for u in np.arange(2.5, w.L - 1.5, 6.0):
                    m.block("plaster", w, u - .18, gw + .6, .36, H - 1.2, 0, .2, "#b9b6ae")
                m.block("plaster", w, 0, w.H - .8, w.L, .5, 0, .1, color2 or "#b9b6ae")
            else:
                m.block("plaster", w, 0, w.H - .42, w.L, .3, 0, .09, color2 or WHITE)
            if hosp:
                red_cross(m, w, min(w.L - 1.2, (bay + .5) * s + 3.0 if front else w.L / 2), gw + 3.7)
    # roof
    rshape = P.get("roof") or roof
    rc = P.get("roof_color")
    if rshape in ("gabled", "hipped") and not holes and mass.box[0] > 6 and mass.box[1] > 6:
        if lod == 2:
            m.polygon("flat", ring, z1, holes, rc or "#9a4f3a")
        else:
            # lod1 draws the pitch as stepped prisms (ridge ~ 1.18 * half-width * tan p):
            # keep the ridge within the check tolerance so it never floats past the data height
            tol = max(6.5, .35 * H + 3.5)
            D = min(mass.box) / 2 + .45
            pitch = 30.0
            tmax = tol / (D * 4 / 3.4) if D > 0 else 1.0
            if math.tan(math.radians(pitch)) > tmax:
                pitch = max(10.0, math.degrees(math.atan(tmax * .97)))
            pitched_roof(m, mass, z1, lod, r, rshape, pitch, .45, rc or r.choice(TILE))
    else:
        flat_top(m, ring, holes, z1, lod, r, rc or ("#7d8286" if sports else None),
                 parapet=1.0 if sports else .55)


# =====================================================================
# Orthodox church
# =====================================================================
def _clear(poly, pt, dirv, step=.25, n=40):
    """Distance from pt to the boundary of poly along dirv (unit 2D)."""
    for i in range(1, n + 1):
        if not poly.contains(Point(pt[0] + dirv[0] * i * step, pt[1] + dirv[1] * i * step)):
            return (i - 1) * step
    return n * step


def arch_win(m, w, u, v, ww, wh, lod, frame=WHITE, glass=GLASS):
    """Arched window on a wall surface: glass, stone arch band, jambs, sill."""
    if lod == 2:
        return
    if lod == 1:
        m.panel("glass", w, u, v, ww, wh, .02, glass)
        return
    rh = wh - ww / 2
    m.panel("glass", w, u, v, ww, rh, .025, glass)
    cu, cv, R = u + ww / 2, v + rh, ww / 2
    aa = np.linspace(0, math.pi, 7)
    tri = []
    for i in range(6):
        tri += [w.at(cu, cv, .025),
                w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .025),
                w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .025)]
    m.tri("glass", np.array(tri), None, glass)
    ab = np.linspace(0, math.pi, 13)
    for i in range(12):
        m.quad("stone",
               w.at(cu + R * math.cos(ab[i]), cv + R * math.sin(ab[i]), .05),
               w.at(cu + (R + .16) * math.cos(ab[i]), cv + (R + .16) * math.sin(ab[i]), .05),
               w.at(cu + (R + .16) * math.cos(ab[i + 1]), cv + (R + .16) * math.sin(ab[i + 1]), .05),
               w.at(cu + R * math.cos(ab[i + 1]), cv + R * math.sin(ab[i + 1]), .05), frame)
    m.block("stone", w, u - .13, v, .13, rh, .02, .09, frame)
    m.block("stone", w, u + ww, v, .13, rh, .02, .09, frame)
    m.block("stone", w, u - .2, v - .06, ww + .4, .1, 0, .12, frame)


def church(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    h = P.get("height") or b.height or 6.0
    colr = rng(b.id, "ch")
    brick = colr.random() < .68
    base = P.get("wall_color") or (colr.choice(BRICK) if brick else "#ddd5c4")
    body_mat = "flat" if lod == 2 else ("brick" if brick else "plaster")
    trim = P.get("accent") or (STONE if brick else TRIM_PLASTER)
    dome_c = P.get("accent2") or colr.choice([COPPER, COPPER, LEAD])
    roof_c = P.get("roof_color") or colr.choice(ROOF_METAL)
    # ---- low annexes from parts; tall ground-based parts become the church's own tower(s)
    tall = []
    for p in b.parts or []:
        ph = p.get("height") or 3.4
        if not p.get("ring"):
            continue
        if ph > 4.6:
            if (p.get("min_height") or 0) <= .05:       # ground-based: modelled as a tower below
                tall.append((p, ph))
            continue
        if lod == 2:
            continue
        azg = zg + (p.get("min_height") or 0)
        block(b, m, p["ring"], p.get("holes") or [], azg, azg + ph, p.get("levels") or 1,
              p.get("roof") if p.get("roof") in ("gabled", "hipped") else None,
              lod, r, {**P, "wall_color": None, "roof": None}, {}, {}, False)
    # ---- frame: long axis of the plot, +u = east
    poly = Polygon(b.ring).buffer(0)
    rc = list(poly.minimum_rotated_rectangle.exterior.coords)
    e0 = np.array(rc[1]) - np.array(rc[0]); e1 = np.array(rc[2]) - np.array(rc[1])
    u = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
    u = u / (np.hypot(*u) or 1)
    if u[0] < 0:
        u = -u
    v = np.array([-u[1], u[0]])
    if v[1] < 0:
        v = -v
    pr = np.array(rc[:-1])
    pu, pv = pr @ u, pr @ v
    Lu, Lv = pu.max() - pu.min(), pv.max() - pv.min()
    Cw = pu.mean() * u + pv.mean() * v          # world point of the local (0, 0)

    def W(a, bb):
        return Cw + u * a + v * bb

    # ---- tall ground-based parts: the bell tower(s) of the church. The register splits a
    # tower into stacked fragments at the same spot; only the tallest level counts for the
    # height the checker expects, and only a slender part is a tower (not the main mass).
    top_rel = max([b.z1 - zg] + [(p.get("height") or 0) for p in (b.parts or [])])
    tall.sort(key=lambda t: (-t[1], t[0].get("roof") not in ("dome", "pyramidal")))
    kept = []
    for p, ph in tall:
        if ph < top_rel - .05:
            continue
        pr = Polygon(p["ring"])
        if pr.area > 24:                              # a wide part is a wing of the building, not a tower
            continue
        c = np.array(pr.centroid.coords[0])
        if any(math.dist(c, q) < 2.5 for q in kept):
            continue
        if not poly.contains(pr):
            continue
        kept.append(c)
        cx, cy = c
        tt = zg + (p.get("min_height") or 0) + ph
        ring_t = p["ring"]
        if lod == 2:                                  # far away: a tower only needs 5 corners
            pg = Polygon(ring_t)
            for st in (.3, .6, 1.0, 1.6):
                s = pg.simplify(st)
                if s.is_empty or s.geom_type != "Polygon":
                    break
                ring_t = list(s.exterior.coords)[:-1]
                if len(ring_t) <= 5:
                    break
        m.prism(body_mat, ring_t, z0, tt, top=True, color=base)
        if lod < 2:
            ring_b = list(Polygon(p["ring"]).buffer(.08, join_style=2).exterior.coords)[:-1]
            m.prism("plaster", ring_b, zg, zg + .6, top=False, color="#b3a897")     # stone base
            m.prism("plaster", ring_b, tt - .32, tt, top=False, color=trim)         # cornice
            nring = p["ring"]
            for i in range(len(nring)):
                w = Wall(nring[i], nring[(i + 1) % len(nring)], zg, tt)
                if w.L < 1.5:
                    continue
                arch_win(m, w, w.L / 2 - .45, tt - zg - 1.95, .9, 1.6, lod, frame=trim)
                if tt - zg > 9:
                    arch_win(m, w, w.L / 2 - .45, tt - zg - 5.45, .9, 1.6, lod, frame=trim)
        if (p.get("roof") or "") == "dome":
            Rt = min(.42 * math.sqrt(pr.area), 1.5)
            if Rt >= .55:
                m.revolve("flat" if lod == 2 else "roof_metal",
                          [(Rt, 0), (Rt * .96, Rt * .45), (Rt * .8, Rt * .8), (Rt * .5, Rt * 1.05), (.03, Rt * 1.18)] if lod < 2
                          else [(Rt, 0), (.03, Rt * 1.1)],
                          (cx, cy, tt), sides=14 if lod == 0 else 8 if lod == 1 else 4, color=dome_c)
                if lod < 2:
                    zc3 = tt + Rt * 1.18
                    m.tube("metal", [[cx, cy, zc3 - .05], [cx, cy, zc3 + .7]], .04, 6, GOLD)
                    m.tube("metal", [[cx - .22, cy, zc3 + .42], [cx + .22, cy, zc3 + .42]], .035, 5, GOLD)

    # ---- cross plan, shrunk until it fits inside the plot
    aw = min(max(.52 * min(Lu, Lv), 3.0), 6.5)
    k = 1.0
    for _ in range(6):
        tw = aw * .82 * k
        Ln = min((.94 * Lu - 1.2) * k, 26.0)
        Lt = min((.94 * Lv - 1.2) * k, 22.0)
        hu, hv, a2, t2 = Ln / 2, Lt / 2, aw / 2, tw / 2
        loc = [(-hu, -a2), (-t2, -a2), (-t2, -hv), (t2, -hv), (t2, -a2), (hu, -a2),
               (hu, a2), (t2, a2), (t2, hv), (-t2, hv), (-t2, a2), (-hu, a2)]
        ring2 = [tuple(W(*p)) for p in loc]
        cross = Polygon(ring2)
        if poly.contains(cross):
            break
        k *= .85
    if _area(ring2) < 0:
        ring2 = ring2[::-1]
    ze = zg + min(max(.72 * h, 4.0), max(h - 2.5, 4.0))
    Rd = min(max(aw * .46, 1.1), 2.3)
    dh = min(max(aw * .5, 1.5), 2.4)
    dR = Rd + .12
    rise = (aw / 2 + .3) * .55
    dh = max(dh, rise + .95)                      # drum stands proud of the arm roofs
    # one-storey churches on wide plots: keep drum, dome and cross inside the height
    # the checker allows above the eaves (same budget as ks check, with a margin)
    room = max(6.5, .35 * h + 3.5) - .3 + h - (ze - zg)
    dR = min(dR, max(.55, (room - .22 - dh - .95) / 1.18))
    Rd = min(Rd, max(.5, dR - .12))
    # ---- terrace over the whole plot (also keeps the footprint covered)
    m.polygon("flat" if lod == 2 else "paving", b.ring, zg + .12, (), "#b6afa2")
    if lod < 2:
        m.prism("kerb", b.ring, z0, zg + .12, top=False, color="#a49c8e")
    # ---- body: striped brick-and-stone walls
    m.prism(body_mat, ring2, z0, ze, top=False, color=base)
    if lod == 0:
        band = Polygon(ring2).buffer(.07, join_style=2)
        zb = zg + 1.05
        while zb + .3 < ze - .35:
            m.prism("plaster", list(band.exterior.coords)[:-1], zb, zb + .3, top=False, color=trim)
            zb += 1.35
        band2 = Polygon(ring2).buffer(.09, join_style=2)
        m.prism("stone", list(band2.exterior.coords)[:-1], zg, zg + .75, top=False, color="#b3a897")
        m.prism("plaster", list(band.exterior.coords)[:-1], ze - .32, ze, top=False, color=trim)
        # arched windows on the side walls (never on the arm ends)
        rows = [1.7] + ([4.5] if ze - zg > 6.4 else []) + ([7.3] if ze - zg > 9.5 else [])
        pil = None if (brick or ze - zg < 9) else rng(b.id, "pil").choice(PILASTER)
        for i in range(len(ring2)):
            p, q = np.array(ring2[i]), np.array(ring2[(i + 1) % len(ring2)])
            mid = (p + q) / 2 - Cw
            if abs(mid @ u) > Ln / 2 - .4:
                continue
            w = Wall(p, q, zg, ze)
            if w.L < 2.4:
                continue
            kk = max(1, round(w.L / 3.4))
            if pil is not None:                       # vertical pilasters between the bays
                for j in range(kk + 1):
                    m.block("plaster", w, j * w.L / kk - .18, .8, .36, ze - zg - 1.3, 0, .06, pil)
            for j in range(kk):
                if rng(b.id, "win", i, j).random() < .1:
                    continue
                for rr in rows:
                    arch_win(m, w, (j + .5) * w.L / kk - .475, rr, .95, 1.95, 0,
                             frame=WHITE if brick else trim)
    elif lod == 1:
        for i in range(len(ring2)):
            p, q = np.array(ring2[i]), np.array(ring2[(i + 1) % len(ring2)])
            mid = (p + q) / 2 - Cw
            if abs(mid @ u) > Ln / 2 - .4 or math.dist(p, q) < 2.4:
                continue
            w = Wall(p, q, zg, ze)
            kk = max(1, round(w.L / 3.4))
            for j in range(kk):
                m.panel("glass", w, (j + .5) * w.L / kk - .5, 1.7, 1.0, 1.95, .02, GLASS)
    # ---- gable roofs over the arms + oculi in the transept gables
    if lod < 2:
        cross = hv > aw / 2 + .35                  # transept actually proud of the nave?
        arms = [(-hu, hu, True, 1), (-hu, hu, True, -1)]
        if cross:
            arms += [(-hv, hv, False, 1), (-hv, hv, False, -1)]
        for (lo, hi, along_u, sgn) in arms:
            for s in (1, -1):
                if along_u:
                    A, B2 = W(lo, s * (aw / 2 + .28)), W(hi, s * (aw / 2 + .28))
                    Cc, Dd = W(hi, 0), W(lo, 0)
                    outv = np.array([v[0] * s, v[1] * s, .2])
                else:
                    A, B2 = W(s * (tw / 2 + .28), lo), W(s * (tw / 2 + .28), hi)
                    Cc, Dd = W(0, hi), W(0, lo)
                    outv = np.array([u[0] * s, u[1] * s, .2])
                _tri_out(m, "roof_metal", [(*A, ze - .12), (*B2, ze - .12), (*Cc, ze + rise)], outv, roof_c)
                _tri_out(m, "roof_metal", [(*A, ze - .12), (*Cc, ze + rise), (*Dd, ze + rise)], outv, roof_c)
        for sgn in (1, -1):
            g1, g2 = W(sgn * hu, -aw / 2), W(sgn * hu, aw / 2)
            _tri_out(m, body_mat, [(*g1, ze), (*g2, ze), (*W(sgn * hu, 0), ze + rise)],
                     np.array([u[0] * sgn, u[1] * sgn, 0.0]), base)
            if cross:
                g1, g2 = W(-tw / 2, sgn * hv), W(tw / 2, sgn * hv)
                _tri_out(m, body_mat, [(*g1, ze), (*g2, ze), (*W(0, sgn * hv), ze + rise)],
                         np.array([v[0] * sgn, v[1] * sgn, 0.0]), base)
        # round oculus in the two transept gables (skip when no cross or the drum crowds the gable)
        for sgn in ((1, -1) if lod == 0 and cross and hv > Rd + .55 else ()):
            nrm = v * sgn
            ctr = np.array(W(0, sgn * hv)) + nrm * .03
            tng = np.array([-nrm[1], nrm[0]])
            zc = ze + rise * .4
            arc = []                                       # trim ring behind, dark glass in front
            for a in np.linspace(0, 2 * math.pi, 13):
                p2 = ctr - nrm * .02 + .55 * math.cos(a) * tng
                arc.append([p2[0], p2[1], zc + .55 * math.sin(a)])
            tri = []
            for i in range(12):
                tri += [[ctr[0] - nrm[0] * .02, ctr[1] - nrm[1] * .02, zc], arc[i], arc[i + 1]]
            m.tri("plaster", np.array(tri), None, trim)
            arc = []
            for a in np.linspace(0, 2 * math.pi, 13):
                p2 = ctr + .4 * math.cos(a) * tng
                arc.append([p2[0], p2[1], zc + .4 * math.sin(a)])
            tri = []
            for i in range(12):
                tri += [[ctr[0], ctr[1], zc], arc[i], arc[i + 1]]
            m.tri("glass", np.array(tri), None, DARKGLASS)
        for A, B2 in [(W(-hu, 0), W(hu, 0))] + ([(W(0, -hv), W(0, hv))] if cross else []):   # ridge caps
            m.tube("metal", [[*A, ze + rise + .02], [*B2, ze + rise + .02]], .09, 5, roof_c)
    # ---- apse (east), drum, dome, cross
    A2 = W(hu - .25, 0)
    Ra = min(aw * .46, _clear(poly, A2, u) - .35)
    if Ra > 1.1:
        if lod == 2:
            m.revolve("flat", [(Ra, zg), (Ra, ze)], (A2[0], A2[1], 0), sides=6, color=base)
            m.revolve("flat", [(Ra + .14, ze), (Ra * .8, ze + Ra * .45), (.04, ze + Ra * .9)],
                      (A2[0], A2[1], 0), sides=6, color=dome_c)
        else:
            m.revolve(body_mat, [(Ra, z0), (Ra, ze)], (A2[0], A2[1], 0), sides=16 if lod == 0 else 8, color=base)
            if lod == 0:
                for zb in (zg + 1.05, zg + 2.4, zg + 3.75):
                    if zb + .3 < ze - .2:
                        m.revolve("plaster", [(Ra + .06, zb), (Ra + .06, zb + .3)], (A2[0], A2[1], 0), sides=16, color=trim)
            for ang in (-.85, 0, .85):
                dirv = math.cos(ang) * u + math.sin(ang) * v
                tng = np.array([-dirv[1], dirv[0]])
                p0 = A2 + dirv * (Ra + .03)
                m.quad("glass", [*(p0 - tng * .26), zg + 1.9], [*(p0 + tng * .26), zg + 1.9],
                       [*(p0 + tng * .26), zg + 3.9], [*(p0 - tng * .26), zg + 3.9], DARKGLASS)
            m.revolve("roof_metal",
                      [(Ra + .14, ze), (Ra * .8, ze + Ra * .45), (Ra * .4, ze + Ra * .75), (.04, ze + Ra * .95)],
                      (A2[0], A2[1], 0), sides=16 if lod == 0 else 8, color=dome_c)
    C0 = W(0, 0)
    sides = 12 if lod == 0 else 8 if lod == 1 else 6
    dring = [(C0[0] + Rd * math.cos(t), C0[1] + Rd * math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    m.prism("flat" if lod == 2 else "plaster", dring, ze - .05, ze + dh, top=False, color=WHITE)
    if lod < 2:
        for i in range(0, sides, 2):
            w = Wall(dring[i], dring[(i + 1) % sides], ze, ze + dh)
            m.panel("glass", w, w.L * .3, dh * .25, w.L * .4, dh * .55, .03, DARKGLASS)
        rr = Rd + .16
        dring2 = [(C0[0] + rr * math.cos(t), C0[1] + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
        m.prism("plaster", dring2, ze + dh, ze + dh + .22, top=False, color=trim)
    zt = ze + dh + (.22 if lod < 2 else 0)
    m.revolve("flat" if lod == 2 else "roof_metal",
              [(dR, 0), (dR * .96, dR * .45), (dR * .8, dR * .8), (dR * .5, dR * 1.05), (.03, dR * 1.18)] if lod < 2
              else [(dR, 0), (.03, dR * 1.1)],
              (C0[0], C0[1], zt), sides=14 if lod == 0 else 8 if lod == 1 else 6, color=dome_c)
    if lod < 2:
        zc = zt + dR * 1.18
        m.tube("metal", [[C0[0], C0[1], zc - .05], [C0[0], C0[1], zc + .95]], .05, 6, GOLD)
        m.tube("metal", [[C0[0] - .3, C0[1], zc + .58], [C0[0] + .3, C0[1], zc + .58]], .04, 6, GOLD)
        m.tube("metal", [[C0[0] - .19, C0[1], zc + .22], [C0[0] + .19, C0[1], zc + .22]], .035, 5, GOLD)
    # ---- bell tower on the west front
    if lod < 2:
        twd = min(2.8, aw * .8)
        if aw <= 4.0:                      # small chapels: tower wide enough to hide the west gable
            twd = min(3.4, max(twd, aw + .5))
        clr_w = _clear(poly, W(-hu + .5, 0), -u)
        # the tower's west face stays inside the plot (the old formula pushed it out on tight plots)
        tu = min(-hu + 1.0, -hu + .5 - clr_w + .18 + twd / 2)
        th = min(max(.42 * h, 2.4), h + 6.2 - (ze - zg) - 2.3)
        th = min(th, h + max(6.5, .35 * h + 3.5) - 1.0 - twd * .99 - (ze - zg))   # cone + cross inside the height budget
        if th > 1.2:
            tring = [tuple(W(tu + dx * twd / 2, dy * twd / 2)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            m.prism("plaster", tring, zg, ze + th, top=False, color=WHITE)
            tring2 = [tuple(W(tu + dx * twd * .62, dy * twd * .62)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            m.prism("plaster", tring2, ze + th - .35, ze + th, top=False, color=trim)
            for i in range(4):
                w = Wall(tring[i], tring[(i + 1) % 4], zg, ze + th)
                if w.L < 1.5:
                    continue
                arch_win(m, w, w.L / 2 - .45, ze + th - zg - 1.85, .9, 1.65, lod, frame=trim)
                if ze - zg > 5.5:
                    arch_win(m, w, w.L / 2 - .35, 1.6, .7, 1.4, lod, frame=trim)
            tc = W(tu, 0); rs = twd * .66
            m.revolve("roof_metal", [(rs, 0), (rs * .55, rs * .85), (.03, rs * 1.5)],
                      (tc[0], tc[1], ze + th), sides=8, color=dome_c)
            zt2 = ze + th + rs * 1.5
            m.tube("metal", [[tc[0], tc[1], zt2], [tc[0], tc[1], zt2 + .7]], .04, 6, GOLD)
            m.tube("metal", [[tc[0] - .22, tc[1], zt2 + .42], [tc[0] + .22, tc[1], zt2 + .42]], .035, 5, GOLD)
        # ---- arched entrance: on the tower's west face when there is a tower, else the west wall
        w = Wall(tring[3], tring[0], zg, ze) if th > 1.2 else Wall(W(-hu, aw / 2), W(-hu, -aw / 2), zg, ze)
        if w.L > 2.2:
            cu, pv0 = w.L / 2, .75
            Rw = min(1.05, w.L / 2 - .5)
            dw = min(2.0, max(1.3, 2 * Rw - .2))
            m.panel("door", w, cu - dw / 2, pv0, dw, 2.3, .03, "#5a4632")
            gw2 = min(.7, dw / 2 - .25)
            m.panel("glass", w, cu - gw2 - .12, pv0 + 1.35, gw2, .85, .04, "#6d7d8a")
            m.panel("glass", w, cu + .12, pv0 + 1.35, gw2, .85, .04, "#6d7d8a")
            if lod == 0:
                vs = pv0 + 2.3
                aa = np.linspace(0, math.pi, 9)
                tri = []
                for i in range(8):
                    tri += [w.at(cu, vs, .03),
                            w.at(cu + (Rw + .05) * math.cos(aa[i]), vs + (Rw + .05) * math.sin(aa[i]), .03),
                            w.at(cu + (Rw + .05) * math.cos(aa[i + 1]), vs + (Rw + .05) * math.sin(aa[i + 1]), .03)]
                m.tri("stone", np.array(tri), None, trim)
                ab = np.linspace(0, math.pi, 13)
                for i in range(12):
                    m.quad("stone",
                           w.at(cu + Rw * math.cos(ab[i]), vs + Rw * math.sin(ab[i]), .04),
                           w.at(cu + (Rw + .24) * math.cos(ab[i]), vs + (Rw + .24) * math.sin(ab[i]), .04),
                           w.at(cu + (Rw + .24) * math.cos(ab[i + 1]), vs + (Rw + .24) * math.sin(ab[i + 1]), .04),
                           w.at(cu + Rw * math.cos(ab[i + 1]), vs + Rw * math.sin(ab[i + 1]), .04), trim)
                m.block("stone", w, cu - Rw - .24, pv0, .24, 2.3, .02, .1, trim)
                m.block("stone", w, cu + Rw, pv0, .24, 2.3, .02, .1, trim)
                st_clr = _clear(poly, w.p - w.n * .05, w.n)   # plot edge beyond the entrance wall
                dep = min(1.6, st_clr + .85)                  # steps may reach ~.85 m past the plot edge
                if dep > .5:
                    for kk in range(4):
                        n1 = dep - .34 * kk
                        if n1 < .15:
                            break
                        m.block("concrete", w, cu - 1.7 + .22 * kk, .12 + .158 * kk, 3.4 - .44 * kk, .158, 0, n1, "#aca89e")


# =====================================================================
CHURCH_KIND = ("church", "chapel", "temple", "cathedral", "basilica", "shrine")
CHURCH_WORD = ("храм", "църква", "собор", "капел", "молитвен", "параклис", "манастир")
OTHER_FAITH = ("jewish", "muslim", "buddhist", "hindu", "jain", "sikh")   # no dome and cross on them


def _is_church(b, kind, nm):
    """True for the Orthodox churches this module models. The building register calls
    parish churches kind "religious" (use 340) and most of them have no name at all,
    so the religion tag decides when it is there; Jewish and Muslim houses of worship
    and funeral halls keep the generic block."""
    if kind in CHURCH_KIND or any(t in nm for t in CHURCH_WORD):
        return True
    if kind in ("mosque", "synagogue"):
        return False
    tags = b.tags or {}
    am = (tags.get("amenity") or "").lower()
    if am == "funeral_hall":
        return False
    rel = (tags.get("religion") or "").lower()
    if rel in OTHER_FAITH:
        return False
    return kind == "religious" or am == "place_of_worship" or bool(rel)


def build(b, m, lod, r, P):
    kind = (b.kind or "public").lower()
    nm = (b.name or "").lower()
    if _is_church(b, kind, nm):
        return church(b, m, lod, r, P)
    party = {e["i"]: e["party"] > .5 for e in b.edges} if not b.parts else {}
    ent = {}
    if not b.parts:
        for en in b.entrances or []:
            ent.setdefault(en["edge"], en.get("at"))
        if not ent:
            me = b.main_edge()
            if me is not None:
                ent[me["i"]] = None
        else:
            def _street(e, named=True):
                rd = (e.get("road") or "").lower()
                return (bool(rd) and e.get("road_dist", 99) < 26 and e.get("party", 0) < .5
                        and (rd != "service" if named else True))
            if not any(0 <= ei < len(b.edges) and _street(b.edges[ei]) for ei in ent):
                cand = [e for e in b.edges if _street(e)] or [e for e in b.edges if _street(e, False)]
                if cand:                       # mapped entrance faces the yard: give the street one too
                    ent.setdefault(max(cand, key=lambda e: e["len"])["i"], None)
    for (ring, holes, zg, z1, levels, roof) in masses(b, P):
        if lod == 2 and len(ring) > 8:              # far away: decimate outlines to stay in the tri budget
            ring = list(Polygon(ring).simplify(.6).exterior.coords)[:-1]
        block(b, m, ring, holes, zg, z1, levels, roof, lod, r, P, party, ent, not b.parts)