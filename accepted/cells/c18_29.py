"""c18_29 - the north side of бул. Княгиня Мария Луиза: a fringe of low houses, a garage row and
the railway yard edge. No pavements at all here - just service roads, worn dirt tracks between the
gates and yards, clotheslines and one timber fence.

Hand-built details the data-driven modules do not cover:
  * worn gravel paths (2 m wide, 9 cm above terrain so they clear the yard mosaic) computed from
    the real building rings to the nearest service road; a track is dropped when it would cross
    another building, another road or the railway
  * 3 clotheslines: 2 timber posts, a sagging wire, 1-2 muted fabric sheets
  * a low timber fence with a gate gap round the garage yard at m2186924228
  * a few trash bags by the garages (no waste_disposal point is mapped in this cell)
Standalone: nothing is imported from other gen/cells files.
"""
import math
from shapely.geometry import Point, LineString, Polygon
from shapely.geometry import box as sbox
from ks import Mesh, Wall, D, ground, rng, surfaces

# ------------------------------------------------------------------ constants (m)
# houses, sheds and garages south of the railway that need a door-to-road track
PATH_TARGETS = ("m2183824256", "w1425787531", "w1425787534", "m2186924228", "w166928049",
                "w1425787535", "m2199024227", "w1425787538", "w1425787536", "w1425787537",
                "w1425787539", "w1425787533", "w1425787532", "w166923814", "w166921834")
PATH_W = 2.0                     # track width
PATH_DZ = .09                    # above terrain: over the yard mosaic (max .06) and the asphalt patches
PATH_COL = "#a99d85"             # worn earth over the gravel material
# clotheslines: post a -> post b
LINES = [((1993.2, 4219.8), (2001.2, 4216.0), 2),    # south yard of the long shed m2199024227
         ((1861.0, 4245.0), (1869.0, 4245.0), 2),    # south of w1425787534
         ((1847.0, 4252.8), (1847.0, 4258.2), 1)]    # east pocket of m2183824256
FABRIC = ("#93a0a8", "#b5a98f", "#8f9a86", "#a89391")   # faded sheets, never bright
FENCE = dict(x=1864.8, y0=4221.5, y1=4236.0, gate=(4226.8, 4229.2))   # garage-yard fence, gate on the track
POST_H = 1.9                     # clothesline post height
WIRE_Z = 1.72                    # wire height above the posts' ground
SAG = .22                        # wire sag in the middle
WOOD = "#8a6a42"
DARK = "#3a3d40"

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "flowerbed": .06,
       "bare": .02, "path_unpaved": .02}

def _pad(cell, x, y):
    g = ground(x, y)
    try:
        S = surfaces(cell)
        for k, v in _DZ.items():
            s = S.get(k)
            if s is not None and s.covers(Point(x, y)):
                return g + v
    except Exception:
        pass
    return g + .06

# ------------------------------------------------------------------ worn paths
def _roads_near(cell):
    bx = sbox(*D.cells[cell]["bounds"])
    out = []
    for r in D.roads:
        if r["kind"] != "service":
            continue
        g = LineString(r["pts"])
        if g.intersects(bx):
            out.append((g, r["width"]))
    return out

def _track(bid, roads, polys, rail):
    """A 2 m dirt track from the building ring to the nearest service road, or None."""
    b = D.by_id[bid]
    poly = b.poly()
    if poly.is_empty:
        return None
    c = poly.centroid
    cands = []
    for g, w in roads:
        s = g.project(c)
        p = g.interpolate(s)
        cands.append((g.distance(c), g, p, w))
    cands.sort(key=lambda t: t[0])
    for _d, g, p, w in cands[:3]:
        if poly.contains(p):
            continue                                # the road runs through this building: no track needed
        q = poly.exterior.interpolate(poly.exterior.project(p))
        if q.distance(p) < w / 2 + 1.1:
            continue                                # the building stands on the road edge already
        ux, uy = (q.x - p.x) / q.distance(p), (q.y - p.y) / q.distance(p)
        a = (q.x + ux * .25, q.y + uy * .25)        # start just off the wall
        e = (p.x + ux * (w / 2 + .15), p.y + uy * (w / 2 + .15))   # stop at the road edge
        L = math.dist(a, e)
        if L < 1.5 or L > 45:
            continue
        strip = LineString([a, e]).buffer(PATH_W / 2, cap_style=2)
        if strip.intersection(rail).area > 1:
            continue
        bad = False
        for bid2, poly2 in polys:
            if bid2 != bid and strip.intersection(poly2.buffer(-.3)).area > 1.5:
                bad = True; break
        if bad:
            continue
        for g2, _w2 in roads:
            if g2 is not g and strip.intersection(g2).length > 2:
                bad = True; break
        if not bad:
            return strip
    return None

