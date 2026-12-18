"""ДКЦ 20 (polyclinic 20), Красно село — Ген. Стефан Тошев 15-17.

A 6-storey institutional polyclinic block (socialist-era plan: irregular outline
on a 45 deg grid with three inner courtyards), eaves 17.8 m, flat roof.
Visible parts: sun-faded warm-grey plaster above a clinker-toned ground floor;
regular window grid (bays ~3.2 m, mixed white/brown frames, some blinds);
pharmacies / books / optician / laboratory shopfronts on the street fronts;
main portal on the Царица Елеонора side with canopy, steps, a white board with
block letters "ДКЦ 20" and a red cross; side doors elsewhere; cornice band at
the eaves; parapet over the flat roof with vents and a stair box.

Params: wall_color, wall_color2, accent, roof_color.
"""
import math
import numpy as np
from ks import Wall, rng
from parts.windows import facade
from parts.shops import shopfront
from parts.clutter import ac_unit, downpipe

# ---- colours (muted, sun-faded) ----
PLASTER = "#d2ccbf"          # faded warm grey plaster, floors 2-6
GROUND = "#9a9082"           # ground floor: stone / clinker-toned plaster
TRIM = "#e6e1d4"             # cornice, portal surround, sign board
PLINTH = "#847b6d"
ROOF = "#8b8a86"
COP = "#b9b5ac"              # parapet concrete
GLASS = "#5c6a76"
DOOR = "#4e4234"
RED = "#b3352b"
WHITE = "#eceae2"
BLUE = "#1f3f66"
FRAME_MIX = ("white", "white", "brown", "dark")

GROUND_H = 4.2               # visible height of the ground floor (taller: portal + name board)
N_UP = 5                     # floors above the ground floor


def _area(ring):
    return sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
               for i in range(len(ring))) / 2


def _walls(ring, holes, z0, z1):
    """(edge index, Wall) for every outline wall and every courtyard wall."""
    out = []
    for i in range(len(ring)):
        out.append((i, Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)))
    for h in holes or []:
        h = [tuple(p[:2]) for p in h]
        if _area(h) > 0:
            h = h[::-1]
        for i in range(len(h)):
            out.append((None, Wall(h[i], h[(i + 1) % len(h)], z0, z1)))
    return out


