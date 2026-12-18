"""c-3_-8 (Boyana NW, around Църковна / Беловодски път / Иваница Данчев): village streets.

What the generic modules leave empty, filled here:
 - worn dirt paths from the front door across the yard to the pavement (the routes people really take),
 - clothes lines, small fenced flower beds and vegetable ridges in the side yards,
 - the terrace of the cafe "Бояна" (tables via place(), parasols and menu here),
 - parcel lockers (the data names two) and bins at the corner market on Иваница Данчев,
 - a couple of benches on the pavement by the parking strip.
Standalone on purpose: no imports from other cell files."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PATH_W = (0.85, 1.2)                       # worn path width, m
SOIL_TINT = [None, "#e6e0d2", "#d8d2c4", "#cec8ba"]     # vertex tints only darken the soil texture
CLOTH = ["#c8c2b4", "#8a99a6", "#b36a5a", "#7a8b9c", "#cbb89a", "#9c6a72", "#a6b0a0", "#6d7a86"]
BED = ["#b0524a", "#c8a03a", "#b87a9c", "#d8d4c6", "#c46a3a"]


# ------------------------------------------------------------------ site helpers
def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _free(sf, x, y, margin=0.0):
    """True where a person or a small object can stand: not in a building, on the carriageway or in a lane."""
    c = _cls(sf, x, y)
    if c in _BLOCK: return False
    if R.in_lane(x, y, .35 + margin): return False
    return c is not None


def _span_ok(sf, hp, p0, p1, margin=.25):
    """True when the whole segment p0..p1 stands on free ground (nothing inside a building or a lane)."""
    for k in range(9):
        t = k / 8
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        if not _free(sf, x, y, margin): return False
        if any(h.contains(Point(x, y)) for h in hp): return False
    return True


def _door(b):
    """(x, y, nx, ny) of the front door and the outward normal of its wall."""
    E = {e["i"]: e for e in b["edges"]}
    ed = b.get("entrances") or []
    e, at = None, None
    if ed:
        e = E.get(ed[0].get("edge")); at = ed[0].get("at")
    if e is None or at is None:
        e = b.main_edge() or max(b["edges"], key=lambda t: t["len"])
        at = e["len"] / 2
    i = e["i"]; p = b["ring"][i]; q = b["ring"][(i + 1) % len(b["ring"])]
    t = max(0.0, min(1.0, float(at) / max(1e-6, e["len"])))
    x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
    return x, y, float(e["normal"][0]), float(e["normal"][1])


def _route(b, sf, hp, bx, r):
    """Worn path from the front door to the pavement: straight out, a few tried angles, stop at the pavement."""
    x, y, nx, ny = _door(b)
    for ang in (0, 10, -10, 22, -22, 38, -38):
        a = math.radians(ang)
        dx = nx * math.cos(a) - ny * math.sin(a)
        dy = nx * math.sin(a) + ny * math.cos(a)
        pts = [(x + dx * .3, y + dy * .3)]
        good = False
        for _ in range(52):
            px, py = x + dx * (.3 + .8 * len(pts)), y + dy * (.3 + .8 * len(pts))
            if not (bx[0] + 1.5 < px < bx[2] - 1.5 and bx[1] + 1.5 < py < bx[3] - 1.5): break
            c = _cls(sf, px, py)
            if c in ("carriageway", "tram_bed", "water", "cut"): break
            if hp.contains(Point(px, py)): break
            pts.append((px, py))
            if c in ("pavement", "path_paved", "steps", "parking"):
                good = len(pts) >= 4                       # at least ~3 m of path
                break
        if good:
            jp = [pts[0]]
            for q in pts[1:-1]:
                jp.append((q[0] + r.uniform(-.3, .3), q[1] + r.uniform(-.3, .3)))
            jp.append(pts[-1])
            return jp
    return None


def _path(m, pts, r):
    m.ribbon("soil", pts, r.uniform(*PATH_W), lambda xs, ys: ground(xs, ys) + .085, r.choice(SOIL_TINT))


def _apron(m, x, y, nx, ny, r):
    """Small dirt patch in front of the door where the threshold wears through."""
    tx, ty = -ny, nx
    L, W = r.uniform(1.4, 2.0), r.uniform(1.0, 1.4)
    ring = [(x + tx * L / 2 + nx * .1, y + ty * L / 2 + ny * .1),
            (x - tx * L / 2 + nx * .1, y - ty * L / 2 + ny * .1),
            (x - tx * L / 2 + nx * (W + .1), y - ty * L / 2 + ny * (W + .1)),
            (x + tx * L / 2 + nx * (W + .1), y + ty * L / 2 + ny * (W + .1))]
    m.drape("soil", Polygon(ring), dz=.09, step=1.0, color=r.choice(SOIL_TINT))


def _shrub(m, x, y, z, s, r):
    """One bush: three crossed leaf cards."""
    for k in range(3):
        a = math.radians(k * 60 + r.uniform(-15, 15))
        ca, sa = math.cos(a) * s / 2, math.sin(a) * s / 2
        m.quad("leaf", (x - ca, y - sa, z), (x + ca, y + sa, z), (x + ca * .8, y + sa * .8, z + s * .92), (x - ca * .8, y - sa * .8, z + s * .92),
               None, [(0, 0), (1, 0), (1, 1), (0, 1)])


def _bed(m, cx, cy, ang, r):
    """Raised flower bed by a door: low kerb ring, soil, a few bushes and dots of colour."""
    L, W = r.uniform(1.8, 2.8), r.uniform(1.0, 1.35)
    ca, sa = math.cos(ang), math.sin(ang)
    deg = math.degrees(ang)
    z = float(ground(cx, cy))
    for u, v, sl, sw in ((0, W / 2 + .05, L + .2, .1), (0, -W / 2 - .05, L + .2, .1), (L / 2 + .05, 0, .1, W), (-L / 2 - .05, 0, .1, W)):
        m.box("concrete", (cx + ca * u - sa * v, cy + sa * u + ca * v, z + .07), (sl, sw, .3), deg, r.choice(["#b0aca0", "#a29b91", "#989187"]))
    ring = [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.drape("soil", Polygon(ring), dz=.16, step=1.0, color="#c8c2b6")
    for _ in range(r.randint(3, 5)):
        u, v = r.uniform(-L / 2 + .3, L / 2 - .3), r.uniform(-W / 2 + .25, W / 2 - .25)
        _shrub(m, cx + ca * u - sa * v, cy + sa * u + ca * v, z + .14, r.uniform(.45, .7), r)
    for _ in range(r.randint(4, 7)):
        u, v = r.uniform(-L / 2 + .2, L / 2 - .2), r.uniform(-W / 2 + .2, W / 2 - .2)
        fx, fy = cx + ca * u - sa * v, cy + sa * u + ca * v
        m.quad("flat", (fx - .07, fy - .07, z + .34), (fx + .07, fy - .07, z + .34), (fx + .07, fy + .07, z + .34), (fx - .07, fy + .07, z + .34), r.choice(BED))


def _ridge(m, cx, cy, ang, r, L):
    """One vegetable ridge: low soil bank with a row of greens."""
    ca, sa = math.cos(ang), math.sin(ang)
    deg = math.degrees(ang)
    z = float(ground(cx, cy))
    m.box("soil", (cx, cy, z + .06), (L, .5, .22), deg, "#b8b0a2")
    for k in range(int(L / .55)):
        u = -L / 2 + .3 + k * .55
        _shrub(m, cx + ca * u, cy + sa * u, z + .16, r.uniform(.3, .42), r)


def _clothline(m, x0, y0, ang, r, L):
    """Wire between two posts with a few things hanging: the everyday yard."""
    ca, sa = math.cos(ang), math.sin(ang)
    p1 = (x0 + ca * L, y0 + sa * L)
    z0, z1 = float(ground(x0, y0)), float(ground(*p1))
    for px, py, z in ((x0, y0, z0), (p1[0], p1[1], z1)):
        m.box("metal", (px, py, z + 1.15), (.07, .07, 2.3), 0, "#7d8286" if r.random() < .5 else "#6b4a33")
    wire = []
    for k in range(6):
        t = k / 5
        wire.append((x0 + (p1[0] - x0) * t, y0 + (p1[1] - y0) * t,
                     z0 + (z1 - z0) * t + 2.2 - math.sin(math.pi * t) * .16))
    m.tube("metal_dark", wire, .012, 4, "#3a3d40")
    for _ in range(r.randint(2, 5)):
        t = r.uniform(.12, .88)
        wx = x0 + (p1[0] - x0) * t; wy = y0 + (p1[1] - y0) * t
        wz = z0 + (z1 - z0) * t + 2.2 - math.sin(math.pi * t) * .16
        cw, chh = r.uniform(.4, .62), r.uniform(.5, .8)
        m.box("fabric", (wx, wy, wz - chh / 2 - .02), (cw, .03, chh), math.degrees(ang) + r.uniform(-8, 8), r.choice(CLOTH))


def _lockers(m, x, y, ang, r, n=3):
    """Parcel lockers against the market wall (the data names Speedy and a second one).
    ang = outward normal; units stand side by side ALONG the wall."""
    ca, sa = math.cos(ang), math.sin(ang)
    tx, ty = -sa, ca
    deg = math.degrees(ang)
    z = float(ground(x, y))
    for k in range(-(n // 2), n - n // 2):
        cx, cy = x + tx * k * .6, y + ty * k * .6
        m.box("metal_dark", (cx, cy, z + .95), (.46, .58, 1.9), deg, "#43474b")
        m.box("metal", (cx + ca * .25, cy + sa * .25, z + .98), (.04, .5, 1.72), deg, "#565b60" if k % 2 else "#4c5155")


# ------------------------------------------------------------------ cafe / market spots (shared with place)
def _wall_spot(b, at, off):
    """Point `off` metres out from the wall of b at `at` metres along its edge, plus the outward angle."""
    E = {e["i"]: e for e in b["edges"]}
    e = E[max(E, key=lambda i: E[i]["len"])]
    for p in b.get("pois") or []:
        if p.get("edge") in E: e = E[p["edge"]]; break
    i = e["i"]; p0 = b["ring"][i]; p1 = b["ring"][(i + 1) % len(b["ring"])]
    t = max(0.0, min(1.0, at / max(1e-6, e["len"])))
    x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
    nx, ny = e["normal"]
    return x + nx * off, y + ny * off, math.atan2(ny, nx)


def _spots(cell):
    """Cafe terrace and market spots, computed the same way in build and place."""
    out = {}
    ids = {b["id"] for b in D.in_cell("buildings", cell)}
    if "w483774689" in ids:                       # cafe Бояна
        b = D.by_id["w483774689"]
        at = (b.get("pois") or [{"at": 4}])[0].get("at", 4.0)
        E = {e["i"]: e for e in b["edges"]}
        pe = (b.get("pois") or [{}])[0].get("edge")
        e = E.get(pe) or max(E.values(), key=lambda t: t["len"])
        i = e["i"]; p0 = b["ring"][i]; p1 = b["ring"][(i + 1) % len(b["ring"])]
        t = max(0.0, min(1.0, at / max(1e-6, e["len"])))
        x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        nx, ny = e["normal"]; ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        tx, ty = -ny, nx
        out["cafe"] = [(x + tx * s + nx * 2.0, y + ty * s + ny * 2.0) for s in (-1.1, 1.1)]
    if "w170745744" in ids:                       # corner market
        b = D.by_id["w170745744"]
        lk = [p for p in b.get("pois") or [] if p.get("kind") == "amenity=parcel_locker"]
        E = {e["i"]: e for e in b["edges"]}
        rows = []
        for p in lk:
            if p.get("edge") not in E: continue
            e = E[p["edge"]]
            i = e["i"]; p0 = b["ring"][i]; p1 = b["ring"][(i + 1) % len(b["ring"])]
            at = max(0.0, min(e["len"], p.get("at", e["len"] / 2)))
            t = at / max(1e-6, e["len"])
            x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
            nx, ny = e["normal"]
            n = 3 if min(at, e["len"] - at) > 1.2 else 1     # room for a row along the wall?
            rows.append((x + nx * .45, y + ny * .45, math.atan2(ny, nx), n))
        if rows:
            out["lockers"] = rows
            x, y, a, _ = rows[0]
            out["market_bins"] = [(x + math.cos(a) * 1.6 - math.sin(a) * 3.0, y + math.sin(a) * 1.6 + math.cos(a) * 3.0),
                                  (x + math.cos(a) * 1.6 + math.sin(a) * 4.0, y + math.sin(a) * 1.6 - math.cos(a) * 4.0)]
    return out


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    bs = D.in_cell("buildings", cell)
    hp = [Polygon(b["ring"]) for b in bs]
    hpu = shapely.union_all(hp).buffer(-.2)
    r = rng(cell, "details")

    # worn paths and door aprons for the houses (both lods: cheap, and they read from above)
    for b in bs:
        if b["kind"] not in ("house", "yes", "apartments", "residential"): continue
        rr = rng(b["id"], "path")
        pts = _route(b, sf, hpu, bx, rr)
        if pts: _path(m, pts, rr)
        if lod == 0:
            x, y, nx, ny = _door(b)
            if _free(sf, x + nx * .8, y + ny * .8): _apron(m, x, y, nx, ny, rr)

    if lod: return

    houses = [b for b in bs if b["kind"] in ("house", "yes")]
    # clothes lines and beds in the side yards, well away from the street
    spots = []
    for b in houses:
        rr = rng(b["id"], "yard")
        if rr.random() < .45: continue
        x, y, nx, ny = _door(b)
        for ang in (math.radians(a) for a in (75, -75, 105, -105, 150, -150)):
            dx = nx * math.cos(ang) - ny * math.sin(ang)
            dy = nx * math.sin(ang) + ny * math.cos(ang)
            d = rr.uniform(5.0, 8.5)
            cx, cy = x + dx * d, y + dy * d
            if not (bx[0] + 3 < cx < bx[2] - 3 and bx[1] + 3 < cy < bx[3] - 3): continue
            if not all(_free(sf, cx + u, cy + v, .3) for u, v in ((1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6))): continue
            if any(h.contains(Point(cx, cy)) for h in hp): continue
            if any(math.dist((cx, cy), s) < 7 for s in spots): continue
            wallang = math.atan2(ny, nx) + math.pi / 2
            if rr.random() < .5:
                L = rr.uniform(4.5, 7.0)
                ux, uy = math.cos(wallang), math.sin(wallang)
                p0, p1 = (cx - ux * L / 2, cy - uy * L / 2), (cx + ux * L / 2, cy + uy * L / 2)
                if not _span_ok(sf, hp, p0, p1): continue
                spots.append((cx, cy))
                _clothline(m, p0[0], p0[1], wallang, rr, L)
            else:
                spots.append((cx, cy))
                _bed(m, cx, cy, wallang, rr)
            if len(spots) >= 9: break
        if len(spots) >= 9: break

    # a couple of vegetable ridges further out in the big yards
    n = 0
    for b in houses:
        if n >= 3: break
        rr = rng(b["id"], "veg")
        if rr.random() < .6: continue
        x, y, nx, ny = _door(b)
        ang = math.atan2(ny, nx) + math.pi / 2 + rr.uniform(-.3, .3)
        d = rr.uniform(9, 13)
        cx, cy = x + nx * d * .3 + math.cos(ang) * d, y + ny * d * .3 + math.sin(ang) * d
        if not (bx[0] + 4 < cx < bx[2] - 4 and bx[1] + 4 < cy < bx[3] - 4): continue
        if not _free(sf, cx, cy, .5) or any(h.contains(Point(cx, cy)) for h in hp): continue
        L = rr.uniform(4.0, 7.0)
        p0 = (cx - math.cos(ang) * L / 2, cy - math.sin(ang) * L / 2)
        p1 = (cx + math.cos(ang) * L / 2, cy + math.sin(ang) * L / 2)
        if not _span_ok(sf, hp, p0, p1, .4): continue
        _ridge(m, cx, cy, ang, rr, L)
        n += 1

    # the cafe "eat" style already builds a covered terrace; the tables come from place()

    # parcel lockers at the market wall
    sp = _spots(cell)
    for (x, y, a, n) in sp.get("lockers", []):
        if all(_free(sf, x + math.cos(a + math.pi / 2) * u, y + math.sin(a + math.pi / 2) * u, .2) for u in (-.7 * (n - 1) / 2, 0, .7 * (n - 1) / 2)):
            _lockers(m, x, y, a, rng(cell, "lockers"), n)


def place(cell):
    """Benches, bins, a bike rack, the cafe tables. Nothing in a lane or inside a building."""
    sf = surfaces(cell)
    sp = _spots(cell)
    r = rng(cell, "place")

    # cafe tables on the pavement side, turned to the street
    for (x, y) in sp.get("cafe", []):
        if _free(sf, x, y, .2) and not R.in_lane(x, y, .5):
            yield "furniture/picnic_table", x, y, float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0), r.uniform(0, 360), 1.0
    for (x, y) in sp.get("market_bins", []):
        if _free(sf, x, y, .3) and not R.in_lane(x, y, .6):
            yield "furniture/bin_steel", x, y, float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0), r.uniform(0, 360), 1.0
    lk = sp.get("lockers") or []
    if lk:
        x, y, a = lk[0][:3]
        bx_, by_ = x + math.cos(a + math.pi / 2) * 2.2, y + math.sin(a + math.pi / 2) * 2.2
        if _free(sf, bx_, by_, .4):
            yield "furniture/bike_rack", bx_, by_, float(ground(bx_, by_)) + _DZ.get(_cls(sf, bx_, by_), 0.0), math.degrees(a), 1.0

    # benches: one by the parking strip on Иваница Данчев, two by the crossing
    roads = [LineString([p[:2] for p in rr["pts"]]) for rr in D.in_cell("roads", cell) if rr.get("width", 0) >= 6]
    rg = shapely.union_all(roads) if roads else None
    for x, y in ((-2236, -3128), (-2246, -3086), (-2231, -3081)):
        if not _free(sf, x, y, .3): continue
        rot = 0.0
        if rg is not None:
            q = rg.interpolate(rg.project(Point(x, y)))
            rot = math.degrees(math.atan2(y - q.y, x - q.x))       # back to the road, face outward? bench +x = front
            rot += 180.0
        yield "furniture/bench", x, y, float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0), rot, 1.0

    # waste container where the alley behind Илия Кутев meets the service road
    x, y = -2386, -3098
    if _free(sf, x, y, .8) and not R.in_lane(x, y, 1.0):
        yield "furniture/container_green", x, y, float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0), 12.0, 1.0