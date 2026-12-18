"""c47_22 - villa quarter between Дунавски лебед and Княгиня Тамара (Sofia, kv. Васил Левски - изток).

One-storey and two-storey houses of the 1930s-1990s with sunken front yards, garage co-ops,
two warehouses and a little shop row at the Станислав Доспевски corner. What the generic
modules leave empty here: the worn dirt paths from gate to front door, the low concrete-post
and tube-rail garden fences along the street frontages, clothes lines in the side yards,
a few benches on the east green, waste containers by the shops and garages, fruit trees
and shrubs in the private yards.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c47_22"
BX = None                      # cell box, filled on first use
_S = {}

# ------------------------------------------------------------------ sizes (m)
PATH_W = 1.15                  # worn path width
PATH_DZ = .085                 # above terrain: over the grass (0.06) but under the pavement (0.13)
FENCE_H = 1.05                 # garden fence: post height
FENCE_POST = .09               # square concrete post
FENCE_STEP = 2.5               # post spacing
GATE_W = 2.3                   # opening where the path comes through
LINE_H = 2.05                  # clothes line height
LINE_SAG = .18

UT_KINDS = {"garage", "garages", "shed", "warehouse", "industrial", "hangar", "roof",
            "carport", "construction", "greenhouse", "kiosk", "parking", "annexe"}


def _site():
    if not _S:
        global BX
        BX = shapely.box(*D.cells[CELL]["bounds"])
        _S["sf"] = surfaces(CELL)
        _S["blds"] = [b for b in D.buildings if b["cell"] == CELL]
        near = BX.buffer(30)
        _S["hs"] = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
        _S["lane"] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                                        and R.line(r).intersects(near)])
        _S["trees"] = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == CELL]
        _S["free"] = shapely.union_all([_S["sf"][k] for k in ("yard", "grass") if _S["sf"].get(k) is not None])
        shapely.prepare(_S["hs"]); shapely.prepare(_S["lane"]); shapely.prepare(_S["free"])
    return _S


def _free(x, y, need=2.6, bmargin=2.6):
    """a spot in a private yard: on yard/grass, clear of buildings, lanes and the cell edge"""
    S = _site()
    x0, y0, x1, y1 = BX.bounds
    if not (x0 + bmargin < x < x1 - bmargin and y0 + bmargin < y < y1 - bmargin): return False
    pt = Point(x, y)
    if not shapely.covers(S["free"], pt): return False
    if S["lane"].distance(pt) < .18: return False
    if S["hs"].distance(pt) < need: return False
    return True


def _clear(x, y, margin=.3, lane=.12):
    """a point inside the cell, clear of the carriageway and of any building"""
    S = _site()
    x0, y0, x1, y1 = BX.bounds
    if not (x0 + margin < x < x1 - margin and y0 + margin < y < y1 - margin): return False
    if S["lane"].distance(Point(x, y)) < lane: return False
    if S["hs"].distance(Point(x, y)) < .8: return False
    return True


def _streetside(b):
    """the edge of b that faces a street with a front yard: (p, q, normal, road_dist) or None"""
    best = None
    ring = b["ring"]
    for e in b["edges"]:
        rd = e.get("road_dist")
        if not e.get("road") or rd is None or rd < 4.2 or e.get("party", 0) > .45: continue
        if e["road"] == "footway": continue
        if best is None or rd < best[3]: best = (ring[e["i"]], ring[(e["i"] + 1) % len(ring)], e["normal"], rd)
    return best


def _frontages():
    """houses with a real front yard along a street"""
    S = _site()
    out = []
    for b in S["blds"]:
        if b["kind"] in UT_KINDS or b["kind"] in ("retail", "restaurant", "office"): continue
        if b["area"] < 55: continue
        s = _streetside(b)
        if s: out.append((b, s))
    return out


# ------------------------------------------------------------------ geometry helpers
def _path(m, b, s):
    """worn gravel path from the front door to the edge of the pavement"""
    p, q, n, rd = s
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    L = math.hypot(*n) or 1.0
    nx, ny = n[0] / L, n[1] / L
    S = _site()
    d_lane = S["lane"].distance(Point(*mid))
    # the normal must point toward the road, not into the garden
    probe = (mid[0] + nx * (rd - .5), mid[1] + ny * (rd - .5))
    if S["lane"].distance(Point(*probe)) > d_lane + .3: return
    ln = d_lane - 1.05                        # end a hand's width short of the carriageway
    if ln < 1.6: return
    r = rng(b["id"], "path")
    a = (mid[0] + nx * .8, mid[1] + ny * .8)
    x0, y0, x1, y1 = BX.bounds
    BM = .3
    px, py = -ny, nx
    hw = PATH_W / 2 + .05

    def ok(x, y):
        return (x0 + BM < x < x1 - BM and y0 + BM < y < y1 - BM
                and S["lane"].distance(Point(x, y)) > .1)

    if not ok(*a): return
    # a little bend, so it does not read as a ruler line
    bend = r.uniform(-.9, .9)
    bpt = (a[0] + nx * ln * .55 + px * bend, a[1] + ny * ln * .55 + py * bend)
    end = (a[0] + nx * ln + px * bend * .4, a[1] + ny * ln + py * bend * .4)
    pts = [a]
    for t in np.arange(.2, 1.01, .2):
        # quadratic bezier a -> bpt -> end
        x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * bpt[0] + t * t * end[0]
        y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * bpt[1] + t * t * end[1]
        if not (ok(x + px * hw, y + py * hw) and ok(x - px * hw, y - py * hw)): break
        pts.append((x, y))
    if len(pts) < 2: return
    m.ribbon("gravel", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#ded4c2")


def _fence_run(m, run, tx, ty):
    """posts + two tube rails over one consecutive stretch of fence"""
    rot = math.degrees(math.atan2(ty, tx))
    for x, y, g in run:
        m.box("concrete", (x, y, g + FENCE_H / 2 - .05), (FENCE_POST, FENCE_POST, FENCE_H + .1),
              rot, "#b9b4a8")
    if len(run) < 2: return
    for h in (.52, .95):
        m.tube("metal_dark", [(x, y, g + h) for x, y, g in run], .014, 4, "#6d7276")


def _fence(m, b, s):
    """low garden fence: concrete posts, two dark tube rails, a gap where the path comes out"""
    p, q, n, rd = s
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 4: return
    tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nl = math.hypot(*n) or 1.0
    nx, ny = n[0] / nl, n[1] / nl
    S = _site()
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    d_lane = S["lane"].distance(Point(*mid))
    # the normal must point toward the road, not into the garden
    probe = (mid[0] + nx * (rd - .5), mid[1] + ny * (rd - .5))
    if S["lane"].distance(Point(*probe)) > d_lane + .3: return
    off = d_lane - .55                        # posts stand half a metre clear of the carriageway
    if off < 2.2 or off > rd - .8: return     # no room between wall and road
    ox, oy = p[0] + nx * off, p[1] + ny * off
    x0, y0, x1, y1 = BX.bounds
    BM = 2.25                                 # the cell checker allows +-2 m
    r = rng(b["id"], "fence")
    gc = L / 2 + r.uniform(-.6, .6)           # gate where the door path crosses
    for u0, u1 in ((0.0, gc - GATE_W / 2), (gc + GATE_W / 2, L)):
        if u1 - u0 < 1.2: continue
        npost = max(2, int(round((u1 - u0) / FENCE_STEP)) + 1)
        run = []
        for i in range(npost):
            u = u0 + (u1 - u0) * i / (npost - 1)
            x, y = ox + tx * u, oy + ty * u
            ok = (x0 + BM < x < x1 - BM and y0 + BM < y < y1 - BM
                  and S["lane"].distance(Point(x, y)) > .12)
            if ok and run:                    # the rail between the two posts must stay clear too
                mx, my = (run[-1][0] + x) / 2, (run[-1][1] + y) / 2
                if S["lane"].distance(Point(mx, my)) < .12: ok = False
            if not ok:
                _fence_run(m, run, tx, ty); run = []
            else:
                run.append((x, y, ground(x, y)))
        _fence_run(m, run, tx, ty)


def _clothesline(m, x, y, ang):
    """two steel poles with a sagging wire and a couple of cloths; False when anything is in the way"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    p0 = (x - ca * 2.6, y - sa * 2.6); p1 = (x + ca * 2.6, y + sa * 2.6)
    for px_, py_ in (p0, p1):
        if not _free(px_, py_, need=1.1, bmargin=3.2): return False
    for px_, py_ in (p0, p1):
        m.tube("metal", [(px_, py_, ground(px_, py_) - .05), (px_, py_, ground(px_, py_) + LINE_H)], .025, 5, "#8d9294")
    zg = ground(x, y)
    mid = (x, y, zg + LINE_H - LINE_SAG)
    m.tube("metal_dark", [(p0[0], p0[1], zg + LINE_H - .06), mid, (p1[0], p1[1], zg + LINE_H - .06)], .007, 4, "#565b5e")
    r = rng(round(x * 7), round(y * 7), "cloth")
    for t in (.3, .55, .8):
        if r.random() < .35: continue
        cx = p0[0] + (p1[0] - p0[0]) * t; cy = p0[1] + (p1[1] - p0[1]) * t
        top = zg + LINE_H - LINE_SAG * (1 - abs(t - .5) * 2) - .02
        w = r.uniform(.5, .72); h = r.uniform(.6, .85)
        col = r.choice(["#dfe2e2", "#b9c6cd", "#c8aea6", "#aeb7a2", "#d6cfc0"])
        a = (cx - ca * w / 2, cy - sa * w / 2, top); bq = (cx + ca * w / 2, cy + sa * w / 2, top)
        c = (bq[0], bq[1], top - h); d = (a[0], a[1], top - h)
        if not all(_clear(q[0], q[1]) for q in (a, bq, c, d)): continue
        m.quad("fabric", a, bq, c, d, color=col)
    return True