# ---------------------------------------------------------------- block letters
# glyphs on a 5 x 7 unit grid, stroke 1; each stroke a quad that never overlaps
# another (so no coplanar flicker). y=0 is the baseline, the Ц tail hangs to -1.
GLYPHS = {
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "Ц": [(0, 0, 1, 7), (1, 6, 4, 7), (4, -1, 5, 7)],
    "2": [(0, 6, 5, 7), (4, 4, 5, 6), (0, 3, 5, 4), (0, 1, 1, 3), (0, 0, 5, 1)],
    "0": [(0, 6, 5, 7), (0, 1, 1, 6), (4, 1, 5, 6), (0, 0, 5, 1)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat"):
    """Block Cyrillic letters on a wall: u,v = lower-left of the text box."""
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                m.tri(mat, np.array([w.at(a, b, n) for a, b in q + q[:1]]), None, color)
        u += ADV * s


def red_cross(m, w, u, v, s=1.0, n=0.05):
    m.panel("flat", w, u - s / 2, v - s / 2, s, s, n, WHITE)
    m.block("flat", w, u - .11 * s, v - .32 * s, .22 * s, .64 * s, n, n + .06, RED)
    m.block("flat", w, u - .32 * s, v - .11 * s, .64 * s, .22 * s, n, n + .06, RED)


def main_portal(m, wl, wu, u, vb, lod, r, P):
    """Wide main entrance: stone surround, double door, canopy, steps.
    vb = wall-local v of the floor level; the name board goes on the upper wall."""
    if lod == 2:
        return
    pc = P.get("accent") or TRIM
    if lod == 1:
        m.panel("door", wl, u - 1.0, vb, 2.0, 2.4, .03, DOOR)
        m.block("concrete", wl, u - 1.8, vb + 2.9, 3.6, .16, 0, 1.7, COP)
        m.panel("flat", wl, u - 2.4, vb + 3.4, 4.8, .75, .02, pc)
        return
    m.block("stone", wl, u - 1.75, vb, .35, 3.35, 0, .16, pc)
    m.block("stone", wl, u + 1.40, vb, .35, 3.35, 0, .16, pc)
    m.block("stone", wl, u - 1.75, vb + 3.05, 3.5, .30, 0, .16, pc)
    m.panel("door", wl, u - 1.15, vb, 2.3, 2.6, .05, DOOR)
    m.panel("glass", wl, u - 1.0, vb + 1.5, .9, 1.0, .06, GLASS)
    m.panel("glass", wl, u + .1, vb + 1.5, .9, 1.0, .06, GLASS)
    m.block("concrete", wl, u - 2.1, vb + 3.35, 4.2, .18, 0, 2.0, "#b5b1a8")      # canopy
    m.block("metal", wl, u - 2.1, vb + 3.5, 4.2, .06, 1.9, 2.06, "#8f8c85")
    for k in range(4):                                                            # steps down
        m.block("concrete", wl, u - 2.0 + .28 * k, vb - .17 * (k + 1), 4.0 - .56 * k, .17,
                0, 1.8 - .3 * k, "#aca89e")
    # name board with block letters + red cross beside the portal
    m.block("flat", wl, u - 2.6, vb + 3.5, 5.2, .8, 0, .1, pc)
    block_text(m, wl, u - 2.35, vb + 3.66, "ДКЦ 20", .46, BLUE, .11)
    red_cross(m, wl, u + 3.2, vb + 1.9, 1.0, .05)


def side_door(m, w, u, vb, lod, r):
    if lod == 2:
        return
    if lod == 1:
        m.panel("door", w, u - .6, vb, 1.2, 2.2, .03, DOOR)
        return
    m.block("stone", w, u - .85, vb, .22, 2.5, 0, .1, TRIM)
    m.block("stone", w, u + .63, vb, .22, 2.5, 0, .1, TRIM)
    m.block("stone", w, u - .85, vb + 2.28, 1.7, .22, 0, .1, TRIM)
    m.panel("door", w, u - .62, vb, 1.24, 2.26, .05, DOOR)
    m.block("concrete", w, u - 1.0, vb + 2.5, 2.0, .14, 0, 1.2, "#b5b1a8")
    for k in range(3):
        m.block("concrete", w, u - .95 + .26 * k, vb - .16 * (k + 1), 1.9 - .52 * k, .16,
                0, 1.6 - .3 * k, "#aca89e")


# ---------------------------------------------------------------- ground floor
def ground_floor(m, w, wu, ei, gw, lod, r, P, pois, ents):
    """clinker-toned base wall with shopfronts and doors; gw = wall-local v of floor level."""
    col = P.get("wall_color2") or GROUND
    if lod == 2:
        m.wall("flat", w, color=col)
        return
    zones = []                                                     # (u0, u1, key) sorted
    for e in ents:
        zones.append([e["at"] - 1.3, e["at"] + 1.3, "ent", e])
    for p in pois:
        if p.get("level") in (None, "0", 0) and p["kind"] in (
                "amenity=pharmacy", "shop=books", "shop=optician", "amenity=clinic", "shop=chemist"):
            zones.append([p["at"] - 3.2, p["at"] + 3.2, p["kind"], p])
    zones.sort(key=lambda z: z[0])
    keep = []
    for z in zones:
        if z[0] < .3 or z[1] > w.L - .3:
            continue
        if keep and z[0] < keep[-1][1] + .4:
            continue
        keep.append(z)
    m.wall("plaster", w, [], color=col)
    for u0, u1, k, p in keep:
        if k == "ent":
            continue
        shopfront(m, w, u0, u1, gw, 3.2, lod, r, name=p.get("name"), kind=k)
    for u0, u1, k, e in keep:
        if k != "ent":
            continue
        u = e["at"]
        if e.get("kind") == "main":
            main_portal(m, w, wu, u, gw, lod, r, P)
        else:
            side_door(m, w, u, gw, lod, r)


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    # ДКЦ 20 is a 6-storey block; the cadastre undercounts it at 3 floors,
    # so never let the data shrink the design height (landmarks are exempt
    # from the eaves check).
    z1 = max(b.z1, zg + GROUND_H + N_UP * 2.7)
    H = z1 - zg
    st = (H - GROUND_H) / N_UP
    color = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    gw = zg - z0                                                    # wall-local v of the floor level
    party = {e["i"]: e["party"] > .5 for e in b.edges}
    pois = [p for p in (b.pois or []) if p.get("edge") is not None]
    ents = {}
    for e in (b.entrances or []):
        ents.setdefault(e["edge"], []).append(e)

    for ei, w in _walls(b.ring, b.holes, z0, z1):
        if w.L < .05:
            continue
        wl = Wall(w.p, w.q, z0, zg + GROUND_H)                      # socle + ground floor
        wu = Wall(w.p, w.q, zg + GROUND_H, z1)                      # floors 2-6
        if party.get(ei):
            m.wall("plaster", wu, color=color)
            continue
        ground_floor(m, wl, wu, ei, gw, lod, r, P,
                     [p_ for p_ in pois if p_["edge"] == ei], ents.get(ei, []))
        if lod == 2:
            m.wall("flat", wu, color=color)
            continue
        if w.L < 1.2:
            m.wall("plaster", wu, color=color)
            continue
        n_bay = max(1, round(w.L / 3.2))
        facade(m, wu, lod, r, "plaster", color, N_UP, n_bay, st, 0,
               ww=min(1.6, w.L / n_bay - .7), wh=min(1.75, st - 1.15), sillh=.9,
               style=FRAME_MIX[r.randrange(len(FRAME_MIX))])
        if lod == 0:
            m.block("plaster", wu, 0, 0, w.L, .25, 0, .09, TRIM)     # string course
            m.block("plaster", wu, 0, wu.H - .40, w.L, .32, 0, .09, TRIM)   # cornice
            for f in range(N_UP):
                for k in range(n_bay):
                    if r.random() < .10:
                        ac_unit(m, wu, (k + .5) * w.L / n_bay - .3, f * st + .35, r)
            if w.L > 12 and r.random() < .8:
                downpipe(m, wu, .35, 0, wu.H)

    # ---- flat roof with parapet over the outline and over the courtyards
    m.polygon("flat" if lod == 2 else "roof_bitumen", b.ring, z1, b.holes or (), rc)
    if lod == 2:
        return
    m.prism("concrete", b.ring, z1, z1 + .6, [list(h) for h in b.holes or []], top=False, color=COP)
    if lod == 0:
        from shapely.geometry import Polygon
        Pp = Polygon(b.ring, b.holes or [])
        p = Pp.representative_point()
        m.box("plaster", (p.x, p.y, z1 + 1.3), (4.2, 3.2, 2.6), 0, "#b5b1a8")
        for k in range(4):
            x = p.x + math.cos(k * 1.7 + .6) * Pp.length * .12
            y = p.y + math.sin(k * 1.7 + .6) * Pp.length * .07
            if Pp.contains(Polygon([(x - .5, y - .5), (x + .5, y - .5), (x + .5, y + .5), (x - .5, y + .5)])):
                m.box("metal_dark", (x, y, z1 + .45), (.8, .8, .9), 0, "#8f8c85")