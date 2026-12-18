"""Cell c23_23 - pl. Lvov most / the Vladaya river crossing, centre Sofia.

The ground modules, the buildings and the generic props do the heavy lifting
here; this file adds the two things no module covers:

  place()  the banks of the Vladaya: photo wikimedia/068 shows the river as a
           narrow channel inside a thick tangle of willows, ash and bramble.
           Our mapped tree points stop 20 m short of the water, so the banks
           would read as a bare blue band.  Rows of shrubs (shrub / shrub_b)
           and a handful of willows go along both banks, skipping bridges,
           roads, buildings and the tram.

  build()  the metro furniture the map promises but no module places: four
           ticket-vending cabinets, the ATM and seven lift shafts (each mapped
           lift sits beside a subway_entrance).  Points that land on the tram
           bed or a carriageway are nudged to the nearest clear patch.

Nothing tall goes near a carriageway or inside a building; heights follow
ground(x, y)."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO
from signs import sign_uv

CELL = "c23_23"

# ---------------------------------------------------------------- metro furniture sizes
VEND_W, VEND_D, VEND_H = 0.80, 0.62, 1.98       # ticket machine
ATM_W, ATM_D, ATM_H = 0.95, 0.72, 2.30
LIFT_BASE = 2.30                                 # concrete plinth, square
LIFT_GLASS = 2.00                                # glass box, square
LIFT_H = 3.30                                    # top of the glass

METAL = "#8b9296"          # dusty galvanised steel
METAL_D = "#565b5e"
CONC = "#b3b0a6"
PANEL = "#3f4a52"          # dark screen glass
GLASS_T = "#5f6f7c"        # the glass material is opaque metal: tint it like window glass
VEND_TINTS = ("#9aa1a5", "#8e979c", "#a5a294", "#7f8a92")

# the mapped lifts and the subway entrance each belongs to (face that way)
LIFTS = {
    (2865.8, 3012.5): (2856.5, 3018.3),          # Женски пазар
    (2916.6, 3003.0): (2926.8, 3005.0),          # бул. Сливница
    (2947.7, 3102.4): (2952.7, 3089.2),          # пл. Лъвов мост
    (2860.7, 3105.6): (2850.0, 3092.4),          # ул. Цветан Минков
    (2887.1, 3083.9): (2891.0, 3076.0),          # central bridge approach
    (2889.2, 3088.6): (2891.0, 3076.0),
    (2897.9, 3089.0): (2891.0, 3076.0),
}
VEND = [(2900.8, 3088.2), (2892.9, 3082.5), (2895.8, 3082.7), (2888.8, 3088.8)]
ATMS = [(2889.1, 3087.6)]
FACE = (2891.0, 3076.0)                          # ticket machines face the bridge approach


# ---------------------------------------------------------------- helpers
def _no_go(cell):
    """Polygons that must stay clear: every drivable road with a margin, the
    tram bed, buildings, and paved surfaces (not the grass or the canal banks)."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + 1.1, cap_style=2)
                              for r in RO.drivable() if RO.line(r).intersects(near)])
    hs = shapely.union_all([b.poly().buffer(0.4) for b in D.buildings if b.poly().intersects(near)])
    sf = surfaces(cell)
    skip = [sf.get(k) for k in ("tram_bed", "pavement", "path_paved", "cycleway", "steps")]
    skip = [g for g in skip if g is not None]
    return lane, hs, (shapely.union_all(skip) if skip else None)


def _safe(x, y, lane, hs, paved, margin=0.0):
    p = Point(x, y)
    if lane.contains(p.buffer(margin)) or hs.contains(p.buffer(margin)) or (paved and paved.contains(p.buffer(margin))):
        return False
    return True


def _nudge(x, y, lane, hs, paved, taken, r, tries=14):
    """Walk away from the mapped point until the spot is clear of everything
    already placed; deterministic, worst case 4 m away."""
    if _safe(x, y, lane, hs, paved) and all(math.dist((x, y), t) > 2.4 for t in taken):
        return x, y
    for i in range(tries):
        a = r.uniform(0, 2 * math.pi)
        d = 0.8 + 0.35 * i
        nx, ny = x + math.cos(a) * d, y + math.sin(a) * d
        if _safe(nx, ny, lane, hs, paved) and all(math.dist((nx, ny), t) > 2.4 for t in taken):
            return nx, ny
    return None


def _face(x, y, toward):
    return math.degrees(math.atan2(toward[1] - y, toward[0] - x))


# ---------------------------------------------------------------- build: metro furniture
def _vending(m, x, y, rot, r):
    z = ground(x, y)
    tint = r.choice(VEND_TINTS)
    m.box("metal", (x, y, z + VEND_H / 2), (VEND_D, VEND_W, VEND_H), rot=rot, color=tint)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x + c * (VEND_D / 2 + .02), y + s * (VEND_D / 2 + .02)      # front, 2 cm out
    ux, uy = -s, c                                                        # along the front
    q = lambda a: (fx + ux * a, fy + uy * a)
    m.quad("glass", (*q(-.28), z + .85), (*q(.28), z + .85), (*q(.28), z + 1.55), (*q(-.28), z + 1.55), GLASS_T)
    m.quad("sign", (*q(-.30), z + 1.62), (*q(.30), z + 1.62), (*q(.30), z + 1.86), (*q(-.30), z + 1.86),
           uv=sign_uv("amenity=vending_machine"))
    m.box("metal_dark", (x, y, z + VEND_H + .03), (VEND_D + .04, VEND_W + .04, .06), rot=rot)


