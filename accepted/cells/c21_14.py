"""c21_14 — the NDK quarter north of the palace of culture: street-level detail the
map-driven modules do not cover.

lod 0 only:
  * cafe terrace on the mapped leisure=outdoor_seating patch (tables, chairs,
    parasols, planters) at 2508..2514, 1358..1364.5;
  * ticket vending machines at the three metro-entrance clusters (6 mapped
    amenity=vending_machine points) and 3 ATM kiosks;
  * a canopy over the covered bicycle parking (mapped point sits in the
    carriageway, so it stands at the push-out spot on the yard);
  * worn dirt footpath + benches + bin in the two open yard courts (SW strip
    2436..2448, 1208..1236 east of the 60s blocks and NE block 2565..2590, 1368..1385).
place(): a few extra benches / bins / young trees where the map has none.
Nothing is placed inside a traffic lane (ks.roads guards)."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------- constants
DZ_PAVE, DZ_YARD, DZ_DIRT = 0.13, 0.06, 0.02      # ground classes, docs/CONTRACT.md

CAFE = (2507.5, 1358.0, 2514.2, 1364.5)           # mapped outdoor_seating patch
TABLE_R, TABLE_H = 0.36, 0.74                     # round cafe table
CHAIR_W, CHAIR_SEAT = 0.38, 0.45
PARASOL_R, PARASOL_H = 1.30, 2.40
PARASOL_COL = ("#8a4a3a", "#57683f")              # muted rust / olive canvas

TICKET = [(2485.1, 1256.2, 180.), (2486.2, 1255.9, 180.),      # x, y, facing deg (front normal)
          (2500.7, 1248.4, 0.), (2500.7, 1250.8, 0.),
          (2496.4, 1291.2, 90.), (2497.5, 1291.1, 90.)]
TICKET_W, TICKET_D, TICKET_H = 0.82, 0.56, 1.95

ATM = [(2518.4, 1309.8, 180.), (2503.5, 1224.2, 90.), (2588.6, 1279.2, 180.)]
ATM_W, ATM_D, ATM_H = 0.92, 0.72, 2.20

BIKE_PORT = (2506.9, 1275.1)                      # mapped covered=yes point (in the lane!)
PORT_L, PORT_W, PORT_H = 4.2, 2.3, 2.55

SW_COURT = [(2438., 1210.), (2438., 1222.), (2443., 1230.)]   # strip east of the two 60s blocks
NE_COURT = [(2566., 1372.), (2574., 1374.5), (2582., 1377.5), (2589., 1379.)]

# ---------------------------------------------------------------- helpers
def _zone(cell, x, y):
    """Ground class under a point, from the cell's non-overlapping surfaces."""
    p = Point(x, y)
    for cls in ("pavement", "path_paved", "steps", "carriageway"):
        g = surfaces(cell).get(cls)
        if g is not None and g.contains(p):
            return cls
    for cls in ("yard", "grass", "wood", "bare"):
        g = surfaces(cell).get(cls)
        if g is not None and g.contains(p):
            return cls
    return None


def _dz(cell, x, y):
    c = _zone(cell, x, y)
    if c in ("pavement", "path_paved", "steps"):
        return DZ_PAVE
    if c in ("yard", "grass", "wood", "bare"):
        return DZ_YARD
    return DZ_DIRT


def _free(x, y, margin=.35):
    return not R.in_lane(x, y, margin)


def _rot(front_deg):
    """mesh boxes are built with their front on +x; this is just identity help."""
    return front_deg


# ---------------------------------------------------------------- pieces
def _table(m, x, y, z, r, col_top="#8a7458"):
    m.tube("metal_dark", [(x, y, z - .02), (x, y, z + TABLE_H - .04)], .045, 6, "#3c4045")
    m.revolve("metal_dark", [(0., TABLE_H - .05), (TABLE_R, TABLE_H - .02), (TABLE_R, TABLE_H), (0., TABLE_H + .02)],
              (x, y, z), 12, "#4a4e52")