def _paths(cell, m, lod):
    roads = _roads_near(cell)
    if not roads:
        return
    bx = sbox(*D.cells[cell]["bounds"]).buffer(30)
    polys = [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(bx)]
    rail = Polygon()
    for a in D.areas:
        t = a["tags"] or {}
        if (t.get("landuse") == "railway") and Polygon(a["ring"]).intersects(bx):
            rail = rail.union(Polygon(a["ring"], a.get("holes") or ()))
    step = 2 if lod == 0 else 6
    for bid in PATH_TARGETS:
        try:
            strip = _track(bid, roads, polys, rail)
        except Exception:
            strip = None
        if strip is None or strip.is_empty:
            continue
        r = rng(bid, "track")
        m.drape("gravel", strip, dz=PATH_DZ, step=step,
                color=r.choice((PATH_COL, "#b2a68d", "#9d9179")))

# ------------------------------------------------------------------ clotheslines
def _line(m, a, b, n_sheets, lod):
    (x0, y0), (x1, y1) = a, b
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, WOOD)
    if lod:
        return
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    m.tube("metal_dark", [(x0, y0, z0 + WIRE_Z), ((x0 + x1) / 2, (y0 + y1) / 2, zm + WIRE_Z - SAG),
                          (x1, y1, z1 + WIRE_Z)], .012, 4, DARK)
    r = rng(x0, y0, "laundry")
    for i in range(n_sheets):
        t = (i + 1) / (n_sheets + 1)
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pz = z0 + (z1 - z0) * t + WIRE_Z - SAG * (1 - abs(2 * t - 1))
        wdt = r.uniform(.9, 1.4)
        hgt = r.uniform(.75, 1.05)
        col = FABRIC[r.randrange(len(FABRIC))]
        m.quad("fabric", (px - ux * wdt / 2, py - uy * wdt / 2, pz - .03),
               (px + ux * wdt / 2, py + uy * wdt / 2, pz - .03),
               (px + ux * wdt / 2, py + uy * wdt / 2, pz - .03 - hgt),
               (px - ux * wdt / 2, py - uy * wdt / 2, pz - .03 - hgt), col)

# ------------------------------------------------------------------ garage fence
def _fence(m, lod):
    if lod:
        return
    f = FENCE
    x = f["x"]
    segs = ((f["y0"], f["gate"][0]), (f["gate"][1], f["y1"]))
    zs = {}
    for yy in (f["y0"], f["gate"][0], f["gate"][1], f["y1"]):
        zs[yy] = ground(x, yy)
        m.box("wood", (x, yy, zs[yy] + .55), (.09, .09, 1.1), color=WOOD)
    for a, b in segs:
        for zz in (.42, .82):
            m.tube("wood", [(x, a, zs[a] + zz), (x, b, zs[b] + zz)], .035, 4, WOOD)

# ------------------------------------------------------------------ build / place
def build(cell, m, lod):
    _paths(cell, m, lod)
    for a, b, n in LINES:
        _line(m, a, b, n, lod)
    _fence(m, lod)

def place(cell):
    # trash bags by the garage row (the garage at m2186924228, x 1865.7-1872.5, y 4220.2-4235.7)
    yield "furniture/trashbag", 1874.5, 4230.5, _pad("c18_29", 1874.5, 4230.5), 35.0, 0.95
    yield "furniture/trashbag", 1875.6, 4231.9, _pad("c18_29", 1875.6, 4231.9), 210.0, 0.85
    yield "furniture/trashbag", 1848.2, 4246.0, _pad("c18_29", 1848.2, 4246.0), 130.0, 0.9