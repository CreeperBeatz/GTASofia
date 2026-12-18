"""c12_37 - zh.k. Nadezhda 2 - zapad (west), Sofia.

Hand-made details the shared modules cannot know about:
  * the back courtyard of bl. 151/152: sandbox, two clothes lines with
    laundry, a slide, benches and bins by the staircases;
  * summer terrace tables (with two parasols) in front of the three small
    restaurants / the pizzeria "Kapri" between Lyubordia and Ilindensko;
  * a projecting "Pizzeria Kapri" light-box sign on the pizzeria wall
    (the name comes from the map data, no logo invented);
  * bollards closing the west entry of the big parking lot, bike racks
    and a post box by the north shops.

Every object is validated against the ground surfaces: nothing stands in
a traffic lane, inside a building or off its support; z comes from
ground() (+ the surface landing height). Deterministic: rng("c12_37", ...).
"""
import math
from shapely.geometry import Point, Polygon

from ks import Mesh, Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R
from signs import sign_uv

CELL = "c12_37"

# ------------------------------------------------------------------ site checks
_LANDING = {"pavement": .13, "path_paved": .13, "steps": .13,
            "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06,
            "parking": .0, "bare": .0, "industrial": .0, "cut": .0}


def _site(cell):
    S = surfaces(cell)
    bx = cell_box(cell).bounds
    x0, y0, x1, y1 = bx
    # building footprints: mine plus neighbours whose centre spills in nearby
    blds = [Polygon(b["ring"]) for b in D.buildings
            if x0 - 60 <= b["centre"][0] <= x1 + 60 and y0 - 60 <= b["centre"][1] <= y1 + 60]
    return {"S": S, "blds": blds, "box": (x0, y0, x1, y1)}


def _cls(site, x, y):
    for k, g in site["S"].items():
        if g.contains(Point(x, y)):
            return k
    return None


def _spot(site, x, y, kinds, clear=1.2, margin=.45):
    """z where a small object may stand, else None. kinds: allowed surface classes."""
    x0, y0, x1, y1 = site["box"]
    if not (x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin):
        return None
    if R.in_lane(x, y, margin):
        return None
    for p in site["blds"]:
        if p.buffer(clear).contains(Point(x, y)):
            return None
    k = _cls(site, x, y)
    if k not in kinds:
        return None
    return ground(x, y) + _LANDING.get(k, .06)


def _face(site, x, y, toward):
    """rotation (deg) so that a +x-facing prop looks at (toward)."""
    return math.degrees(math.atan2(toward[1] - y, toward[0] - x))


# ------------------------------------------------------------------ terrace furniture
def _table(m, x, y, z, r, rot):
    """round cafe table: disc top, slim post, foot."""
    m.revolve("metal", [(0, .02), (.24, .02), (.24, .05), (0, .05)], (x, y, z), 8, "#5c5f63")
    m.tube("metal", [(x, y, z + .03), (x, y, z + .71)], .032, 6, "#6a6d71")
    m.revolve("plastic", [(0, .68), (.40, .71), (.40, .75), (0, .72)], (x, y, z), 12, r)


def _chair(m, x, y, z, rot, color):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(u, v):
        return (x + u * c - v * s, y + u * s + v * c, z)
    m.box("plastic", (x, y, z + .21), (.05, .34, .42), rot, "#565a5e")          # pedestal
    m.box("plastic", (x, y, z + .445), (.40, .40, .05), rot, color)              # seat
    m.box("plastic", at(-.185, 0), (.05, .40, .42), rot, color)                  # back rest


def _parasol(m, x, y, z, color):
    m.tube("wood", [(x, y, z), (x, y, z + 2.42)], .028, 6, "#7a6a52")
    m.revolve("fabric", [(0, 2.44), (1.25, 2.06), (1.25, 2.02), (0, 2.40)], (x, y, z), 10, color)