def _chair(m, x, y, z, a, col="#6a6f66"):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    # seat
    m.box("plastic", (x, y, z + CHAIR_SEAT), (CHAIR_W, CHAIR_W, .05), a, col, bottom=False)
    # single post + foot cross
    m.box("metal_dark", (x, y, z + CHAIR_SEAT / 2), (.06, .06, CHAIR_SEAT), a, "#3c4045", bottom=False)
    m.box("metal_dark", (x, y, z + .02), (CHAIR_W * .8, .05, .04), a, "#3c4045", bottom=False)
    # back: on the -front side
    bx, by = x - ca * CHAIR_W * .46, y - sa * CHAIR_W * .46
    m.box("plastic", (bx, by, z + CHAIR_SEAT + .21), (.05, CHAIR_W, .40), a, col, bottom=False)


def _parasol(m, x, y, z, r, col):
    m.tube("wood", [(x, y, z - .02), (x, y, z + PARASOL_H)], .028, 6, "#7a6a52")
    m.revolve("fabric", [(PARASOL_R, PARASOL_H - .52), (PARASOL_R * .55, PARASOL_H - .18), (0., PARASOL_H)],
              (x, y, z), 8, col, smooth=False)
    m.tube("metal_dark", [(x, y, z + PARASOL_H), (x, y, z + PARASOL_H + .12)], .02, 5, "#3c4045")


def _planter(m, x, y, z, a, r):
    m.box("concrete", (x, y, z + .24), (1.25, .42, .48), a, "#a9a49a", bottom=False)
    m.box("hedge", (x, y, z + .62), (1.15, .34, .38), a, "#4c5c39", bottom=False)


