"""c35_20 - the old village quarter (Poduenska / Raino Popovich / village rows).

What the shared modules leave empty here, seen in the street renders:
  * the single-floor villas and 1930s-60s houses stand on open grass with no
    walk from the door to the street (no footways reach them): a soil or paved
    strip + a concrete door pad per house;
  * the church (w259473430 "Sveta Bogородица") renders as a plain civic block:
    gen/arch/public.py only raises a dome for kind church/chapel/temple, this
    one is kind "religious" (logged in review.json). The drum, dome and cross
    are added here, standing on its flat roof;
  * the war monument (5242.4, 2564.6) stands on bare grass: kerbed flowerbed;
  * no seat anywhere near the monument or the church porch: two benches.
Sizes in metres; all positions derived from D, nothing hand-placed blind.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c35_20"
CB = sbox(5200.4, 2400.4, 5399.6, 2599.6)   # cell box, a little inside: no geometry may leave it
CHURCH = "w259473430"
MON_X, MON_Y = 5242.44, 2564.6          # "Военен паметник" node
BED_R, KERB_W, KERB_H = 2.7, 0.22, 0.30  # flowerbed radius, kerb width, kerb height
DOME_C = (5235.0, 2577.6)                # crossing of the two arms of the church
DRUM_R, DRUM_H = 2.9, 2.2                # plaster drum on the flat roof
DOME_R, DOME_H = 3.3, 2.6                # dome rises from the drum cornice
DOME_COL = "#7e938d"                     # same muted green as the roof override
PLASTER = "#e0d6c0"

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

BENCHES = (("bench_iron", 5245.9, 2561.6, 225.0),      # SE of the monument, faces it
           ("bench_iron", 5238.6, 2561.9, 42.0))       # SW of the monument
BINS = (("bin_steel", 5219.6, 2576.6),                 # church porch, west side
        ("bin_stone", 5247.6, 2567.2))                 # by the monument


def _edge_pn(b, i):
    """mid point + outward normal of ring edge i"""
    r = b["ring"]; p, q = r[i], r[(i + 1) % len(r)]
    L = math.dist(p, q) or 1.0
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    cx, cy = b["centre"]
    if nx * (cx - mx) + ny * (cy - my) < 0:
        nx, ny = -nx, -ny
    return mx, my, nx, ny


def _strip(m, mat, x, y, nx, ny, length, width, dz):
    """flat strip from (x,y) going out along (nx,ny), laid on the terrain"""
    px, py = -ny, nx
    x2, y2 = x + nx * length, y + ny * length
    poly = Polygon([(x + px * width / 2, y + py * width / 2), (x2 + px * width / 2, y2 + py * width / 2),
                    (x2 - px * width / 2, y2 - py * width / 2), (x - px * width / 2, y - py * width / 2)])
    poly = poly.intersection(CB)
    if poly.is_empty:
        return
    m.drape(mat, poly, dz, step=2.0)


def _pad(m, mat, x, y, w, d, ang, dz):
    """small concrete/soil pad, w along ang, d across it"""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    poly = Polygon([(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
                    ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])
    poly = poly.intersection(CB)
    if poly.is_empty:
        return
    m.drape(mat, poly, dz, step=2.0)


def _dome(m, z):
    """plaster drum, muted-green dome, small lantern and cross above the church roof"""
    cx, cy = DOME_C
    m.revolve("plaster", [(DRUM_R, 0.0), (DRUM_R, DRUM_H)], (cx, cy, z), sides=16, color=PLASTER)
    # four narrow window openings in the drum, dark glass
    for k in range(4):
        a = math.radians(45 + k * 90)
        ux, uy = math.cos(a), math.sin(a)
        px, py = -uy, ux
        ro = DRUM_R + .02
        m.quad("glass", (cx + ux * ro + px * .30, cy + uy * ro + py * .30, z + .7),
               (cx + ux * ro + px * .30, cy + uy * ro + py * .30, z + 1.7),
               (cx + ux * ro - px * .30, cy + uy * ro - py * .30, z + 1.7),
               (cx + ux * ro - px * .30, cy + uy * ro - py * .30, z + .7), "#2c3a42")
    m.revolve("plaster", [(DRUM_R, DRUM_H - .2), (DRUM_R + .35, DRUM_H + .1), (DRUM_R + .35, DRUM_H + .3)],
              (cx, cy, z), sides=16, color=PLASTER)                     # cornice
    prof = [(DRUM_R + .3, DRUM_H + .3)]
    for t in (.25, .5, .72, .88, 1.0):
        prof.append((max(.02, (DRUM_R + .3) * math.cos(t * math.pi / 2) * .98),
                     DRUM_H + .3 + DOME_H * math.sin(t * math.pi / 2)))
    m.revolve("roof_metal", prof, (cx, cy, z), sides=16, color=DOME_COL, smooth=True)
    m.revolve("plaster", [(.42, DRUM_H + .3 + DOME_H - .1), (.42, DRUM_H + .3 + DOME_H + .5),
                          (.02, DRUM_H + .3 + DOME_H + .7)], (cx, cy, z), sides=10, color=PLASTER)
    zc = z + DRUM_H + .3 + DOME_H + .55                                 # cross
    gold = "#8f8a5e"
    m.tube("metal", [(cx, cy, zc), (cx, cy, zc + 1.15)], .045, 6, gold)
    m.tube("metal", [(cx - .34, cy, zc + .78), (cx + .34, cy, zc + .78)], .04, 6, gold)
    m.tube("metal", [(cx - .22, cy, zc + .34), (cx + .22, cy, zc + .16)], .035, 6, gold)


def build(cell, m, lod):
    if lod > 0:
        return
    # --- door-to-street walks for the village houses
    for b in D.buildings:
        if b["cell"] != CELL or b["kind"] not in ("house", "yes") or b["levels"] > 2:
            continue
        for e in b["edges"]:
            rd = e.get("road_dist")
            if not rd or rd > 12 or e.get("party", 0) > .5:
                continue
            mx, my, nx, ny = _edge_pn(b, e["i"])[:4]
            ln = rd - 3.4                                   # stop before the carriageway
            if ln < 1.2:
                break
            r = rng(b["id"], "front")
            mat, dz = ("paving", 0.15) if r.random() < .5 else ("soil", 0.09)
            _strip(m, mat, mx, my, nx, ny, ln, 1.5, dz)
            ang = math.degrees(math.atan2(ny, nx))
            _pad(m, "concrete", mx + nx * .6, my + ny * .6, 1.2, 1.8, ang, 0.16)
            break

    # --- church drum, dome and cross over the flat roof
    cb = D.by_id[CHURCH]
    _dome(m, cb.z1 - .05)

    # --- kerbed flowerbed around the war monument
    g = ground(MON_X, MON_Y)
    ring_o = [(MON_X + BED_R * math.cos(a), MON_Y + BED_R * math.sin(a))
              for a in [2 * math.pi * i / 20 for i in range(20)]]
    ring_i = [(MON_X + (BED_R - KERB_W) * math.cos(a), MON_Y + (BED_R - KERB_W) * math.sin(a))
              for a in [2 * math.pi * i / 20 for i in range(20)]]
    m.prism("kerb", ring_o, g - .05, g + KERB_H, holes=[ring_i], top=True)
    m.drape("soil", Point(MON_X, MON_Y).buffer(BED_R - KERB_W), 0.10, step=2.0)


def place(cell):
    S = surfaces(cell)
    foot = [Polygon(b["ring"]) for b in D.buildings if b.get("cell") == cell]

    def free(x, y, clr=.3):
        p = Point(x, y)
        return not any(g.covers(p) for g in foot) and not R.in_lane(x, y, clr)

    def z_on(x, y):
        c = None
        pt = Point(x, y)
        for k in _BLOCK:
            g = S.get(k)
            if g is not None and shapely.covers(g, pt):
                return None
        for k, g in S.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                c = k
                break
        return float(ground(x, y)) + _DZ.get(c, 0.06)

    for kind, x, y, rot in BENCHES:
        if not free(x, y, .35):
            continue
        z = z_on(x, y)
        if z is None:
            continue
        rb = rng(x, y, "cellbench")
        yield "furniture/" + kind, x, y, z, rot + rb.uniform(-4, 4), .95 + .1 * rb.random()
    for kind, x, y in BINS:
        if not free(x, y, .3):
            continue
        z = z_on(x, y)
        if z is None:
            continue
        yield "furniture/" + kind, x, y, z, rng(x, y, "cellbin").uniform(0, 360), 1.0