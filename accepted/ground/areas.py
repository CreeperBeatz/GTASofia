"""Parks, pitches, car parks, flowerbeds and the canalised Vladayska.

Takes over the ground classes: grass, wood, flowerbed, pitch, playground,
parking, water. Everything is laid with m.drape on the terrain grid except
the river, which gets its own sloped banks, water plane and parapet.
"""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

import ground.terrain as T
T.DONE |= {"grass", "wood", "flowerbed", "pitch", "playground", "parking", "water"}

# ---- heights above the terrain (metres)
GRASS_DZ, WOOD_DZ, SOIL_DZ, PLAY_DZ = .06, .06, .06, .06
PARK_DZ, COURT_DZ = 0.0, .02
TRACK_DZ = .04
LINE_UP = .03                     # pitch/court lines stand this far above their surface
PARK_LINE = .04                   # car park bay lines (above the resurfaced patches)
KERB_H = .18                      # low kerb around flowerbeds and playgrounds
PARAPET_H = .5                    # low wall along the top of the canal banks
BANK_W = 2.6                      # width of the sloped stone/concrete bank
RIVER_DROP = .35                  # water plane this far below the fitted bank level

WATER_TINTS = ["#48708c", "#426a86", "#4d7688", "#46708a", "#406a84"]
STONE, STONE_WET = "#b1aca3", "#a29d94"
BED = "#6f6a5e"                        # dark wet bed under the water plane
MARK = "#e3e1da"
TURF_TINTS = ("#56713f", "#4a6136", "#526c3a")   # artificial turf: muted olive, was #3f7d3a which
TURF_DARK = "#4a6136"                            # drapes as saturated green paint; per-pitch choice
CLAY, COURT_BLUE = "#8e4a37", "#4e7a86"
COURT_GREEN = "#6e8272"               # sun-faded grey-green: #4f6b56 rendered near-black in shade
COURT_BORDER = "#93a294"              # thin lighter band inside a court edge, so it reads vs grass
TRACK_RED = "#9c4a38"
DRY = "#c4dddf"                        # worn-grass tints: the drape color multiplies the straw
DRY_HALO = "#b7d2cc"                   # texture, pulling it to a dusty olive that stays close
# The grass texture is the most saturated surface in the scene (mean #6a7543, spread 50/117):
# a lawn draped plain reads as green felt over the plots. This cool tint can only darken, and it
# darkens G hardest so the yellow-green cast collapses into a dusty olive-grey (#5e6042-ish).
GRASS_TINT = "#e3d2f2"
# Coarse-scale lawn structure: big straw/dry blobs in these muted tints (grass_dry texture
# underneath), so a 20-40 m yard has olive / straw / faded patches instead of one sheet.
MOTTLE = ("#bfd8dc", "#d6cec2", "#cadfe8")
SOIL_COOL = "#a0b8cc"                  # wood-floor bare earth: cool grey tints, the soil texture
                                       # is russet underneath (same family as terrain's soil tints)
# Cool pale tints for woodchip/sand beds and the wood floor: the leaves_ground texture is
# rusty (mean #916e39) and sand is a warm tan (#b49973); a vertex tint can only darken, so
# these cool greys pull both toward a dusty grey-brown (~#a08a6c) instead of terracotta.
WOOD_TINT = "#b4c0ca"
UNDERGROWTH = "#9aa08c"; LITTER = "#7f97ab"      # wood floor: shaded grass, patches of dusty brown litter
SAND_TINTS = ("#e4e7e6", "#dae0df", "#d1d8d7")    # pale playground-sand variation
WOODCHIP_TINT = "#dde0e0"
PARK_PATCH = "#dfe2e6"                 # resurfaced strips inside a car park: a cool grey at nearly
                                       # the base asphalt's brightness (#5e5f62 multiplied the dark
                                       # asphalt texture to near-black and read as holes cut in it)
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def parts(g):
    if g is None or g.is_empty: return []
    return [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g])
            if p.geom_type == "Polygon" and p.area > .5]


def blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    """Soft noisy ellipse polygon."""
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def inside_cell(cell, x, y, margin=.02):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin


def clamp_cell(cell, p):
    """Pull a point back inside the cell box (bank edges meet the neighbour's the same way)."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]; m = .02
    return (min(max(p[0], x0 + m), x1 - m), min(max(p[1], y0 + m), y1 - m))


def draw_line(m, mat, wp, w, z, color, cb):
    """White ground line along world polyline wp, clipped to the cell box (pitches straddle cell edges)."""
    ln = LineString(wp).intersection(cb)
    if ln.is_empty: return
    for q in (ln.geoms if ln.geom_type.startswith("Multi") else [ln]):
        if q.geom_type == "LineString" and q.length > .12:
            m.ribbon(mat, list(q.coords), w, z, color)


def fits(cell, pts, m2=.25):
    """True when every point lies inside the cell box with a margin."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return all(x0 + m2 <= p[0] <= x1 - m2 and y0 + m2 <= p[1] <= y1 - m2 for p in pts)


def dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad (visible from both sides): A, B, C, D counter-clockwise from one side."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def circle(cx, cy, r, n=22):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


# ============================ grass and wood ============================