def _terrace(m, site, lod, spots):
    """(x, y, parasol?) per table, validated; each table gets two validated chairs."""
    r = rng("c12_37", "terrace")
    for (x, y, para) in spots:
        z = _spot(site, x, y, ("grass", "yard", "pavement", "path_paved", "parking"), clear=1.0)
        if z is None:
            continue
        rot = r.uniform(0, 360)
        _table(m, x, y, z, r.choice(("#cfc8ba", "#b9c0bd", "#d8d2c4")), rot)
        for k in range(2):
            a = math.radians(rot + 180 * k + r.uniform(-25, 25))
            cx, cy = x + .62 * math.cos(a), y + .62 * math.sin(a)
            cz = _spot(site, cx, cy, ("grass", "yard", "pavement", "path_paved", "parking"), clear=.25)
            if cz is not None:
                _chair(m, cx, cy, cz, math.degrees(a) + 180, r.choice(("#8f9aa3", "#a3988f", "#93a396")))
        if para and lod < 2:
            _parasol(m, x, y, z, r.choice(("#a8574a", "#b08a4e")))


# ------------------------------------------------------------------ courtyard
def _clothesline(m, site, ax, ay, bx, by, lod):
    """two posts + one sagging wire + a few pieces of laundry."""
    r = rng("c12_37", "line", ax, ay)
    za, zb = ground(ax, ay) + .06, ground(bx, by) + .06
    H = 1.9
    for (px, py, pz) in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(px, py, pz), (px, py, pz + H)], .035, 6, "#6d7073")
    mid = ((ax + bx) / 2, (ay + by) / 2, min(za, zb) + H - .12)
    m.tube("metal", [(ax, ay, za + H - .04), mid, (bx, by, zb + H - .04)], .008, 4, "#4c4f52", caps=False)
    for i in range(r.randint(2, 4)):                                        # laundry on the wire
        t = r.uniform(.15, .85)
        lx = ax + (bx - ax) * t
        wz = za + H - .04 - .08 * (1 - abs(2 * t - 1))                       # on the sagging wire
        wd, ht = r.uniform(.45, .65), r.uniform(.5, .7)
        col = r.choice(("#7d8fa0", "#a89f8b", "#a06a60", "#7e917f"))
        m.quad("fabric", (lx, ay - .015, wz), (lx + wd, ay - .015, wz),
               (lx + wd, ay - .015, wz - ht), (lx, ay - .015, wz - ht), color=col)


def _sandbox(m, x, y, lod):
    """2.4 x 2.4 m timber frame, sand inside."""
    z = ground(x, y) + .06
    h, t = .28, .09
    for (cx, cy, sx, sy) in ((x, y - 1.2 + t / 2, 2.4, t), (x, y + 1.2 - t / 2, 2.4, t),
                             (x - 1.2 + t / 2, y, t, 2.4 - 2 * t), (x + 1.2 - t / 2, y, t, 2.4 - 2 * t)):
        m.box("wood", (cx, cy, z + h / 2), (sx, sy, h), 0, "#8a7458")
    m.quad("sand", (x - 1.2 + t, y - 1.2 + t, z + .10), (x + 1.2 - t, y - 1.2 + t, z + .10),
           (x + 1.2 - t, y + 1.2 - t, z + .10), (x - 1.2 + t, y + 1.2 - t, z + .10))


def _courtyard(m, site, lod):
    _sandbox(m, 628.5, 5823.5, lod)
    _clothesline(m, site, 615.0, 5823.0, 623.0, 5823.0, lod)
    _clothesline(m, site, 615.0, 5829.0, 623.0, 5829.0, lod)


