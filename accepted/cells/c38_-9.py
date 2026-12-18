"""c38_-9: Darvenitsa south, the house-and-sheds clearing on the forest fringe (south of the cell)
and the fenced kitchen garden of Зелена поляна 30 by the west edge.
Village character: gravel yard aprons, worn dirt paths, wire fences with wooden posts,
wood piles, a clothesline, vegetable beds, a parked Lada and a VAZ, fruit trees.
Nothing here faces the Перперикон / Жеко войвода streets; that strip is left to the generic modules."""
import math
import shapely
from ks import ground, rng

# ---------------------------------------------------------------- small helpers (copied, files stand alone)
def _poly(ring): return shapely.geometry.Polygon(ring)

def _drape(m, mat, ring, dz, step=3.0, color=None):
    m.drape(mat, _poly(ring), dz=dz, step=step, color=color)

def _fence(m, runs, h=1.65, post_every=3.0, wires=(.45, .95, 1.45)):
    """Wire fence: wooden posts + 3 wire runs along each polyline. runs = list of plan point lists."""
    r = rng("c38_-9", "fence")
    for run in runs:
        pts = [p for p in run]
        # posts along the run
        posts = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.dist(a, b) // post_every))
            posts += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
        for (x, y) in posts:
            zg = ground(x, y)
            m.box("wood", (x, y, zg + h / 2 - .08), (.09, .09, h + .16), bottom=False, color="#6f5a40")
        for zw in wires:
            for a, b in zip(pts, pts[1:]):
                za, zb = ground(*a) + zw, ground(*b) + zw
                m.tube("metal_dark", [(a[0], a[1], za), (b[0], b[1], zb)], .012, 4, caps=False)

def _woodpile(m, x, y, rot=0, w=1.7, d=.95, h=.95):
    """Stacked roundwood against a wall: box body + log ends facing out."""
    zg = ground(x, y)
    m.box("wood", (x, y, zg + h / 2), (w, d, h), rot=rot, color="#8a6f4d")
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    r = rng("c38_-9", "pile", x, y)
    for i in range(6):
        ox = (i % 3 - 1) * .5 + r.uniform(-.04, .04)
        oz = .22 + (i // 3) * .42 + r.uniform(-.03, .03)
        m.tube("bark", [(x - uy * (d / 2 + .02) + ux * ox, y + ux * (d / 2 + .02) + uy * ox, zg + oz),
                        (x - uy * (d / 2 - .06) + ux * ox, y + ux * (d / 2 - .06) + uy * ox, zg + oz)], .15, 6, color="#75593c")

def _clothesline(m, a, b):
    for (x, y) in (a, b):
        zg = ground(x, y)
        m.box("wood", (x, y, zg + 1.1), (.08, .08, 2.4), bottom=False, color="#6f5a40")
    za, zb = ground(*a) + 2.2, ground(*b) + 2.2
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 - .18)
    m.tube("metal", [(a[0], a[1], za), mid, (b[0], b[1], zb)], .008, 4, caps=False)

# ---------------------------------------------------------------- the details
def build(cell, m, lod):
    if lod >= 1:                                     # far away: only the ground patches, coarse
        _drape(m, "gravel", [(5941, -3399.5), (5997, -3399.5), (5997, -3371), (5941, -3371)], .08, 16)
        _drape(m, "grass_dry", [(5798.2, -3357), (5813.5, -3357), (5813.5, -3349.2), (5798.2, -3349.2)], .07, 16)
        return
    r = rng("c38_-9", "cell")
    # --- yard aprons: packed gravel around the two houses and the sheds
    _drape(m, "gravel", [(5941, -3399.5), (5997, -3399.5), (5997, -3371), (5941, -3371)], .08)
    _drape(m, "soil", [(5947, -3391.6), (5984, -3391.6), (5984, -3389), (5947, -3389)], .1)          # worn track between them
    _drape(m, "soil", [(5962, -3389), (5967, -3389), (5967, -3371.5), (5962, -3371.5)], .1)           # spur north
    # --- Зелена поляна 30: kitchen garden by the track
    _drape(m, "grass_dry", [(5798.2, -3357), (5813.5, -3357), (5813.5, -3349.2), (5798.2, -3349.2)], .07)
    _drape(m, "soil", [(5799.2, -3355.9), (5805.2, -3355.9), (5805.2, -3353.7), (5799.2, -3353.7)], .09)  # veg beds
    _drape(m, "soil", [(5806.4, -3355.9), (5812.8, -3355.9), (5812.8, -3353.7), (5806.4, -3353.7)], .09)
    _drape(m, "soil", [(5802.6, -3352.9), (5809.6, -3352.9), (5809.6, -3350.2), (5802.6, -3350.2)], .09)
    _drape(m, "soil", [(5804, -3350.2), (5806.6, -3350.2), (5806.6, -3349.2), (5804, -3349.2)], .09)       # step to the door
    _drape(m, "soil", [(5961, -3399.3), (5966.5, -3399.3), (5966.5, -3391.6), (5961, -3391.6)], .1)        # gate to the worn path
    # --- wire fences: yard south + east, garden front with a gate gap
    _fence(m, [[(5941, -3399.3), (5960.5, -3399.3)], [(5967.5, -3399.3), (5996.8, -3399.3)],
               [(5996.8, -3399.3), (5996.8, -3385.5)]])
    _fence(m, [[(5798.4, -3356.8), (5804, -3356.8)], [(5805.6, -3356.8), (5813.3, -3356.8)],
               [(5813.3, -3356.8), (5813.3, -3349.6)]], h=1.5)
    # --- yard clutter
    _woodpile(m, 5958.5, -3396.2, rot=0)
    _woodpile(m, 5982.6, -3392.5, rot=90)
    for (x, y, w, d) in ((5956, -3395.5, 4, 2), (5975, -3394, 4, 1.6), (5990, -3396, 3.5, 2.5)):      # worn dirt where wheels go
        _drape(m, "soil", [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)], .1)
    _clothesline(m, (5957.6, -3382.2), (5960.6, -3383.4))
    for (x, y, rot) in ((5944.5, -3396.5, 15), (5993.5, -3374.5, -30)):               # stray pallets
        m.box("wood", (x, y, ground(x, y) + .07), (1.2, 1.0, .14), rot=rot, color="#9a7d55")
    m.box("plastic", (5946.2, -3393.2, ground(5946.2, -3393.2) + .3), (.55, .55, .6), rot=20, color="#7d8a8c")   # water barrel

def place(cell):
    g = ground
    yield "vehicles/vaz", 5960, -3393.5, g(5960, -3393.5) + .08, 90, 1.0
    yield "vehicles/hatch", 5978.5, -3386.5, g(5978.5, -3386.5) + .08, 200, 1.0
    yield "trees/fruit", 5804, -3352.2, g(5804, -3352.2) + .06, 20, 1.0
    yield "trees/fruit", 5809.6, -3353.4, g(5809.6, -3353.4) + .06, 140, .9
    yield "trees/shrub", 5812.2, -3340.5, g(5812.2, -3340.5) + .06, 0, 1.0
    yield "trees/shrub", 5944, -3396.5, g(5944, -3396.5) + .06, 0, .8
    yield "trees/shrub", 5994.5, -3373, g(5994.5, -3373) + .06, 0, .9