def build_grass(cell, m, lod, g, r):
    g = g.intersection(cell_box(cell))
    if g.is_empty: return
    m.drape("grass", g, GRASS_DZ, 8 if g.area > 300 else 4, GRASS_TINT)
    if lod: return
    # Coarse-scale structure first: a yard wider than a few tens of metres gets 2-6 large
    # straw/dry blobs in muted tints, so its middle has olive/straw/faded patches at 10-30 m
    # instead of one uniform sheet (street agents: the big middles stayed felt-uniform).
    mr0 = g.minimum_rotated_rectangle
    c0 = list(mr0.exterior.coords)
    if len(c0) >= 5 and mr0.area > 1e-6:          # a hairline sliver has a degenerate rectangle
        v = c0[:4]
        e = [math.dist(v[i], v[(i + 1) % 4]) for i in range(4)]
        k = max(range(4), key=lambda i: e[i])
        p0, p1, p2 = v[k], v[(k + 1) % 4], v[(k + 2) % 4]
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        L = e[k]; Wd = math.dist(p1, p2)
    else:
        x0, y0, x1, y1 = g.bounds
        ang = 0.0 if x1 - x0 >= y1 - y0 else math.pi / 2
        L, Wd = max(x1 - x0, y1 - y0), max(1e-3, min(x1 - x0, y1 - y0))
    c = g.representative_point()
    if g.area > 600:
        for k in range(max(2, min(6, int(g.area / 1500) + 2))):
            r0 = max(3.0, L * r.uniform(.16, .32))
            sq = min(.9, max(.3, Wd / L * r.uniform(1.2, 2.0)))
            cx = c.x + r.uniform(-.40, .40) * L * math.cos(ang)
            cy = c.y + r.uniform(-.40, .40) * L * math.sin(ang)
            p = blob(cx, cy, r0, r, wob=.6, sq=sq, ang=ang).intersection(g)
            if p.area < 40: continue
            m.drape("grass_dry", p, GRASS_DZ + .012, 8, r.choice(MOTTLE))
    # Worn patches, never orange discs: the ellipse runs along the long axis of the host
    # shape, so inside a grass strip its border is a wavy curve instead of a wedge cut by
    # a straight kerb, and two tints (faded halo, drier core) soften the jump to grass.
    for k in range(max(1, min(3, int(g.area / 1400) + 1))):
        r0 = max(2.0, L * r.uniform(.20, .34))
        sq = min(.9, max(.28, Wd / L * r.uniform(1.3, 1.9)))
        cx = c.x + r.uniform(-.3, .3) * L * math.cos(ang); cy = c.y + r.uniform(-.3, .3) * L * math.sin(ang)
        core = blob(cx, cy, r0, r, wob=.55, sq=sq, ang=ang).intersection(g)
        if core.area < 15: continue
        halo = blob(cx, cy, r0 * 1.6, r, wob=.6, sq=sq, ang=ang).intersection(g)
        if halo.area > core.area + 20:
            m.drape("grass_dry", halo.difference(core), .09, 8, DRY_HALO)
            m.drape("grass_dry", core, .115, 8, DRY)
        else:
            m.drape("grass_dry", core, .10, 8, DRY)


def build_wood(cell, m, lod, g, r):
    g = g.intersection(cell_box(cell))
    if g.is_empty: return
    # Shaded undergrowth (dull, dark green) everywhere, leaf litter only in soft patches:
    # a full litter floor turned every wood in the city orange.
    m.drape("grass", g, WOOD_DZ, 8 if g.area > 300 else 4, UNDERGROWTH)
    if lod: return
    x0, y0, x1, y1 = g.bounds; n = min(45, int(g.area / 170) + 1)
    L = []
    for _ in range(n * 2):
        if len(L) >= n: break
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if g.contains(Point(x, y)): L.append(blob(x, y, r.uniform(2.5, 6.5), r, wob=.7, sq=r.uniform(.5, .95), ang=r.uniform(0, 3.14)))
    if L:
        lit = shapely.make_valid(shapely.union_all([shapely.make_valid(q) for q in L]), method="structure").intersection(g)
        if lit.area > 4: m.drape("leaves_ground", lit, WOOD_DZ + .02, 8, LITTER)
    # Variation only: worn patches of dry grass and bare soil where the litter thins out
    for k in range(max(2, min(4, int(g.area / 900)))):
        c = g.representative_point()
        p = blob(c.x + r.uniform(-20, 20), c.y + r.uniform(-20, 20), r.uniform(4, 9), r,
                 wob=.8, sq=r.uniform(.5, .9), ang=r.uniform(0, 3.14))
        p = p.intersection(g)
        if p.area < 15: continue
        if k % 2: m.drape("grass_dry", p, .10, 8, DRY_HALO)
        else: m.drape("soil", p, .10, 8, SOIL_COOL)   # cool tint: plain soil texture is russet and
                                                     # drapes as the terracotta ribbons agents saw


# ============================ flowerbeds ============================

def clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def build_flowerbed(cell, m, lod, g, r):
    g = g.intersection(cell_box(cell))
    if g.is_empty: return
    m.drape("soil", g, SOIL_DZ, 4)
    if lod: return
    ring = list(g.exterior.coords)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .0, caps=False)
    inner = g.buffer(-.2)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(6, min(40, int(g.area / 5)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)): break
        else: continue
        clump(m, cx, cy, ground(cx, cy) + SOIL_DZ, r.uniform(.5, .9), r.uniform(.22, .4), r.choice(FLOWERS))


