"""c35_22 - kv. Hadschi Dimitar: 1961-63 four-floor brick co-op rows along
Острово (бл. 169-174), the 1984 panel бл. 138 and бл. 57А, shops on
Тодорини кукли.

What the shared modules leave empty here, seen in the street renders:
  * the staircase entrances of the brick rows and of бл. 138 open onto grass
    or paving with no door pad and no walk: concrete pads + worn dirt walks;
  * the mapped mural on бл. 57А (artwork node 5201.6, 2921.0) is drawn by no
    module: a muted geometric "стенопис" panel on the west half of the north
    wall (the staircase entrance owns the middle), a paved apron under it and
    a bench facing it;
  * no bench nodes are mapped in the whole cell: two more along Острово by
    the бл. 171 staircases;
  * bins only where people queue (block entrances); the mapped recycling
    containers and bus-stop bins are placed by the furniture module.
Sizes in metres, positions from D.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

CELL = "c35_22"
CB = sbox(5200.4, 2800.4, 5399.6, 2999.6)   # cell box, a little inside: no geometry may leave it
ROWS = ("w23179836", "w166928685", "w23179850", "w166928268")   # 172, 171, 173, 138
HOUSE = "w315556641"

MURAL_U0, MURAL_W = 1.4, 4.8               # along the north wall of бл. 57А, from its E corner;
                                           # the mapped node sits at u~8.3 but the auto staircase
                                           # owns that spot, and u>9.3 leaves the cell (x<5200.4)
MURAL_Z0, MURAL_H = 0.35, 5.0              # above ground
MURAL_COLS = ("#77878e", "#a89f8a", "#6d5f52", "#b9c0ae", "#8a7f6a")   # muted steno fields

PAD_W, PAD_D = 2.4, 1.6                     # stair door pad
WALK_W, WALK_DZ = 1.2, 0.09

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

BENCHES = (("bench_iron", 5206.1, 2925.0, 270.0),   # faces the mural on бл. 57А
           ("bench", 5308.0, 2915.0, -60.0),         # Острово, by бл. 171 stair 1
           ("bench", 5344.4, 2932.6, -60.0))         # Острово, by бл. 171 stair 3
BINS = (("bin_steel", 5330.5, 2992.5),               # бл. 138 stair
        ("bin_stone", 5244.3, 2920.2),               # бл. 173 stair
        ("bin_steel", 5265.0, 2888.0))               # бл. 172 stair, middle


def _ent(b, e):
    r = b["ring"]; i = e["edge"]; p, q = r[i], r[(i + 1) % len(r)]
    L = math.dist(p, q) or 1.0
    t = min(max(e.get("at", 0.0), 0.0), L) / L
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    cx, cy = b["centre"]
    if nx * (cx - x) + ny * (cy - y) < 0:
        nx, ny = -nx, -ny
    return x, y, nx, ny


def _edge_pn(b, i):
    r = b["ring"]; p, q = r[i], r[(i + 1) % len(r)]
    L = math.dist(p, q) or 1.0
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    cx, cy = b["centre"]
    if nx * (cx - mx) + ny * (cy - my) < 0:
        nx, ny = -nx, -ny
    return mx, my, nx, ny


def _pad(m, mat, x, y, w, d, ang, dz):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    poly = Polygon([(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
                    ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])
    poly = poly.intersection(CB)
    if poly.is_empty:
        return
    m.drape(mat, poly, dz, step=2.0)


def _strip(m, mat, x, y, nx, ny, length, width, dz):
    px, py = -ny, nx
    x2, y2 = x + nx * length, y + ny * length
    poly = Polygon([(x + px * width / 2, y + py * width / 2), (x2 + px * width / 2, y2 + py * width / 2),
                    (x2 - px * width / 2, y2 - py * width / 2), (x - px * width / 2, y - py * width / 2)])
    poly = poly.intersection(CB)
    if poly.is_empty:
        return
    m.drape(mat, poly, dz, step=2.0)


def build(cell, m, lod):
    if lod > 0:
        return
    # --- stair pads and worn walks along the brick rows and бл. 138
    for bid in ROWS:
        b = D.by_id[bid]
        for e in b.get("entrances", []):
            x, y, nx, ny = _ent(b, e)
            ang = math.degrees(math.atan2(ny, nx))
            _pad(m, "concrete", x + nx * 1.0, y + ny * 1.0, PAD_D, PAD_W, ang, 0.15)
            r = rng(bid + str(e.get("at", 0)), "walk")
            _strip(m, "soil", x + nx * 1.8, y + ny * 1.8, nx, ny, r.uniform(4.0, 8.0), WALK_W, WALK_DZ)

    # --- the old house on Острово: door pad and walk like the rest
    b = D.by_id[HOUSE]
    for e in b["edges"]:
        rd = e.get("road_dist")
        if not rd or rd > 12 or e.get("party", 0) > .5:
            continue
        mx, my, nx, ny = _edge_pn(b, e["i"])
        ang = math.degrees(math.atan2(ny, nx))
        _pad(m, "concrete", mx + nx * .6, my + ny * .6, 1.8, 1.2, ang, 0.16)
        _strip(m, "soil", mx + nx * 1.2, my + ny * 1.2, nx, ny, max(1.5, rd - 3.6), 1.4, WALK_DZ)
        break

    # --- the mapped mural on бл. 57А: no module draws artwork nodes, so paint it
    #     here - flat colour fields on the wall plane, 6 cm out to avoid z-fighting.
    #     North wall = ring edge r[2]->r[3] (counter-clockwise, faces north);
    #     the auto staircase sits at u~8.2, the mural starts west of it.
    b = D.by_id["w23179843"]
    p, q = b["ring"][2], b["ring"][3]
    w = Wall(p, q, 0, 1)
    g = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    fw = MURAL_W / len(MURAL_COLS)
    for i, col in enumerate(MURAL_COLS):
        u0 = MURAL_U0 + i * fw
        seg = w.sub(u0 + .02, u0 + fw - .02, g + MURAL_Z0, g + MURAL_Z0 + MURAL_H, n=.06)
        m.wall("plaster", seg, color=col)

    # --- paved apron under the mural (wall faces north); kept inside
    #     the cell box: the cell edge runs at x = 5200, the mural at 5206
    _pad(m, "paving", 5206.1, 2921.8, 4.6, 2.6, 0.0, 0.15)


def place(cell):
    S = surfaces(cell)
    foot = [Polygon(b["ring"]) for b in D.buildings if b.get("cell") == cell]

    def free(x, y, clr=.3):
        p = Point(x, y)
        if any(g.covers(p) for g in foot) or R.in_lane(x, y, clr):
            return False
        pt = Point(x, y)
        for k in _BLOCK:
            g = S.get(k)
            if g is not None and shapely.covers(g, pt):
                return False
        return True

    def z_on(x, y):
        pt = Point(x, y)
        c = None
        for k, g in S.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                c = k
                break
        return float(ground(x, y)) + _DZ.get(c, 0.06)

    for kind, x, y, rot in BENCHES:
        if not free(x, y, .35):
            continue
        rb = rng(x, y, "cellbench")
        yield "furniture/" + kind, x, y, z_on(x, y), rot + rb.uniform(-4, 4), .95 + .1 * rb.random()
    for kind, x, y in BINS:
        if not free(x, y, .3):
            continue
        yield "furniture/" + kind, x, y, z_on(x, y), rng(x, y, "cellbin").uniform(0, 360), 1.0