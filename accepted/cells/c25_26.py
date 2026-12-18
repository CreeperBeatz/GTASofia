"""c25_26: the locomotive-depot rail yard (Krasno Selo west): many rail tracks, switches and
level crossings on huge paved industrial aprons between a few low sheds and the depot office.
Cell details: worn dirt tracks between the sheds, ballast spill along the rails, oil stains
at the shed doors, a stack of used sleepers and a bundle of scrapped rail by the switches.
Standalone on purpose: no imports from other gen/cells files."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, cell_box

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = .7           # worn track, half-width
STAIN_R = (.5, 1.4)   # oil stain radii
SLEEPER = (2.5, .26, .14)     # used sleeper stack
RAIL_LEN = 6.0        # scrapped rail bundle length

def _clip(g, bx):
    """Geometry strictly inside the cell box (checker allows +2 m, we keep it at 0)."""
    q = g.intersection(bx)
    return q if not q.is_empty else None

def _worn(m, pts, dz, rr, mat="gravel", color="#ccc9c0"):
    """A trodden dirt track: overlapping buffers along a polyline, slight width wobble."""
    parts = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        n = max(2, int(math.dist(a, b) / 3))
        wob = [(a[0] + (b[0] - a[0]) * f + rr.uniform(-.25, .25),
                a[1] + (b[1] - a[1]) * f + rr.uniform(-.25, .25)) for f in
               [j / n for j in range(n + 1)]]
        parts.append(LineString(wob).buffer(PATH_W * rr.uniform(.7, 1.2), resolution=4))
    g = shapely.union_all(parts)
    if m: m.drape(mat, g, dz, 2.0, color)

def _stain(m, x, y, rr, bx):
    r = rr.uniform(*STAIN_R)
    g = Point(x, y).buffer(r * rr.uniform(.7, 1.3), resolution=6)
    g = _clip(g, bx)
    if g: m.drape("asphalt_old", g, .035, 2.0, "#4f4b44")

def _sleepers(m, x, y, rot, rr):
    """A stack of oil-darkened sleepers lying on the ground."""
    z = ground(x, y)
    L, W, H = SLEEPER
    for i in range(rr.randrange(3, 7)):
        m.box("wood", (x + rr.uniform(-.06, .06), y + rr.uniform(-.06, .06), z + H / 2 + i * H),
              (L, W, H), rot + rr.uniform(-3, 3), "#6e6152")

def _rail_bundle(m, x, y, rot, rr):
    """Scrapped rail: 4 lengths of old rail lying side by side."""
    z = ground(x, y)
    for i in range(4):
        ox, oy = (i % 2) * .12 - .06, (i // 2) * .10 - .05
        m.box("rail", (x + ox, y + oy, z + .07), (RAIL_LEN, .07, .14), rot, "#7a6a58")

def build(cell, m, lod):
    bx = cell_box(cell)
    rr = rng(cell, "detail")
    if lod > 1: return
    dz_path = .07

    # worn dirt tracks trodden between the sheds and the rail fence
    _worn(m, [(3272, 3757), (3262, 3748), (3250, 3740), (3243, 3730)], dz_path, rr)
    _worn(m, [(3388, 3655), (3376, 3650), (3366, 3649), (3356, 3652)], dz_path, rr)
    if lod == 0:
        _worn(m, [(3300, 3700), (3312, 3706), (3326, 3712)], dz_path, rr)

        # ballast spill: worn gravel strips hugging the rail tracks
        cross = [(3396, 3640), (3326, 3745), (3319, 3760)]   # level crossings: keep clear
        for r in D.in_cell("roads", cell):
            if r.get("kind") != "rail_rail" or len(r["pts"]) < 2: continue
            if rr.random() < .45: continue
            line = LineString(r["pts"])
            if any(line.distance(Point(c)) < 8 for c in cross): continue
            g = _clip(line.buffer(1.0, resolution=3), bx)
            if g: m.drape("gravel", g, .03, 2.0, "#cfc8ba")

        # oil stains at the shed doors along the service road
        for x, y in ((3390, 3657), (3360, 3688), (3366, 3704), (3274, 3762), (3236, 3722)):
            _stain(m, x, y, rr, bx)

        # used sleepers and scrapped rail by the switches
        _sleepers(m, 3362, 3743, 24, rr)
        _sleepers(m, 3312, 3729, 90, rr)
        _rail_bundle(m, 3364, 3741, 24, rr)

def place(cell):
    z = lambda x, y: float(ground(x, y)) + .02
    yield "furniture/container", 3348.5, 3701.5, z(3348.5, 3701.5), 32, 1.0
    yield "furniture/trashbag", 3350.2, 3700.4, z(3350.2, 3700.4), 0, .9
    yield "furniture/trashbag", 3346.8, 3703.2, z(3346.8, 3703.2), 0, 1.0