def _atm(m, x, y, rot, r):
    z = ground(x, y)
    m.box("metal", (x, y, z + ATM_H / 2), (ATM_D, ATM_W, ATM_H), rot=rot, color="#7d868c")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x + c * (ATM_D / 2 + .02), y + s * (ATM_D / 2 + .02)
    ux, uy = -s, c
    q = lambda a: (fx + ux * a, fy + uy * a)
    m.quad("glass", (*q(-.24), z + 1.05), (*q(.24), z + 1.05), (*q(.24), z + 1.62), (*q(-.24), z + 1.62), "#33414b")
    m.quad("sign", (*q(-.34), z + 1.90), (*q(.34), z + 1.90), (*q(.34), z + 2.16), (*q(-.34), z + 2.16),
           uv=sign_uv("amenity=atm"))


def _lift(m, x, y, rot, lod, r):
    z = ground(x, y)
    if lod >= 2:
        return
    m.box("concrete", (x, y, z + .18), (LIFT_BASE, LIFT_BASE, .36), rot=rot, color=CONC)
    h = LIFT_H - .36
    if lod >= 1:
        m.box("glass", (x, y, z + .36 + h / 2), (LIFT_GLASS, LIFT_GLASS, h), rot=rot, color=GLASS_T)
        m.box("metal", (x, y, z + LIFT_H + .07), (LIFT_GLASS + .2, LIFT_GLASS + .2, .14), rot=rot, color=METAL_D)
        return
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u = (c, s); n = (-s, c)
    P = lambda a, b: (x + u[0] * a + n[0] * b, y + u[1] * a + n[1] * b)
    g = LIFT_GLASS / 2
    for (a0, b0, a1, b1) in ((-g, -g, g, -g), (g, -g, g, g), (g, g, -g, g), (-g, g, -g, -g)):
        p0, p1 = P(a0, b0), P(a1, b1)
        m.quad("glass", (*p0, z + .36), (*p1, z + .36), (*p1, z + LIFT_H), (*p0, z + LIFT_H), GLASS_T)
        m.tube("metal_dark", [(*p0, z + .36), (*p0, z + LIFT_H + .12)], .05, sides=6, color=METAL_D)
    m.box("metal", (x, y, z + LIFT_H + .07), (LIFT_GLASS + .24, LIFT_GLASS + .24, .14), rot=rot, color=METAL_D)
    d0, d1 = P(-.45, -g + .03), P(.45, -g + .03)                         # door, 3 cm inside the glass
    m.quad("metal", (*d0, z + .40), (*d1, z + .40), (*d1, z + 2.40), (*d0, z + 2.40), "#6d7478")
    m.tube("metal_dark", [(*P(.32, -g + .10), z + 1.10), (*P(.32, -g + .10), z + 1.60)], .02, sides=6)


def build(cell, m, lod):
    if lod >= 2:
        return
    lane, hs, paved = _no_go(cell)
    r = rng(cell, "metro")
    taken = []
    for (x, y) in VEND:
        p = _nudge(x, y, lane, hs, paved, taken, r)
        if p is None:
            continue
        taken.append(p)
        _vending(m, p[0], p[1], _face(*p, FACE), r)
    for (x, y) in ATMS:
        p = _nudge(x, y, lane, hs, paved, taken, r)
        if p is None:
            continue
        taken.append(p)
        _atm(m, p[0], p[1], _face(*p, FACE), r)
    for (x, y), face in LIFTS.items():
        p = _nudge(x, y, lane, hs, paved, taken, r)
        if p is None:
            continue
        taken.append(p)
        _lift(m, p[0], p[1], _face(*p, face), lod, r)


# ---------------------------------------------------------------- place: the river banks
def _bank_samples(cell, r, n, lo, hi, tries=None):
    """Random points in a band around the water edge, clear of roads, buildings
    and the water itself.  lo..hi = how far outside the water line."""
    sf = surfaces(cell)
    water = sf.get("water")
    if water is None:
        return
    band = water.buffer(hi).difference(water.buffer(-lo))
    lane, hs, paved = _no_go(cell)
    bx = D.cells[cell]["bounds"]
    inner = shapely.box(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1)
    band = band.intersection(inner)
    if band.is_empty:
        return
    x0, y0, x1, y1 = band.bounds
    tries = tries or n * 30
    got = 0
    for _ in range(tries):
        if got >= n:
            return
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        p = Point(x, y)
        if not band.contains(p):
            continue
        if lane.contains(p) or hs.contains(p) or (paved and paved.contains(p)):
            continue
        yield x, y
        got += 1


def place(cell):
    r = rng(cell, "banks")
    # shrubs: two species, sizes from the kit nominals (2.0 m and 3.0 m tall)
    for x, y in _bank_samples(cell, r, 130, 0.6, 3.0):
        nm = "trees/shrub" if r.random() < .6 else "trees/shrub_b"   # kit nominals 2.0 / 3.0 m
        yield nm, x, y, ground(x, y) + .03, r.uniform(0, 360), r.uniform(.85, 1.45)
    # willows stand closer to the water, fewer and taller
    for x, y in _bank_samples(cell, rng(cell, "willows"), 9, 1.0, 5.0):
        yield "trees/willow", x, y, ground(x, y) + .03, r.uniform(0, 360), r.uniform(.72, 1.0)