# ============================ playgrounds ============================

PLAY_MAT = {"rubber": ("rubber", "#8a4a3a"), "tartan": ("rubber", "#8a4a3a"), "asphalt": ("asphalt", None),
            "concrete": ("concrete", "#a6a5a1"), "grass": ("grass", None), "woodchips": ("sand", WOODCHIP_TINT),
            "sand": ("sand", SAND_TINTS[0]), "rubber_tiles": ("rubber", "#4a6b8a")}
PLAY_DEFAULT = ("rubber", "#a08663")   # no surface tag: muted woodchip/rubber tone. The bright sand
PLAY_WORN_F = (.80, .72)               # stays for a tagged "sand"; worn patches darken the base tint


def shade(hexs, f, cool=1.0):
    """A darker, slightly cooler copy of a tint hex (vertex colours can only darken)."""
    r, g, b = (int(hexs[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), min(255, int(b * f * cool)))


def build_playground(cell, m, lod, g, r, tags):
    g = g.intersection(cell_box(cell))
    if g.is_empty: return
    surf = str(tags.get("surface", "")).lower()
    mat, tint = PLAY_MAT.get(surf, PLAY_DEFAULT)
    if mat == "sand":                                   # dusty beige bed, never terracotta:
        tint = tint or r.choice(SAND_TINTS)             # pale cool tint, varied per playground
    m.drape(mat, g, PLAY_DZ, 4, tint)
    if lod: return
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)], list(g.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    # worn patches: the sand/woodchip bed is the one everybody walks on, so it is never
    # one flat slab - a few slightly darker, cooler patches of the same material
    if mat in ("sand", "rubber") and g.area > 150:
        c = g.representative_point()
        x0, y0, x1, y1 = g.bounds
        for k in range(min(3, int(g.area / 500) + 1)):
            p = blob(c.x + r.uniform(-.3, .3) * (x1 - x0), c.y + r.uniform(-.3, .3) * (y1 - y0),
                     r.uniform(3.0, 6.5), r, wob=.7, sq=r.uniform(.5, .9), ang=r.uniform(0, 3.14))
            p = p.intersection(g)
            if p.area > 12:
                tint2 = SAND_TINTS[(k + 1) % 3] if mat == "sand" else shade(tint, PLAY_WORN_F[k % 2], 1.08)
                m.drape(mat, p, PLAY_DZ + .025, 8, tint2)
    # equipment (swings, slides, climbing frames...) belongs to props/furniture,
    # which places a full set in every leisure=playground record - no duplicates here


# ============================ pitches and courts ============================

def pitch_frame(poly):
    """Origin + unit axes (u = long side) from the minimum rotated rectangle."""
    mr = poly.minimum_rotated_rectangle
    if mr.is_empty: return poly.centroid, np.array([1.0, 0.0]), np.array([0.0, 1.0])
    c = list(mr.exterior.coords)
    best = max(range(4), key=lambda i: math.dist(c[i], c[i + 1]))
    d = np.array(c[best + 1]) - np.array(c[best]); u = d / (np.linalg.norm(d) or 1)
    return np.array(mr.centroid.coords)[0], u, np.array([-u[1], u[0]])


def world(o, u, v, s, t):
    p = o + u * s + v * t
    return [(float(p[0]), float(p[1]))]


def poly_line(m, mat, o, u, v, pts2, width, dz, color, cb):
    """Line in pitch-local (along, across) coords lifted onto the terrain."""
    wp = [ (float((o + u * s + v * t)[0]), float((o + u * s + v * t)[1])) for s, t in pts2 ]
    draw_line(m, mat, wp, width, lambda xs, ys: ground(xs, ys) + dz, color, cb)


def rect_line(m, mat, o, u, v, s0, s1, t0, t1, dz, width, color, cb):
    poly_line(m, mat, o, u, v, [(s0, t0), (s1, t0), (s1, t1), (s0, t1), (s0, t0)], width, dz, color, cb)


def build_goal(m, cell, o, u, v, s, half_w, h, dz):
    """Simple goal frame facing along u at station s."""
    p1 = world(o, u, v, s, -half_w)[0]; p2 = world(o, u, v, s, half_w)[0]
    if not fits(cell, [p1, p2]): return
    zg = lambda xs, ys: ground(xs, ys) + dz
    m.tube("marking", [(*p1, zg(*p1)), (*p1, zg(*p1) + h)], .06, sides=6, color=MARK)
    m.tube("marking", [(*p2, zg(*p2)), (*p2, zg(*p2) + h)], .06, sides=6, color=MARK)
    m.tube("marking", [(*p1, zg(*p1) + h), (*p2, zg(*p2) + h)], .06, sides=6, color=MARK)


def build_hoop(m, cell, o, u, v, s, side, dz):
    """Backboard + rim on a pole, at one end of a basketball court (side = -1/+1)."""
    base = world(o, u, v, s - side * 1.2, 0)[0]
    a, b = world(o, u, v, s - side * .35, -.9)[0], world(o, u, v, s - side * .35, .9)[0]
    rim = circle(0, 0, .225, 10)[:-1]                  # open ring: circle() repeats the first point
    rc = world(o, u, v, s + side * .15, 0)[0]
    pts = [(rc[0] + p[0], rc[1] + p[1]) for p in rim]
    if not fits(cell, [base, a, b] + pts): return
    zg = lambda xs, ys: ground(xs, ys) + dz
    m.box("metal_dark", (*base, zg(*base) + 1.5), (.16, .16, 3.0), rot=math.degrees(math.atan2(u[1], u[0])), bottom=False)
    dbl(m, "pvc", (*a, zg(*a) + 2.9), (*b, zg(*b) + 2.9), (*b, zg(*b) + 3.95), (*a, zg(*a) + 3.95), "#d8d8d4")
    m.tube("metal_dark", [(*p, zg(*p) + 3.05) for p in pts] + [(*pts[0], zg(*pts[0]) + 3.05)], .02, sides=4, color="#b5502e")


def build_pitch(cell, m, lod, g, r, rec):
    g = g.intersection(cell_box(cell))
    if g.is_empty: return
    tags = (rec or {}).get("tags", {})
    sport = str(tags.get("sport") or "")
    surf = str(tags.get("surface") or "")
    o, u, v = pitch_frame(g)
    L, Wd = (g.bounds[2] - g.bounds[0]), (g.bounds[3] - g.bounds[1])
    # rectangle in local frame: extent along u and v
    cs = np.array([( (np.array(p) - o) @ u, (np.array(p) - o) @ v) for p in g.exterior.coords])
    s0, s1 = cs[:, 0].min(), cs[:, 0].max(); t0, t1 = cs[:, 1].min(), cs[:, 1].max()
    sl, tl = s1 - s0, t1 - t0
    if sl < tl: u, v = v, u; cs = cs[:, ::-1]; s0, s1 = cs[:, 0].min(), cs[:, 0].max(); t0, t1 = cs[:, 1].min(), cs[:, 1].max(); sl, tl = s1 - s0, t1 - t0
    # surface
    if surf in ("grass", "sand", "") and sport not in ("basketball", "tennis", "volleyball"):
        mat, tint, dz = "grass", None, GRASS_DZ
    elif surf in ("artificial_turf",):
        mat, tint, dz = "sport", r.choice(TURF_TINTS), GRASS_DZ   # muted, and not one colour
                                                               # across all the pitches in town
    elif surf in ("clay",):
        mat, tint, dz = "sport", CLAY, COURT_DZ
    elif surf in ("asphalt", "concrete", "tartan"):
        mat, tint, dz = ("asphalt" if surf != "concrete" else "concrete"), (COURT_GREEN if "basket" in sport else COURT_BLUE), COURT_DZ
    else:
        mat, tint, dz = "grass", None, GRASS_DZ
    if "athletics" in sport or "track" in sport or (rec or {}).get("kind") == "leisure=track":
        mat, tint, dz = "sport", TRACK_RED, TRACK_DZ
    m.drape(mat, g, dz, 4 if g.area < 3000 else 8, tint)
    z = lambda xs, ys: ground(xs, ys) + dz + LINE_UP
    if lod: return
    cb = cell_box(cell)
    if mat == "sport" and surf == "artificial_turf" and g.area > 3000:
        # mown-like bands of the second tone on a big single field, so it is not one
        # sheet of paint from the street
        cc = g.representative_point(); x0, y0, x1, y1 = g.bounds
        for k in range(3):
            p = blob(cc.x + r.uniform(-.35, .35) * (x1 - x0), cc.y + r.uniform(-.35, .35) * (y1 - y0),
                     r.uniform(6, 14), r, wob=.6, sq=r.uniform(.4, .8), ang=r.uniform(0, 3.14)).intersection(g)
            if p.area > 100: m.drape("sport", p, dz + .02, 8, TURF_DARK)

    if "athletics" in sport or "track" in sport or (rec or {}).get("kind") == "leisure=track":
        # lane lines following the infield edge
        for hole in (g.interiors):
            hp = Polygon(hole)
            for d in (.25, 1.5, 2.75, 4.0):
                off = hp.buffer(d, join_style=2).exterior
                if off.is_empty: continue
                draw_line(m, "marking", list(off.coords), .06, z, MARK, cb)
        return

    inset = max(.6, min(2.0, tl * .06))
    a0, a1, b0, b1 = s0 + inset, s1 - inset, t0 + inset, t1 - inset
    rect_line(m, "marking", o, u, v, a0, a1, b0, b1, dz + LINE_UP, .12, MARK, cb)
    if "soccer" in sport or sport == "":
        mid = (a0 + a1) / 2
        poly_line(m, "marking", o, u, v, [(mid, b0), (mid, b1)], .12, dz + LINE_UP, MARK, cb)
        cr = min(9.15, max(2.2, tl * .13))
        poly_line(m, "marking", o, u, v, circle(mid, (b0 + b1) / 2, cr)[:23], .12, dz + LINE_UP, MARK, cb)
        if sl > 45:                                    # real-size pitch: penalty boxes
            for e in (a0, a1):
                sd = e + (sl * .165 if e == a0 else -sl * .165)
                rect_line(m, "marking", o, u, v, min(e, sd), max(e, sd), (b0 + b1) / 2 - tl * .29, (b0 + b1) / 2 + tl * .29, dz + LINE_UP, .12, MARK, cb)
        gw = min(7.32, tl * .35)
        build_goal(m, cell, o, u, v, a0 + .3, gw / 2, gw / 3, dz)
        build_goal(m, cell, o, u, v, a1 - .3, gw / 2, gw / 3, dz)
    elif "basketball" in sport:
        mid = (a0 + a1) / 2
        poly_line(m, "marking", o, u, v, [(mid, b0), (mid, b1)], .1, dz + LINE_UP, MARK, cb)
        poly_line(m, "marking", o, u, v, circle(mid, (b0 + b1) / 2, min(1.8, tl * .2))[:23], .1, dz + LINE_UP, MARK, cb)
        # thin lighter band just inside the edge: in shade the court surface then reads
        # separately from the surrounding grass instead of merging into it
        bi = .3
        ring = [(s0 + bi, t0 + bi), (s1 - bi, t0 + bi), (s1 - bi, t1 - bi), (s0 + bi, t1 - bi), (s0 + bi, t0 + bi)]
        draw_line(m, "sport", [world(o, u, v, s, t)[0] for s, t in ring], .5, lambda xs, ys: ground(xs, ys) + dz + .02, COURT_BORDER, cb)
        build_hoop(m, cell, o, u, v, a0 + .6, -1, dz)
        build_hoop(m, cell, o, u, v, a1 - .6, 1, dz)
    elif "tennis" in sport:
        mid = (a0 + a1) / 2; tm = (b0 + b1) / 2
        sc = min(1.0, sl / 26.0, tl / 12.5)
        hl, hw = 11.87 * sc, 5.48 * sc
        rect_line(m, "marking", o, u, v, mid - hl, mid + hl, tm - hw, tm + hw, dz + LINE_UP, .08, MARK, cb)
        for d in (-6.4 * sc, 6.4 * sc):
            poly_line(m, "marking", o, u, v, [(mid + d, tm - hw), (mid + d, tm + hw)], .08, dz + LINE_UP, MARK, cb)
        poly_line(m, "marking", o, u, v, [(mid - 6.4 * sc, tm), (mid + 6.4 * sc, tm)], .08, dz + LINE_UP, MARK, cb)
        for side in (-1, 1):
            poly_line(m, "marking", o, u, v, [(mid + side * hl, tm - hw + 1.375 * sc), (mid + side * hl, tm + hw - 1.375 * sc)], .08, dz + LINE_UP, MARK, cb)
        # net: posts, tape, dark body
        p1 = world(o, u, v, mid, tm - hw - .8)[0]; p2 = world(o, u, v, mid, tm + hw + .8)[0]
        if fits(cell, [p1, p2]):
            zg = lambda xs, ys: ground(xs, ys) + dz
            m.tube("metal_dark", [(*p1, zg(*p1)), (*p1, zg(*p1) + 1.1)], .04, sides=6, color="#3a3a3a")
            m.tube("metal_dark", [(*p2, zg(*p2)), (*p2, zg(*p2) + 1.1)], .04, sides=6, color="#3a3a3a")
            dbl(m, "fabric", (*p1, zg(*p1) + 1.0), (*p2, zg(*p2) + 1.0), (*p2, zg(*p2) + .12), (*p1, zg(*p1) + .12), "#2e2e2c")
            dbl(m, "marking", (*p1, zg(*p1) + 1.05), (*p2, zg(*p2) + 1.05), (*p2, zg(*p2) + 1.0), (*p1, zg(*p1) + 1.0), MARK)
    elif "volleyball" in sport:
        mid = (a0 + a1) / 2
        poly_line(m, "marking", o, u, v, [(mid, b0), (mid, b1)], .08, dz + LINE_UP, MARK, cb)
        for d in (-3.0, 3.0):
            if sl > 2 * abs(d) + 4:
                poly_line(m, "marking", o, u, v, [(mid + d, b0), (mid + d, b1)], .08, dz + LINE_UP, MARK, cb)
        p1 = world(o, u, v, mid, b0 - .4)[0]; p2 = world(o, u, v, mid, b1 + .4)[0]
        if fits(cell, [p1, p2]):
            zg = lambda xs, ys: ground(xs, ys) + dz
            m.tube("metal_dark", [(*p1, zg(*p1)), (*p1, zg(*p1) + 2.35)], .04, sides=6, color="#3a3a3a")
            m.tube("metal_dark", [(*p2, zg(*p2)), (*p2, zg(*p2) + 2.35)], .04, sides=6, color="#3a3a3a")
            dbl(m, "fabric", (*p1, zg(*p1) + 2.35), (*p2, zg(*p2) + 2.35), (*p2, zg(*p2) + 1.5), (*p1, zg(*p1) + 1.5), "#dcdcd6")


# ============================ car parks ============================

PARK_MAT = {"asphalt": ("asphalt", None), "concrete": ("concrete", "#a8a7a3"), "paved": ("paving", None),
            "paving_stones": ("paving", None), "sett": ("paving", "#a9a49c"), "gravel": ("gravel", None),
            "fine_gravel": ("gravel", None), "unpaved": ("gravel", "#a49778"), "dirt": ("soil", None),
            "compacted": ("gravel", None), "ground": ("grass", "#86a05e"), "grass": ("grass", None),
            "grass_paver": ("grass", "#8ba763")}


def build_parking(cell, m, lod, g, r, rec):
    g = g.intersection(cell_box(cell))
    if g.is_empty: return
    surf = str((rec or {}).get("tags", {}).get("surface") or "")
    mat, tint = PARK_MAT.get(surf, ("asphalt", None))
    m.drape(mat, g, PARK_DZ, 8 if g.area > 200 else 4, tint)
    if lod or surf in ("grass", "grass_paver", "dirt", "ground", "unpaved"): return
    # worn / resurfaced strips: a real lot is never one flat slab (photo 016)
    if g.area > 120:
        c = g.representative_point()
        for k in range(min(6, int(g.area / 900) + 1)):
            p = blob(c.x + r.uniform(-.35, .35) * (g.bounds[2] - g.bounds[0]),
                     c.y + r.uniform(-.35, .35) * (g.bounds[3] - g.bounds[1]),
                     r.uniform(3.0, 7.0), r, wob=.7, sq=r.uniform(.4, .9), ang=r.uniform(0, 3.14))
            p = p.intersection(g)
            if p.area > 12: m.drape(mat, p, .012, 8, PARK_PATCH)
    # bay lines: 2.5 x 5 m rows, but only on one or two sides and often incomplete
    ring = list(g.exterior.coords)
    sa = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    if sa < 0: ring = ring[::-1]
    edges = [(np.array(ring[i]), np.array(ring[i + 1])) for i in range(len(ring) - 1)]
    edges = [e for e in edges if float(np.hypot(*(e[1] - e[0]))) >= 5.3]
    if not edges: return
    nside = 1 if len(edges) <= 3 else int(r.choice([1, 2]))
    for p, q in [edges[i] for i in r.sample(range(len(edges)), nside)]:
        d = q - p; L = float(np.hypot(*d))
        d /= L; n = np.array([-d[1], d[0]])                  # left of travel = inward for a CCW ring
        if not g.contains(Point(*(p + d * L / 2 + n * 5.0))): n = -n
        nb = int(L // 2.5)
        for k in range(nb + 1):
            t = k * 2.5
            if t > L - .1: break
            if r.random() < .28: continue                   # missing dividers: real lots are patchy
            a, b = p + d * t, p + d * t + n * 5.0
            if not (g.contains(Point(*a)) and g.contains(Point(*b))): continue
            w2 = np.array([-n[1], n[0]]) * .06
            a, b = a + w2, b + w2
            a2, b2 = a - 2 * w2, b - 2 * w2
            za, zb = ground(a[0], a[1]) + PARK_LINE, ground(b[0], b[1]) + PARK_LINE
            m.tri("marking", [(*a, za), (*b2, zb), (*b, zb), (*a, za), (*a2, za), (*b2, zb)], None, MARK)


# ============================ the Vladayska ============================

def drape_z(m, mat, g, zfun, step, color):
    """Mesh.drape, but the height comes from zfun(x, y) instead of the terrain.
    Cut on a fine grid so a surface that is flat in places and ground-hugging in
    others never sags below the ground between two far-apart rim vertices."""
    g = shapely.make_valid(g)
    if g.is_empty: return m
    x0, y0, x1, y1 = g.bounds
    f = lambda a, b: np.arange(math.floor(a / step) * step, b + step, step)
    xs, ys = f(x0, x1), f(y0, y1)
    if len(xs) < 2 or len(ys) < 2: return m
    X, Y = np.meshgrid(xs[:-1], ys[:-1]); X, Y = X.ravel(), Y.ravel()
    T = np.concatenate([np.stack([np.stack([X, Y], 1), np.stack([X + step, Y], 1), np.stack([X + step, Y + step], 1), np.stack([X, Y], 1)], 1),
                        np.stack([np.stack([X, Y], 1), np.stack([X + step, Y + step], 1), np.stack([X, Y + step], 1), np.stack([X, Y], 1)], 1)])
    tr = shapely.polygons(T); shapely.prepare(g)
    hit = shapely.intersects(g, tr); tr, T = tr[hit], T[hit]
    full = shapely.contains_properly(g, tr)
    v = T[full][:, :3].reshape(-1, 2)
    if len(v):
        m.tri(mat, np.column_stack([v, np.asarray(zfun(v[:, 0], v[:, 1]), float)]), None, color)
    for q in shapely.get_parts(shapely.intersection(tr[~full], g)):
        if q.geom_type != "Polygon" or q.area < 1e-4: continue
        m.polygon(mat, list(q.exterior.coords)[:-1], z=zfun, holes=[list(h.coords)[:-1] for h in q.interiors], color=color)
    return m


@functools.lru_cache(None)
def _decks(grow):
    """Ground plan of every bridge deck grown by grow m. The canal stops this far
    away from a deck (structures.py draws the deck), so no bank or parapet of the
    channel ever stands in a road."""
    return unary_union([R.line(b["r"]).buffer(b["w"] / 2 + max(b["left"], b["right"]) + grow, cap_style=1)
                        for b in R.bridges()])


def _deck_z(U):
    """zfun(X, Y): the deck surface height minus a clearance where a bridge covers a
    point, +inf elsewhere - the water plane stays below the deck where the channel
    passes under it. None when no deck is near."""
    ln, sec = [], []
    for b in R.bridges():
        w2 = b["w"] / 2 + max(b["left"], b["right"])
        q = R.line(b["r"]).buffer(w2 + 1.5, cap_style=2)
        if q.intersects(U):
            ln.append(LineString(b["p"][:, :2])); sec.append((w2 + .5, b["p"][:, 2], b["p"][:, 5]))
    if not ln: return None
    def z(X, Y):
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        Z = np.full(X.shape, np.inf); pts = shapely.points(X.ravel(), Y.ravel())
        for l, (w2, zs, ss) in zip(ln, sec):
            ins = shapely.distance(pts, l) <= w2
            if ins.any(): Z.ravel()[ins] = np.interp(shapely.line_locate_point(l, pts[ins]), ss, zs) - .25
        return Z.reshape(X.shape)
    return z


def build_water(cell, m, lod, g, r):
    """Canalised rivers, ponds, lakes - closed everywhere: dark bed, water surface,
    sloped stone banks and a low parapet on top. The water plane is a lid:
    max(fitted level, ground + 11 cm), so neither the terrain nor its yard patches
    poke through and the surface stays flat where the canal is cut in. Where a road
    crosses on a bridge the walls stop at the deck outline and the water stays under
    the deck, so nothing of the channel stands in the road."""
    g = g.intersection(cell_box(cell))
    P = parts(g)
    if not P: return
    U = unary_union(P)
    decks = _decks(.5)
    near = decks.intersects(U)
    dzk = _deck_z(U) if near else None
    # water level: a plane falling along the water's longest axis
    mr = U.minimum_rotated_rectangle
    cc = list(mr.exterior.coords)
    k = max(range(4), key=lambda i: math.dist(cc[i], cc[i + 1]))
    ax = np.array(cc[k + 1]) - np.array(cc[k]); ax /= np.linalg.norm(ax) or 1
    pv = np.array([-ax[1], ax[0]])
    ex = LineString(list(U.exterior.coords))
    nn = max(8, int(ex.length / 5.0))
    B = np.array([[ex.interpolate(i * ex.length / nn).x, ex.interpolate(i * ex.length / nn).y] for i in range(nn + 1)])
    zs = ground(B[:, 0], B[:, 1])
    try:
        slope, off = np.polyfit(B @ ax, zs, 1)
        if not (math.isfinite(slope) and math.isfinite(off)): raise ValueError
    except (np.linalg.LinAlgError, ValueError):
        slope, off = 0.0, float(np.median(zs))
    wl = lambda X, Y: slope * (np.asarray(X, float) * ax[0] + np.asarray(Y, float) * ax[1]) + off - RIVER_DROP
    lid = lambda X, Y: np.maximum(wl(X, Y), ground(X, Y) + .11)   # above the terrain's own yard patches (+.08)
    if dzk is not None:
        lid0 = lid
        lid = lambda X, Y: np.minimum(lid0(X, Y), dzk(X, Y))      # and below the deck above
    top = lambda X, Y: np.maximum(ground(X, Y) + .03, np.asarray(lid(X, Y), float) + .02)   # bank tops stay dry

    for p in P:                                             # bed: dark wet stone under everything
        m.drape("stone", p, .01, 4 if p.area > 300 else 2, BED)

    # water surface in a few long strips with slightly different tints; the borders
    # between tints wander across the water so they don't read as ruler lines
    proj = np.array(list(U.exterior.coords)) @ ax
    lo, hi = float(proj.min()), float(proj.max())
    ns = 4 if hi - lo > 120 else 3
    b0 = B[0]; base = float(b0 @ ax)
    lat0 = np.array(list(U.exterior.coords)) @ pv - float(b0 @ pv)
    lat = np.arange(lat0.min() - 20, lat0.max() + 21, 8.0)   # across the water, for the wavy borders
    amp = .22 * (hi - lo) / ns                              # wiggle stays well inside one band
    rr = rng(cell, "water")
    ph = [rr.uniform(0, 6.283) for _ in range(ns + 1)]
    def border(s, i):
        w = s - base + amp * (np.sin(lat * .045 + ph[i]) + .55 * np.sin(lat * .017 + 1.9 * ph[i]))
        return [tuple(b0 + ax * t + pv * l) for t, l in zip(w, lat)]
    for i in range(ns):
        s0 = lo - 60 if i == 0 else lo + (hi - lo) * i / ns
        s1 = hi + 60 if i == ns - 1 else lo + (hi - lo) * (i + 1) / ns
        band = Polygon(border(s0, i) + border(s1, i + 1)[::-1])
        for q in parts(g.intersection(band)):
            drape_z(m, "water", q, lid, 2, WATER_TINTS[i % len(WATER_TINTS)])
    if lod: return

    for p in P:                                             # banks + parapet, per water part
        ring = list(p.exterior.coords)
        sa = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
        if sa < 0: ring = ring[::-1]
        ln = LineString(ring)
        nseg = max(16, int(ln.length / 1.6))
        pts = np.array([[q.x, q.y] for q in (ln.interpolate(i * ln.length / nseg) for i in range(nseg + 1))])
        outward = []
        for i in range(len(pts)):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            d = d / (np.linalg.norm(d) or 1)
            nrm = np.array([d[1], -d[0]])
            if p.contains(Point(*(pts[i] + nrm * 1.0))): nrm = -nrm   # outward = away from the water
            outward.append(nrm)
        for i in range(len(pts) - 1):
            p0, q0 = pts[i], pts[i + 1]
            mid = [clamp_cell(cell, p0 + outward[i] * 1.3), clamp_cell(cell, q0 + outward[i + 1] * 1.3)]
            out = [clamp_cell(cell, p0 + outward[i] * BANK_W), clamp_cell(cell, q0 + outward[i + 1] * BANK_W)]
            if min(math.dist(p0, mid[0]), math.dist(q0, mid[1]), math.dist(mid[0], out[0]), math.dist(mid[1], out[1])) < .05:
                continue                                    # sliver at a cut cell border: neighbour draws its half
            if near and shapely.contains_xy(decks, np.array([(p0[0] + mid[0][0]) / 2, (q0[0] + mid[1][0]) / 2,
                                                             (mid[0][0] + out[0][0]) / 2, (mid[1][0] + out[1][0]) / 2]),
                                                   np.array([(p0[1] + mid[0][1]) / 2, (q0[1] + mid[1][1]) / 2,
                                                             (mid[0][1] + out[0][1]) / 2, (mid[1][1] + out[1][1]) / 2])).any():
                continue                                    # wall ends at the bridge: no bank inside a road
            zi0, zi1 = top(*mid[0]), top(*mid[1]); zo0, zo1 = top(*out[0]), top(*out[1])
            a, b2, c2, d2 = (*p0, float(lid(*p0)) - .15), (*q0, float(lid(*q0)) - .15), (*mid[1], zi1), (*mid[0], zi0)
            dbl(m, "stone", a, b2, c2, d2, STONE)           # slope down into the water
            e, f2, h2, i2 = (*mid[0], zi0), (*mid[1], zi1), (*out[1], zo1), (*out[0], zo0)
            dbl(m, "stone", e, f2, h2, i2, STONE)           # top of the bank at ground level
        seg = [pts[i] + outward[i] * (BANK_W - .25) for i in range(len(pts))]
        ok = [inside_cell(cell, *q, .3) for q in seg]
        if near:                                            # the parapet stops with the bank at the bridge
            ok = [u and not v for u, v in zip(ok, shapely.contains_xy(decks,
                          np.array([q[0] for q in seg]), np.array([q[1] for q in seg])))]
        run = []
        for q in [q if u else None for q, u in zip(seg, ok)] + [None]:
            if q is not None: run.append(q); continue
            for j in range(len(run) - 1):
                a, b3 = run[j], run[j + 1]
                d = np.array(b3) - np.array(a); L = float(np.hypot(*d))
                if L < .3: continue
                d /= L; nrm = np.array([-d[1], d[0]]) * .07
                z0a, z0b = float(top(a[0], a[1])), float(top(b3[0], b3[1]))
                t0a, t0b = z0a + PARAPET_H, z0b + PARAPET_H
                a1, b1, a2, b2 = (*a + nrm, t0a), (*b3 + nrm, t0b), (*a - nrm, t0a), (*b3 - nrm, t0b)
                c1, d1 = (*a + nrm, z0a), (*b3 + nrm, z0b)
                c2, d2 = (*a - nrm, z0a), (*b3 - nrm, z0b)
                dbl(m, "concrete", c1, d1, b1, a1, "#b6b2aa")
                dbl(m, "concrete", c2, d2, b2, a2, "#b6b2aa")
                dbl(m, "concrete", a1, a2, b2, b1, "#c0bcb4")
            run = []




# ============================ entry point ============================

def build(cell, m, lod):
    lod = min(lod, 1)
    S = surfaces(cell)
    recs = D.in_cell("areas", cell)

    def match(cls, rec_kinds):
        """Surface parts of a class with the OSM record whose polygon covers their centroid."""
        out = []
        for p in parts(S.get(cls)):
            c = p.representative_point()
            rec = None
            for a in recs:
                if a["kind"] not in rec_kinds: continue
                rp = Polygon(a["ring"])
                if rp.covers(c) or (rp.intersection(p).area / max(p.area, 1e-9)) > .5:
                    rec = a; break
            out.append((p, rec))
        return out

    r = rng(cell, "areas")
    for p in parts(S.get("grass")): build_grass(cell, m, lod, p, r)
    for p in parts(S.get("wood")): build_wood(cell, m, lod, p, r)
    for p in parts(S.get("flowerbed")): build_flowerbed(cell, m, lod, p, r)
    for p in parts(S.get("playground")):
        rec = next((a for a in recs if a["kind"] == "leisure=playground" and Polygon(a["ring"]).covers(p.representative_point())), None)
        build_playground(cell, m, lod, p, r, (rec or {}).get("tags", {}))
    for p, rec in match("pitch", ("leisure=pitch", "leisure=track")): build_pitch(cell, m, lod, p, r, rec)
    for p, rec in match("parking", ("amenity=parking",)): build_parking(cell, m, lod, p, r, rec)
    for p in parts(S.get("water")): build_water(cell, m, lod, p, r)