"""c47_11 - the rail edge of the district.

Five freight tracks (two main lines, three yard leads, 1435 mm gauge) cross the cell
from the south-east; no shared ground module draws rail_rail on the ground, so the
cell draws them itself: ballast bed, wooden sleepers, rail heads (the same approach
as the tram module, standard gauge). Around them: the gravel apron and worn path of
the big warehouse on the west edge (reached from the Боян Магесник service road,
which lives in c46_11), a worn yard by the little kiosk hut, and a footpath to the
two village houses at the north-east corner.

Everything is derived from the map data (track polylines, building outlines, road
lines); nothing is placed in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, surfaces, rng
from ks.data import cell_box

X0, Y0, X1, Y1 = 7600.0, 600.0, 7800.0, 800.0
BOX = sbox(X0, Y0, X1, Y1)

# --- rails (standard gauge, the approach copied from ground/tram.py)
GAUGE = 1.435
RAIL_W = 0.07
RAIL_OFF = GAUGE / 2 + RAIL_W / 2          # rail centre from track centre: 0.7525
BED_HALF = 1.7                             # ballast half width
BALLAST_DZ = 0.14                          # bed above the grass / forest floor
SLEEP_L, SLEEP_W = 2.5, 0.24               # sleeper, long axis across the track
SLEEP_PITCH = 1.3
SLEEP_Z = 0.26                             # sleeper head above ground
RAIL_Z = 0.30                              # rail head ribbon above ground
RAIL_TINT = "#7d7469"                      # rusty web, toned head
SLEEP_BASE = (0xa2, 0x9d, 0x92)            # grey-brown timber, per-sleeper stain
RAIL_SEG = 6.0                             # sample step of the rail polylines

SOIL = ("#a89a80", "#b2a488", "#9d8f76")   # worn dirt on grass and forest floor
GRAVEL = ("#c8c2b6", "#bfb9ac", "#d0cabd")
SOIL_DZ, GRAVEL_DZ = 0.07, 0.06


def _tan(g, s):
    a, b = g.interpolate(max(0.0, s - 0.2)), g.interpolate(min(g.length, s + 0.2))
    d = np.array([b.x - a.x, b.y - a.y])
    return d / max(np.hypot(*d), 1e-9)


def _rails_for(cell, m, lod):
    """Ballast + sleepers + rail heads on every rail_rail line clipped to the cell."""
    bx = cell_box(cell)
    jobs = []
    for r in D.roads:
        if r.get("kind") != "rail_rail":
            continue
        g = LineString(r["pts"])
        if not g.intersects(bx):
            continue
        for p in shapely.get_parts(g.intersection(bx)):
            if p.geom_type == "LineString" and p.length > 4:
                jobs.append((r["id"], p))
    if not jobs:
        return
    # --- ballast bed: one union so parallel tracks merge where they are close
    bed = unary_union([p.buffer(BED_HALF, cap_style=1, join_style=1) for _, p in jobs])
    m.drape("ballast", bed, BALLAST_DZ, 4 if lod == 0 else 8)
    if lod != 0:
        return
    # --- sleepers on a pitch grid of the arc length, per-sleeper stain
    for lid, p in jobs:
        L = p.length
        for k in range(math.ceil(0.8 / SLEEP_PITCH), math.floor((L - 0.8) / SLEEP_PITCH) + 1):
            s = 0.4 + k * SLEEP_PITCH
            if s > L - 0.4:
                break
            q = p.interpolate(s)
            d = _tan(p, s)
            nrm = np.array([-d[1], d[0]])
            zt = ground(q.x, q.y) + SLEEP_Z
            zb = ground(q.x, q.y) + BALLAST_DZ - 0.02
            w, l = SLEEP_W / 2, SLEEP_L / 2
            Q = lambda a, b: (q.x + d[0] * a + nrm[0] * b, q.y + d[1] * a + nrm[1] * b)
            f = rng(lid + "#" + str(k), "slp").uniform(0.82, 1.08)
            col = "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in SLEEP_BASE)
            m.quad("wood", (*Q(-w, -l), zt), (*Q(w, -l), zt), (*Q(w, l), zt), (*Q(-w, l), zt), color=col)
            # end grain of the two heads that stick out of the ballast
            m.quad("wood", (*Q(-w, l), zt), (*Q(w, l), zt), (*Q(w, l), zb), (*Q(-w, l), zb), color=col)
            m.quad("wood", (*Q(w, -l), zt), (*Q(-w, -l), zt), (*Q(-w, -l), zb), (*Q(w, -l), zb), color=col)
    # --- rail heads: flat dark strips at +/- RAIL_OFF, sampled every RAIL_SEG
    for lid, p in jobs:
        n = max(2, int(p.length / RAIL_SEG) + 1)
        pts = [p.interpolate(s) for s in np.linspace(0, p.length, n)]
        pts = [(q.x, q.y) for q in pts]
        z = lambda xs, ys: ground(xs, ys) + RAIL_Z
        for sgn in (1, -1):
            m.ribbon("rail", pts, RAIL_W, z, offset=sgn * RAIL_OFF, color=RAIL_TINT)


def _strip(m, pts, w, dz, step, tints, key):
    """A worn strip along a polyline of (x, y) points, rounded ends."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil" if tints is SOIL else "gravel", g, dz=dz, step=step,
            color=rng(key, "tint").choice(tints))