def _cafe(cell, m):
    x0, y0, x1, y1 = CAFE
    z = ground((x0 + x1) / 2, (y0 + y1) / 2) + DZ_PAVE
    r = rng("c21_14", "cafe")
    tables = [(2509.3, 1359.9), (2512.5, 1360.3), (2509.5, 1362.9), (2512.7, 1363.1)]
    for i, (tx, ty) in enumerate(tables):
        tx += r.uniform(-.15, .15); ty += r.uniform(-.15, .15)
        if not (x0 + .8 < tx < x1 - .8 and y0 + .8 < ty < y1 - .8):
            continue
        _table(m, tx, ty, z, r)
        n = 3 if r.random() < .7 else 2
        base = r.uniform(0, 360)
        for k in range(n):
            a = base + k * 360. / n + r.uniform(-12, 12)
            cx = tx + math.cos(math.radians(a)) * .72
            cy = ty + math.sin(math.radians(a)) * .72
            _chair(m, cx, cy, z, a + 180.)
        if i % 2 == 0:                                          # parasol over every other table
            _parasol(m, tx + .12, ty - .1, z, r, PARASOL_COL[i // 2 % 2])
    _planter(m, 2508.6, y1 - .35, z, 0., r)
    _planter(m, 2513.1, y1 - .35, z, 0., r)


def _ticket_machine(m, x, y, z, a, r):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    body = "#454c53"
    m.box("metal", (x, y, z + TICKET_H / 2), (TICKET_D, TICKET_W, TICKET_H), a, body, bottom=False)
    # screen + keypad on the front face (+local x)
    fx, fy = x + ca * (TICKET_D / 2 + .012), y + sa * (TICKET_D / 2 + .012)
    m.box("glass", (fx, fy, z + 1.32), (.024, TICKET_W * .62, .46), a, "#12181d", bottom=False)
    m.box("plastic", (fx, fy, z + .95), (.02, TICKET_W * .5, .16), a, "#2c3136", bottom=False)
    m.box("sign", (fx, fy, z + 1.78), (.02, TICKET_W * .8, .22), a, "#274d63", bottom=False)
    # visor over the screen
    m.box("metal", (x + ca * (TICKET_D / 2 + .07), y + sa * (TICKET_D / 2 + .07), z + 1.62),
          (.16, TICKET_W * .8, .03), a, "#3a4046", bottom=False)


def _atm(m, x, y, z, a, r):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    m.box("concrete", (x, y, z + .06), (ATM_D + .1, ATM_W + .1, .12), a, "#9d988e", bottom=False)
    m.box("plaster", (x, y, z + .12 + (ATM_H - .12) / 2), (ATM_D, ATM_W, ATM_H - .12), a, "#c9c2b4", bottom=False)
    fx, fy = x + ca * (ATM_D / 2 + .012), y + sa * (ATM_D / 2 + .012)
    m.box("glass", (fx, fy, z + 1.42), (.024, ATM_W * .6, .44), a, "#141a20", bottom=False)
    m.box("plastic", (fx, fy, z + 1.02), (.02, ATM_W * .45, .14), a, "#33383d", bottom=False)
    m.box("metal_dark", (x, y, z + ATM_H + .03), (ATM_D + .16, ATM_W + .16, .06), a, "#565b60", bottom=False)


def _bike_port(m):
    # the mapped covered point (2506.9, 1275.1) sits in the carriageway; the shelter
    # stands on the yard strip just south of it, long axis E-W like the racks.
    x, y = 2506.0, 1267.0
    a = 8.                                     # a touch off square, like everything else
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    posts = [(x + ca * su * (PORT_L / 2 - .25) - sa * sv * (PORT_W / 2 - .2),
              y + sa * su * (PORT_L / 2 - .25) + ca * sv * (PORT_W / 2 - .2))
             for su in (-1, 1) for sv in (-1, 1)]
    if R.in_lane(x, y, .3) or any(R.in_lane(px, py, .12) for px, py in posts):
        return
    z = ground(x, y) + DZ_YARD
    for px, py in posts:
        m.tube("metal_dark", [(px, py, z - .05), (px, py, z + PORT_H)], .075, 6, "#4a4f54")
    # slightly warped mono-pitch roof
    m.sweep("roof_metal", [(-PORT_W / 2, 0.), (PORT_W / 2, .10)],
            [(x - ca * PORT_L / 2, y - sa * PORT_L / 2), (x + ca * PORT_L / 2, y + sa * PORT_L / 2)],
            z=z + PORT_H, color="#596059")
    for su in (-1, 1):                          # end beams
        px = x + ca * su * (PORT_L / 2 - .25); py = y + sa * su * (PORT_L / 2 - .25)
        m.box("metal_dark", (px, py, z + PORT_H - .06), (.09, PORT_W - .3, .12), a, "#4a4f54", bottom=False)
    for sv in (-1, 1):                          # fascia along both long eaves
        px = x - sa * sv * (PORT_W / 2); py = y + ca * sv * (PORT_W / 2)
        m.box("metal_dark", (px, py, z + PORT_H + .02), (PORT_L + .06, .05, .14), a, "#464b50", bottom=False)



def _court_path(m, pts, w=1.5):
    """Worn dirt footpath across a yard, draped on the terrain (0.10 = over the
    +0.06 grass drape, under the +0.13 pavement)."""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    line = shapely.intersection(line, shapely.buffer(shapely.MultiPoint(pts), 14., join_style=1))
    m.drape("soil", line, 0.10, 2.0, "#97866d")


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    if lod:
        return                                            # lod 1/2: nothing extra
    _cafe(cell, m)
    r = rng("c21_14", "machine")
    for x, y, a in TICKET:
        if not _free(x, y, .45):
            continue
        _ticket_machine(m, x, y, ground(x, y) + _dz(cell, x, y), a, r)
    for x, y, a in ATM:
        if not _free(x, y, .45):
            continue
        _atm(m, x, y, ground(x, y) + _dz(cell, x, y), a, r)
    _bike_port(m)
    _court_path(m, SW_COURT)
    _court_path(m, NE_COURT, 1.3)


def place(cell):
    """Extra furniture where the map has none (own lane guard: place() is not filtered)."""
    spots = [   # name, x, y, rot, what it is
        ("furniture/bench", 2439.5, 1214.5, 180., "bench in the SW yard"),
        ("furniture/bench", 2439.5, 1226.0, 180., "bench in the SW yard"),
        ("furniture/bin_steel", 2437.8, 1221.0, 0., "bin by the SW path"),
        ("furniture/bench", 2573.0, 1373.0, 200., "bench in the NE court"),
        ("furniture/bench", 2581.0, 1377.0, 20., "bench in the NE court"),
        ("furniture/bin_steel", 2577.5, 1374.5, 0., "bin in the NE court"),
        ("trees/lime", 2445.5, 1218.5, 0., "young lime, SW yard"),
        ("trees/maple", 2440.5, 1234.5, 0., "young maple, SW yard"),
    ]
    for name, x, y, rot, _why in spots:
        if not _free(x, y, .4):
            continue
        z = ground(x, y) + DZ_YARD
        sc = .8 if name.startswith("trees/") else 1.0
        yield name, x, y, z, rot, sc