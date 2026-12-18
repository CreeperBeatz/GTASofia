"""Cell c-6_09 — Gorna banya East, Sofia.

The cell is half finished city and half construction site: a 6-storey modern block
and a retail box on Kiril Gospodinov, a 19-storey tower on the east edge, a V-shaped
10-storey slab, a 4-storey brick block and one old house, and to the north a bare
gravel yard with six concrete frames under construction, a dirt track and a pile of
building material. What this file adds on top of the archetypes and the ground:

  * worn desire-lines (soil) where people actually cut corners: footway -> site track,
    footway -> playground, footway -> the modern block's door, footway -> the house yard
  * gravel work pads around the frames under construction (buffer of the footprint
    clipped to the bare surface, so nothing lands on a road or in a building)
  * a material yard at the track head: concrete pipe stack, block pallets, sand heap,
    a site-office container standing on the grass west of the track
  * the old house's south yard: low wire fence with a gate gap, a clothes line and
    two tyre planters
  * props: benches under the footway trees and along the main desire-line, bins at the
    playground gate and by the footway, two dumpsters off the service road

Everything is placed from surfaces() and D.points, never hard-coded over a road.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- heights (m)
WORN_GREEN_DZ = .095        # worn soil over grass/wood/yard (those sit at .06)
WORN_PLAY_DZ = .105         # ... and over the playground sand (patches at .085)
WORN_BARE_DZ = .075         # ... and over the bare yard (soil patches at .045)
PAD_DZ = .07                # gravel work pad over bare ground

CONT_LEN, CONT_WID, CONT_HT = 6.0, 2.44, 2.59      # site-office container
CONT_ROT = 102.0            # parallel to the dirt track
PIPE_R, PIPE_LEN = .38, 2.4                       # concrete sewer pipes
PIPE_ROWS = (3, 2, 1)
SAND_R, SAND_H = 2.2, 1.05                        # sand heap
FENCE_POST_SPACING = 2.6
FENCE_WIRE_H = (.35, .70, 1.05)
FENCE_SAG = .05
LINE_POST_H = 1.30                                # clothes line posts
TYRE_R, TYRE_IR, TYRE_H = .50, .30, .26           # tyre planters

# worn desire-lines: (points, width m). Start ends sit on the footway, ends at a door,
# the playground gate or the track head.
WORN_PATHS = (
    ((-2912.0, 269.0), (-2896.0, 286.0), (-2882.0, 306.0), (-2872.0, 322.0), (-2867.0, 334.0)),  # footway -> track head, 1.2 m
    ((-2848.0, 248.0), (-2843.0, 264.0), (-2838.0, 279.0), (-2836.5, 283.0)),                     # footway -> playground gate
    ((-2861.0, 246.0), (-2860.0, 236.0), (-2859.5, 226.0)),                                       # footway -> modern block door
    ((-2977.0, 257.0), (-2985.0, 268.0), (-2990.5, 276.5), (-2993.0, 281.0)),                     # footway -> house yard, through the gate
)
WORN_WIDTH = (1.2, 1.0, .8, 1.0)

CONSTRUCTION = ("w1214583436", "w1019547807", "w1214583437",
                "w1214583440", "w1214583439", "w1316914344")

# material yard at the track head
PIPES_AT = (-2873.5, 346.0)
PALLETS_AT = (-2870.8, 342.5)      # west of the track lane, east nothing: free strip
SAND_AT = (-2874.0, 336.0)
CONT_AT = (-2874.5, 348.0)

# the old house's south yard: fence runs west side then south side, gate gap in the middle
FENCE_LINES = (((-2997.6, 277.2), (-2997.3, 283.6)), ((-2997.6, 277.2), (-2992.6, 276.6)),
               ((-2990.2, 276.9), (-2985.6, 278.4)))
CLOTHES_AT = ((-2994.0, 277.6), (-2989.6, 278.4))
TYRES_AT = ((-2995.8, 280.2), (-2988.0, 280.8))

CLOTH_COLORS = ("#a34f43", "#4f6d84", "#cfc8b8")
WORN_TINTS = ("#b0a08c", "#c2b49e", "#9c8f7c", "#b8ac97")   # dusty dirt tones over the soil tex

# ---------------------------------------------------------------- helpers (self-contained)
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "cycleway": .13,
       "grass": .06, "wood": .06, "yard": .06, "playground": .06, "pitch": .06,
       "flowerbed": .06, "bare": .05}


def _cls(S, x, y):
    for k in ("pavement", "path_paved", "path_unpaved", "playground", "grass", "wood",
              "yard", "pitch", "flowerbed", "carriageway", "bare"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return k
    return "bare"


def _z(S, x, y):
    return ground(x, y) + _DZ.get(_cls(S, x, y), .06)


def _circle(cx, cy, r, n=16):
    """Ring of (x, y) points, counter-clockwise — usable as prism ring or via Polygon()."""
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def _worn_shapes(S, pts_list, widths, r):
    """Worn soil polygons: green parts (over grass/wood/yard) and bare parts, cut off
    every paved or asphalted surface so nothing drapes over a road."""
    green = unary_union([g for k in ("grass", "wood", "yard")
                         for g in [S.get(k)] if g is not None and not g.is_empty])
    play_g = S.get("playground")
    # cut only asphalt and footprints: over pavement the worn soil sits 3.5 cm below the
    # paving surface and hides until the line leaves the pad (no flicker, no gaps)
    cut = unary_union([g for k in ("carriageway", "building")
                       for g in [S.get(k)] if g is not None and not g.is_empty])
    bare_g = S.get("bare")
    out = []                                                # (polygon, dz) per worn segment
    acc = None                                              # already-worn ground: no two drapes overlap
    for pts, w0 in zip(pts_list, widths):
        jit = []                                            # wander: no desire-line is a ruler line
        for i, p in enumerate(pts):
            if i == 0 or i == len(pts) - 1:
                jit.append(p); continue
            ax, ay = pts[i - 1]; bx, by = pts[i + 1]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1.
            o = r.uniform(-1.2, 1.2)
            jit.append((p[0] - dy / L * o, p[1] + dx / L * o))
        pts = jit
        for i in range(len(pts) - 1):
            seg = LineString(pts[i:i + 2]).buffer(w0 * r.uniform(.75, 1.25) / 2, cap_style=1)
            poly = seg.difference(acc) if acc is not None else seg
            acc = seg if acc is None else acc.union(seg)
            poly = poly.difference(cut)
            for key, dz in ((green, WORN_GREEN_DZ), (play_g, WORN_PLAY_DZ), (bare_g, WORN_BARE_DZ)):
                if key is None:
                    continue
                q = poly.intersection(key)
                for p in getattr(q, "geoms", [q]):
                    if p.geom_type == "Polygon" and p.area > .05:
                        out.append((p, dz))
    return out


def _pads(S, cell):
    """Gravel work pads: footprint buffer clipped to the bare surface."""
    bare_g = S.get("bare")
    if bare_g is None:
        return None
    out = []
    for b in D.buildings:
        if b.id in CONSTRUCTION and b.cell == cell:
            p = Polygon(b.ring).buffer(4.0).intersection(bare_g)
            for q in getattr(p, "geoms", [p]):
                if q.geom_type == "Polygon" and q.area > 1:
                    out.append(q)
    return unary_union(out) if out else None


def _wire(m, a, b, za, zb, sag, r=.012, mat="metal"):
    """One sagging wire between two points."""
    n = 4
    pts = [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n,
            za + (zb - za) * t / n - sag * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube(mat, pts, r, sides=4, caps=False)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    S = surfaces(cell)
    r = rng(cell, "cell")
    step = 2 if lod == 0 else 8

    # ---- worn desire-lines
    for shape, dz in _worn_shapes(S, WORN_PATHS, WORN_WIDTH, r):
        m.drape("soil", shape, dz, step, r.choice(WORN_TINTS))   # mottled: no two segments one tone

    # ---- gravel work pads around the frames
    pads = _pads(S, cell)
    if pads is not None:
        m.drape("gravel", pads, PAD_DZ, step, "#d8d4cc")

    if lod == 1:
        return

    # ---- material yard at the track head --------------------------------
    gz = ground(*PIPES_AT) + .06
    ca, sa = math.cos(math.radians(CONT_ROT)), math.sin(math.radians(CONT_ROT))
    px, py = PIPES_AT
    for row, n in enumerate(PIPE_ROWS):                       # pyramid 3+2+1, axes along the track
        for i in range(n):
            u = (i - (n - 1) / 2) * (2 * PIPE_R + .04)
            v = row * (PIPE_R * 1.7)
            x0, y0 = px + u * -sa + v * ca, py + u * ca + v * sa
            x1, y1 = x0 - ca * PIPE_LEN / 2, y0 - sa * PIPE_LEN / 2
            x2, y2 = x0 + ca * PIPE_LEN / 2, y0 + sa * PIPE_LEN / 2
            z0 = gz + PIPE_R + row * PIPE_R * 1.73
            m.tube("concrete", [(x1, y1, z0), (x2, y2, z0)], PIPE_R, sides=10, color="#b3aea6")

    # block pallets: three stacked, slightly askew
    r2 = rng(cell, "pallets")
    px, py = PALLETS_AT
    pz = ground(px, py) + .05
    for k in range(3):
        rot = r2.uniform(-9, 9)
        dx, dy = r2.uniform(-.06, .06), r2.uniform(-.06, .06)
        z = pz + k * .14
        m.box("wood", (px + dx, py + dy, z + .025), (1.2, .8, .05), rot, color="#9c8261")
        for s in (-.28, 0., .28):
            m.box("wood", (px + dx + s * math.cos(math.radians(rot)), py + dy + s * math.sin(math.radians(rot)), z + .09),
                  (1.2, .12, .04), rot, color="#9c8261")

    # sand heap
    sx, sy = SAND_AT
    m.revolve("sand", [(0., SAND_H), (.55 * SAND_R, SAND_H * .62), (SAND_R * .78, SAND_H * .22),
                       (SAND_R, 0.)], (sx, sy, ground(sx, sy) + .05), sides=14)

    # site-office container on the grass west of the track
    cx, cy = CONT_AT
    cz = ground(cx, cy) + .08
    m.box("metal", (cx, cy, cz + CONT_HT / 2), (CONT_LEN, CONT_WID, CONT_HT), CONT_ROT, color="#5b6a72")
    m.box("metal", (cx, cy, cz + CONT_HT + .03), (CONT_LEN + .1, CONT_WID + .1, .06), CONT_ROT, color="#4e5a61")
    for u in (-CONT_LEN / 2 + .1, 0., CONT_LEN / 2 - .1):   # corner posts, reads as a real office box
        m.box("metal_dark", (cx + u * ca, cy + u * sa, cz + CONT_HT / 2), (.12, CONT_WID + .04, CONT_HT),
              CONT_ROT, color="#49555c")
    # door + window on the south gable: the end you walk in from at the track head
    gx, gy = -ca, -sa
    m.box("door", (cx + gx * (CONT_LEN / 2 + .02), cy + gy * (CONT_LEN / 2 + .02), cz + 1.0),
          (.04, .86, 1.9), CONT_ROT, color="#5d6a70")
    m.box("glass", (cx + gx * (CONT_LEN / 2 + .02) - sa * .8, cy + gy * (CONT_LEN / 2 + .02) + ca * .8, cz + 1.75),
          (.04, 1.2, .6), CONT_ROT, color="#8fa3ad")

    # ---- the old house's south yard ------------------------------------
    r3 = rng(cell, "yard")
    posts = []
    for a, bb in FENCE_LINES:
        L = LineString([a, bb])
        n = max(1, round(L.length / FENCE_POST_SPACING))
        chain = [L.interpolate(t / n) for t in range(n + 1)]
        posts.append(chain)
        for p in chain:
            m.tube("metal_dark", [(p.x, p.y, ground(p.x, p.y) + .06),
                                  (p.x, p.y, ground(p.x, p.y) + 1.15)], .035, sides=6, color="#4a4a48")
        for h in FENCE_WIRE_H:                                # wires skip the gate gap: chains are already split
            for i in range(len(chain) - 1):
                a2, b2 = chain[i], chain[i + 1]
                za, zb = ground(a2.x, a2.y) + h, ground(b2.x, b2.y) + h
                _wire(m, (a2.x, a2.y), (b2.x, b2.y), za, zb, FENCE_SAG)
    # clothes line: two posts, one sagging wire, three pieces of washing
    (ax, ay), (bx, by) = CLOTHES_AT
    za, zb = ground(ax, ay) + .06, ground(bx, by) + .06
    for (x, y, z) in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + LINE_POST_H)], .04, sides=6, color="#4a4a48")
    _wire(m, (ax, ay), (bx, by), za + LINE_POST_H, zb + LINE_POST_H, .12, r=.008)
    for i, c in enumerate(CLOTH_COLORS):
        t = .3 + i * .22
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        z = za + (zb - za) * t + LINE_POST_H - .12 * math.sin(math.pi * t) - .27
        m.box("fabric", (x, y, z), (.42, .03, .54), r3.uniform(0, 180), color=c)
    # tyre planters with soil inside
    for (x, y) in TYRES_AT:
        z = ground(x, y) + .06
        m.prism("rubber", _circle(x, y, TYRE_R), z, z + TYRE_H, holes=[_circle(x, y, TYRE_IR, 12)],
                top=True, color="#3a3a38")
        m.drape("soil", Polygon(_circle(x, y, TYRE_IR, 10)), z + .16, 1, "#8a7460")


# ---------------------------------------------------------------- props
def place(cell):
    S = surfaces(cell)
    r = rng(cell, "props")
    items = (
        # bench, x, y, rot — under a footway tree / at the playground gate / on the desire-lines
        ("furniture/bench_iron", -2895.0, 259.6, 40.),
        ("furniture/bench", -2830.0, 283.2, 70.),
        ("furniture/bench_iron", -2984.5, 268.6, 200.),
        ("furniture/bench", -2894.1, 291.2, 325.),
        # bins: by the footway bench, at the playground gate, by the footway, by the yard fence
        ("furniture/bin_steel", -2896.3, 260.2, 0.),
        ("furniture/bin_stone", -2835.5, 284.0, 0.),
        ("furniture/bin_steel", -2848.2, 247.0, 0.),
        ("furniture/bin_stone", -2973.5, 259.0, 0.),
        # two dumpsters off the service road, aligned with it
        ("furniture/container", -2851.6, 306.2, 100.),
        ("furniture/container", -2853.9, 307.4, 100.),
    )
    for name, x, y, rot in items:
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None:
                continue
            x, y = q
        if R.prop_blocks_lane(name, x, y, rot, 1.0):
            continue
        yield name, x, y, _z(S, x, y), rot + r.uniform(-3, 3), 1.0