def build(cell, m, lod):
    _rails_for(cell, m, lod)
    r = rng(cell, "detail")

    # --- warehouse w306128025 (7601,602)-(7645,625): gravel apron along its south
    # edge and a worn path east from the Боян Магесник road (drawn to x=7599 in c46_11)
    wh = shapely.Polygon([(7601, 602), (7612, 601), (7613, 615), (7644, 613), (7645, 622), (7603, 625)])
    apron = LineString([(7644.0, 624.5), (7603.5, 627.3)]).buffer(2.2, cap_style=1)
    apron = apron.difference(wh.buffer(0.3))
    m.drape("gravel", apron, GRAVEL_DZ, 4, color=r.choice(GRAVEL))
    # the worn path continues from the Боян Магесник road (c46_11 draws its half up
    # to x=7598.8); the two halves meet across the cell seam with a short grass break
    _strip(m, [(7600.3, 619.0), (7601.2, 622.5), (7602.3, 625.2)], 2.4, SOIL_DZ, 2, SOIL, "wh-path")
    # a couple of bollards at the apron mouth keep trucks off the worn grass
    for x, y in ((7602.6, 630.0), (7607.0, 628.2)):
        z0 = ground(x, y)
        m.tube("metal_dark", [(x, y, z0 - 0.05), (x, y, z0 + 0.85)], 0.09, 6, color="#6f7370")
        m.tube("metal_dark", [(x, y, z0 + 0.62), (x, y, z0 + 0.72)], 0.11, 6, color="#b9bdb6")

    # --- kiosk hut w413035179 (7627,722)-(7637,732): worn yard around it
    ks_ = shapely.Polygon([(7627, 726), (7631, 722), (7637, 728), (7633, 732)])
    yard = sbox(7621.5, 716.5, 7642.5, 737.5).difference(ks_.buffer(0.4))
    m.drape("gravel", yard, GRAVEL_DZ, 4, color=r.choice(GRAVEL))

    # --- village houses at the NE corner: footpath from the unclassified road
    # (w221397680 passes 7772.6,788.1 -> 7786.6,770.6); the houses themselves live
    # half in the next cell, so the path stops at the cell edge
    _strip(m, [(7773.5, 787.5), (7790.0, 786.5)], 1.7, SOIL_DZ, 2, SOIL, "ne-path")
    _strip(m, [(7786.0, 771.5), (7791.0, 779.0)], 1.5, SOIL_DZ, 2, SOIL, "ne-path2")


def place(cell):
    r = rng(cell, "place")
    # bins and shrubs by the kiosk hut
    yield "furniture/bin_steel", 7630.0, 734.5, ground(7630.0, 734.5) + 0.05, 40, 1.0
    for x, y in ((7623.0, 719.0), (7640.5, 735.0), (7624.0, 734.5)):
        yield "trees/shrub", x, y, ground(x, y) + 0.05, r.uniform(0, 360), r.uniform(0.8, 1.2)
    # shrubs along the NE footpath
    for x, y in ((7778.0, 790.0), (7785.5, 782.5), (7788.5, 791.5)):
        yield "trees/shrub", x, y, ground(x, y) + 0.05, r.uniform(0, 360), r.uniform(0.9, 1.4)
    # one shrub by the warehouse apron, out of the truck turning space
    yield "trees/shrub_b", 7605.5, 628.5, ground(7605.5, 628.5) + 0.05, 120, 1.1