# ------------------------------------------------------------------ pizzeria sign
def _pizzeria_sign(m, site, lod):
    b = D.by_id.get("w1049710963")
    if b is None or not b.get("ring"):
        return
    # wall facing the terrace/parking: the edge whose outward normal points north-east
    best, bi = -2, None
    for i, e in enumerate(b["edges"]):
        n = e["normal"]
        if n[1] > best:
            best, bi = n[1], i
    if bi is None:
        return
    p, q = b["ring"][bi], b["ring"][(bi + 1) % len(b["ring"])]
    w = Wall(p, q, b.z0, b.z1)
    if w.L < 3:
        return
    sw, sh = min(2.6, w.L - 1.2), .55
    v = (b.zg + 2.55) - b.z0 + .02                       # v is measured from the wall's z0
    u0 = (w.L - sw) / 2
    m.block("metal", w, u0, v, sw, sh, .02, .14, "#3f4245")     # housing, 14 cm proud
    uv = None
    try:
        uv = sign_uv("пицария")
    except Exception:
        uv = None
    if uv is not None:
        m.quad("sign", w.at(u0 + .05, v + .05, .155), w.at(u0 + sw - .05, v + .05, .155),
               w.at(u0 + sw - .05, v + sh - .05, .155), w.at(u0 + .05, v + sh - .05, .155), uv=uv)
    else:
        m.quad("sign", w.at(u0 + .05, v + .05, .155), w.at(u0 + sw - .05, v + .05, .155),
               w.at(u0 + sw - .05, v + sh - .05, .155), w.at(u0 + .05, v + sh - .05, .155), color="#8a3d32")


# ------------------------------------------------------------------ ground layer
def build(cell, m, lod):
    site = _site(cell)
    if cell != CELL:
        return
    # summer terraces: restaurant w632427363 (W side), restaurant w1049710960 (E),
    # pizzeria w1049710963 (SW, on the grass by the parking)
    _terrace(m, site, lod, [
        (694.2, 5974.0, False), (694.8, 5976.8, False),
        (745.0, 5889.4, True), (747.2, 5892.2, False),
        (744.0, 5867.0, True), (746.2, 5870.5, False)])
    _courtyard(m, site, lod)
    _pizzeria_sign(m, site, lod)


# ------------------------------------------------------------------ props
def place(cell):
    if cell != CELL:
        return
    site = _site(cell)
    r = rng("c12_37", "props")

    # benches: courtyard loop, by the staircases, one by the pizzeria terrace
    for (x, y, face) in [
            (619.5, 5831.5, (623, 5832)),
            (627.5, 5836.5, (623, 5832)),
            (652.0, 5804.0, (655.4, 5800.6)),
            (745.8, 5873.5, (748, 5868))]:
        z = _spot(site, x, y, ("yard", "grass", "pavement", "path_paved"), clear=.9)
        if z is not None:
            yield "furniture/bench_iron", x, y, z, _face(site, x, y, face) + r.uniform(-5, 5), 1.0

    # waste bins beside the staircase of bl.152 and in the service alley
    # between the supermarket and the 4-storey retail (644..660, 5982..5988)
    for (x, y) in [(666.5, 5816.6), (648.0, 5983.0), (652.0, 5987.0), (656.5, 5985.5)]:
        z = _spot(site, x, y, ("pavement", "path_paved", "yard", "grass"), clear=.9)
        if z is not None:
            yield "furniture/bin_steel", x, y, z, r.uniform(0, 360), 1.0

    # playground by the courtyard loop
    for (name, x, y) in [("slide", 620.0, 5836.0), ("swing", 631.0, 5830.0)]:
        z = _spot(site, x, y, ("grass", "yard"), clear=1.6, margin=1.0)
        if z is not None:
            yield "furniture/" + name, x, y, z, r.uniform(0, 360), 1.0

    # bike racks and a post box in the alley between the north shops
    for name, (x, y) in [("bike_rack", (648.5, 5985.0)), ("bike_rack", (655.0, 5983.0)),
                         ("postbox", (659.0, 5986.0))]:
        z = _spot(site, x, y, ("pavement", "path_paved", "yard"), clear=.8)
        if z is not None:
            yield "furniture/" + name, x, y, z, r.uniform(0, 360), 1.0