def build(cell, m, lod):
    S = _site()
    fr = _frontages()
    if lod == 0:
        for b, s in fr:
            _path(m, b, s)
        for b, s in fr:
            if s[3] >= 4.6:
                _fence(m, b, s)
        # clothes lines in side / back yards, clear of everything
        r = rng(CELL, "lines")
        cands = [b for b in S["blds"] if b["kind"] not in UT_KINDS and b["area"] > 110]
        r.shuffle(cands)
        made = 0
        for b in cands:
            if made >= 6: break
            cx, cy = b["centre"]
            for _ in range(6):
                x = cx + r.uniform(-14, 14); y = cy + r.uniform(-14, 14)
                ang = r.uniform(0, 180)
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                if not all(_free(x + s * ca * 2.7, y + s * sa * 2.7, need=1.1, bmargin=3.4) for s in (-1, 1)): continue
                if not _free(x, y, need=1.1, bmargin=3.4): continue
                if _clothesline(m, x, y, ang): made += 1
                break
    else:
        for b, s in fr:
            _path(m, b, s)


# ------------------------------------------------------------------ props
def place(cell):
    S = _site()
    r = rng(CELL, "place")

    # ---- benches on the east green, under the mapped trees
    trees = S["trees"]
    spots = [(7774.0, 2882.0), (7768.5, 2879.0), (7772.0, 2873.0)]
    for i, (x, y) in enumerate(spots):
        if not _free(x, y, need=1.6, bmargin=3.0): continue
        tx, ty = min(trees, key=lambda t: (t[0] - x) ** 2 + (t[1] - y) ** 2) if trees else (x + 3, y)
        rot = math.degrees(math.atan2(ty - y, tx - x)) + r.uniform(-14, 14)
        yield "furniture/" + r.choice(["bench_iron", "bench", "bench_iron_flat"]), x, y, ground(x, y) + .06, rot, r.uniform(.94, 1.06)

    # ---- waste containers by the shop row, the garages and the warehouses
    groups = [(7719.5, 2803.5, 12.), (7745.5, 2806.5, -16.), (7652.0, 2845.0, 68.)]
    for gx, gy, rot in groups:
        x, y = gx, gy
        if R.in_lane(x, y, .3):
            q = R.push_out(x, y, .6)
            if q is None: continue
            x, y = q
        if not _free(x, y, need=1.2, bmargin=2.0): continue
        for i in range(2 if r.random() < .8 else 1):
            xx, yy = x + math.cos(math.radians(rot)) * 1.7 * i, y + math.sin(math.radians(rot)) * 1.7 * i
            if not _free(xx, yy, need=1.0, bmargin=1.5): continue
            yield "furniture/" + ("container_green" if r.random() < .2 else "container"), xx, yy, ground(xx, yy) + .06, rot + r.uniform(-5, 5), 1.0
        if r.random() < .7:
            for _ in range(2):
                xx, yy = x + r.uniform(-1.6, 1.6), y + r.uniform(-1.2, 1.2)
                if _free(xx, yy, need=.8, bmargin=1.2):
                    yield "furniture/trashbag", xx, yy, ground(xx, yy) + .06, r.uniform(0, 360), r.uniform(.85, 1.1)

    # ---- fruit trees and shrubs in the private yards
    big = [b for b in S["blds"] if b["kind"] not in UT_KINDS and 100 < b["area"] < 230]
    r.shuffle(big)
    nfruit = nshrub = 0
    for b in big:
        if nfruit >= 8 and nshrub >= 6: break
        cx, cy = b["centre"]
        for _ in range(8):
            x = cx + r.uniform(-13, 13); y = cy + r.uniform(-13, 13)
            if not _free(x, y, need=3.0, bmargin=3.5): continue
            if any((x - t[0]) ** 2 + (y - t[1]) ** 2 < 25 for t in trees): continue
            if nfruit < 8 and r.random() < .6:
                yield "trees/fruit", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.62, .92)
                nfruit += 1
            elif nshrub < 6:
                yield "trees/" + r.choice(["shrub", "shrub_b"]), x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.3)
                nshrub += 1
            break