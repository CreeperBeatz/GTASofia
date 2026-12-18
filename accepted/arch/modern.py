"""New apartment flats, built after 1995, 5-9 floors.

Two or three facade colours in clear volumes: frames around balcony groups, accent
boxes over the stair cores; clinker or stone on the ground floor; large French
windows; long balconies with glass or metal rails; the top floor set back with a
terrace or a mansard; garage doors and shops at the ground.

Every wall gets a detail tier (full / mid / plain) chosen so the whole building
stays inside the triangle budget: the front wall keeps full windows, balconies and
accent frames; the others drop to cheap windows, then to ribbon glazing.

Params: the usual P overrides (wall_color, wall_color2, accent, roof_color,
roof "flat"/"gabled"/"hipped"/"mansard", balcony "open"/"glazed"/"mixed"/"none",
shops, levels, height, insulated, window "white"/"brown"/"dark", style), plus
base: "clinker"/"stone", a hex colour for the ground floor band, or "none".
With base unset, an explicit wall_color continues the wall material to the
pavement, and by default ~80% of buildings do the same (many 2000s buildings
are one tile/plaster colour all the way down).
"""
import math
from shapely.geometry import Polygon, Point
from ks import Wall, Opening
from parts.windows import window
from parts.entrances import entrance
from parts.roofs import pitched_roof
from parts.shops import shopfront
from parts.clutter import ac_unit, satellite, patch, downpipe
import style

FRAME = {"white": "#eceae4", "brown": "#5c4433", "dark": "#2f3236"}
BASE_CLINKER = ["#93705c", "#8d8a84", "#7d6759"]          # muted brick / grey / brown clinker
BASE_STONE = ["#a89c8c", "#b5ab9c", "#989083"]
ACCENT = ["#a85a44", "#c2a878", "#93a08e", "#84878a", "#5c6165", "#b5825a", "#9c5348"]
WALLS = ["#e6dfcd", "#ddd3bf", "#d9d2c3", "#ece9e1", "#cfc3a6", "#e2d8c8", "#c9c4b8"]
ROOF_C = ["#8b8a86", "#7f4a3c", "#6b6e72", "#9a4f3a"]
ROOF_GRAY = ["#8b8a86", "#77766f", "#6b6e72", "#9a9a94"]     # flat roofs: grey membrane, never tile red
SLAB = "#b5b1a8"
GLASS = "#5f6f7c"

# four design families, chosen by rng(b.id)
FAM = [
    dict(name="cream", wall=WALLS[:3], accent=["#84878a", "#5c6165"], base="clinker", rail="metal", top="flat", terrace_rail=False),
    dict(name="box", wall=["#ece9e1", "#e2d8c8"], accent=ACCENT[:4], base="stone", rail="glass", top="flat", terrace_rail=True),
    dict(name="sage", wall=WALLS[2:5], accent=["#93a08e", "#b5825a", "#84878a"], base="clinker", rail="metal", top="setback", terrace_rail=False),
    dict(name="mansard", wall=["#ddd3bf", "#d6bfa0"], accent=["#b5825a", "#a85a44"], base="stone", rail="glass", top="mansard", terrace_rail=False),
]

class PV:
    """One part of a building as a small building: own ring, height, levels."""
    def __init__(s, b, pr, others):
        s.id = b["id"] + "_" + str(pr["id"]); s.ring = pr["ring"]; s.holes = pr.get("holes") or []
        s.z0 = b["ground_min"] - .3 + (pr.get("min_height") or 0)
        s.zg = b["ground_max"] + (pr.get("min_height") or 0)
        s.z1 = s.zg + pr["height"]
        s.levels = max(1, int(pr.get("levels") or b["levels"] or 4)); s.storey = max(2.5, min(4.5, (s.z1 - s.zg) / s.levels))
        xs = [p[0] for p in s.ring]; ys = [p[1] for p in s.ring]
        s.box = [max(xs) - min(xs), max(ys) - min(ys)]; s.area = Polygon(s.ring, s.holes).area; s.kind = b["kind"]
        s.edges = []
        R = s.ring; n = len(R)
        for i in range(n):
            p, q = R[i], R[(i + 1) % n]; dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1e-9
            nx, ny = dy / L, -dx / L                                    # outward normal (ring is ccw)
            mid = Point((p[0] + q[0]) / 2 + -nx * .3, (p[1] + q[1]) / 2 + -ny * .3)   # a bit inside this part
            party = 1.0 if any(o.contains(mid) for o in others) else 0.0
            s.edges.append(dict(i=i, len=L, normal=[nx, ny], party=party))
        s.pois = []; s.entrances = []
        for src, dst in ((b["pois"], s.pois), (b["entrances"], s.entrances)):
            for p in src:
                e = b["edges"][p["edge"]]; i = e["i"]; R2 = b["ring"]
                p2, q2 = R2[i], R2[(i + 1) % len(R2)]; dx, dy = q2[0] - p2[0], q2[1] - p2[1]; L2 = math.hypot(dx, dy) or 1
                pt = (p2[0] + dx / L2 * p["at"], p2[1] + dy / L2 * p["at"])
                best = None
                for e2 in s.edges:
                    j = e2["i"]; a, c = R[j], R[(j + 1) % n]; ex, ey = c[0] - a[0], c[1] - a[1]; l2 = ex * ex + ey * ey
                    t = ((pt[0] - a[0]) * ex + (pt[1] - a[1]) * ey) / (l2 or 1)
                    if -.15 <= t <= 1.15:
                        dd = math.hypot(pt[0] - (a[0] + ex * t), pt[1] - (a[1] + ey * t))
                        if dd < 1.2 and (best is None or dd < best[0]): best = (dd, j, min(max(t, 0), 1) * math.sqrt(l2))
                if best: dst.append(dict(p, edge=best[1], at=best[2]))
        s._main = max([e for e in s.edges if e["party"] < .5] or s.edges, key=lambda e: e["len"])
    def main_edge(s): return s._main
    def poly(s): return Polygon(s.ring, s.holes)
    def __contains__(s, k): return False
    def __getitem__(s, k): return None

class Fake:
    """Roof helper object: ring + area only."""
    def __init__(s, ring, holes=(), area=0.0):
        s.ring = ring; s.holes = list(holes); s.area = area
        xs = [p[0] for p in ring]; ys = [p[1] for p in ring]; s.box = [max(xs) - min(xs), max(ys) - min(ys)]
    def poly(s): return Polygon(s.ring, s.holes)
    def __contains__(s, k): return False
    def __getitem__(s, k): return None

def walls(V):
    """(edge record or None, Wall) for the outline and the courtyards; every Wall faces outwards."""
    R = V.ring; E = {e["i"]: e for e in V.edges}
    for i in range(len(R)): yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], V.z0, V.z1)
    for h in V.holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h))); h = h if a < 0 else h[::-1]
        for i in range(len(h)): yield None, Wall(h[i], h[(i + 1) % len(h)], V.z0, V.z1)

def _biggest(g):
    """Exterior ring of the largest polygon of a shapely geometry, or None."""
    if g.is_empty: return None
    parts = [g] if g.geom_type == "Polygon" else list(getattr(g, "geoms", []))
    parts = [p for p in parts if getattr(p, "geom_type", "") == "Polygon" and p.area > 1]
    if not parts: return None
    return list(max(parts, key=lambda p: p.area).exterior.coords)[:-1]

def _roofv(V):
    """lod1 roof: a simplified ring keeps the roof cheap on jagged outlines."""
    if len(V.ring) <= 40: return V
    R = [list(c) for c in Polygon(V.ring).simplify(.3).exterior.coords][:-1]
    if len(R) < 3: return V
    return Fake(R, [], Polygon(R).area)

def _mansard_ok(ring):
    """A mansard cap only reads on a small, regular penthouse ring: on big or L-shaped rings the
    hipped roof draped over the terrace like a sail (e.g. w166218472, 34 x 26 m plan)."""
    P = Polygon(ring).simplify(.3)
    if P.geom_type != "Polygon": return False
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    box = max(max(xs) - min(xs), max(ys) - min(ys))
    return box <= 17 and Polygon(ring).area <= 230 and len(list(P.exterior.coords)) - 1 <= 5

def balc(m, w, u, v, wd, d, lod, r, rail, glazed):
    """Long balcony: slab, glass or metal rail, optional glazed screen. v = floor level."""
    if lod == 2: return
    if lod == 1: m.block("plaster", w, u, v - .12, wd, 2.35 if glazed else 1.05, 0, d, "#c9c5bb"); return
    m.block("concrete", w, u, v - .14, wd, .14, 0, d, SLAB)
    h = 2.35 if glazed else 1.05
    if glazed:
        m.block("glass", w, u + .05, v + .05, wd - .10, h - .20, d - .06, d - .03, "#4e5f6b")
        m.block("pvc", w, u, v + h - .10, wd, .10, 0, d, "#cfccc3")
        m.block("pvc", w, u, v + .02, wd, .06, 0, d, "#cfccc3")
        npost = max(2, int(wd / 1.5))
        for i in range(1, npost): m.block("pvc", w, u + wd * i / npost - .025, v + .05, .05, h - .20, d - .08, d - .02, "#c6c3ba")
        for uu in (u + .02, u + wd - .05): m.block("glass", w, uu, v + .05, .03, h - .20, .05, d - .05, "#4e5f6b")
    else:
        for uu in (u + .01, u + wd - .045): m.block("metal_dark", w, uu, v, .035, h - .05, d - .07, d - .02, "#4a4d52")
        m.block("metal", w, u, v + h - .05, wd, .05, d - .08, d - .02, "#8f9296")
        m.block("metal", w, u, v + h * .5, wd, .035, d - .07, d - .02, "#8f9296")

def my_flat(m, V, z, lod, r, wallc="#c9c5bb", hp=.55):
    """Flat roof of my own: membrane, a crisp parapet fascia set 7 cm inside the facade
    (never coplanar with it), a small lift house and a little roof clutter. hp = parapet height."""
    ring = [tuple(p[:2]) for p in V.ring]
    P = Polygon(ring)
    if lod == 2: m.polygon("flat", V.ring, z, V.holes, "#8b8a86"); return
    m.polygon("roof_bitumen", V.ring, z, V.holes, "#75746d")
    if lod == 1: return
    g1 = P.buffer(-.07, join_style=2)                     # jagged outlines can split when buffered: take the biggest piece
    outer = _biggest(g1) or []
    if len(outer) < 3: return
    inner = _biggest(P.buffer(-.42, join_style=2)) or []
    m.prism("plaster", outer, z, z + hp, [inner] if len(inner) >= 3 else [], top=True,
            color="#d6d2c8", top_color="#a9a59c")          # solid parapet: two faces, a real cap
    if V.area > 150:                                        # lift house over the stair core, kept small
        q = P.buffer(-3.5)
        if not q.is_empty and q.area > 20:
            pt = q.representative_point()
            m.box("plaster", (pt.x, pt.y, z + .8), (2.0, 1.6, 1.6), 0, "#b9b5ac")
            for _ in range(r.randrange(2, 5)):               # AC boxes, a vent pipe, a water tank
                x, y = r.uniform(q.bounds[0], q.bounds[2]), r.uniform(q.bounds[1], q.bounds[3])
                if not q.contains(Point(x, y)): continue
                if r.random() < .3: m.tube("metal", [(x, y, z), (x, y, z + r.uniform(.8, 1.3))], .09, 6, "#9aa0a4")
                else: m.box("metal_dark", (x, y, z + .3), (r.uniform(.8, 1.5), r.uniform(.6, 1.0), r.uniform(.45, .7)), r.uniform(0, 3.14), "#878c90")

def rail_ring(m, ring, z, lod=0):
    """Terrace railing around a ring: a solid plaster parapet up to 0.85 m with a light
    cap band, so the setback edge reads as built fabric, not a glass void."""
    m.prism("plaster", ring, z, z + .82, top=False, color="#d8d4ca")
    m.prism("metal", ring, z + .82, z + .92, top=False, color="#c6c2b8")      # light cap ribbon
    if lod == 0:
        m.prism("glass", ring, z + .92, z + 1.22, top=False, color="#8fa0ab")  # short glass strip above
        m.prism("metal_dark", ring, z + 1.22, z + 1.28, top=False, color="#5a5d62")

def garage(m, w, u, v, wd, h):
    """Sectional garage door in an opening already cut."""
    m.panel("metal", w, u + .04, v + .04, wd - .08, h - .08, -.06, "#c9ccd0")
    for k in (1, 2, 3): m.panel("metal_dark", w, u + .04, v + h * k / 4, wd - .08, .03, -.05, "#9ba0a6")
    for a, b, x, y in ((u, v, wd, .06), (u, v + h - .06, wd, .06), (u, v + .06, .06, h - .12), (u + wd - .06, v + .06, .06, h - .12)):
        m.block("metal_dark", w, a, b, x, y, -.08, .04, "#6e7276")

def build(b, m, lod, r, P):
    fam = FAM[r.randrange(len(FAM))]
    if P.get("style") in [f["name"] for f in FAM]: fam = next(f for f in FAM if f["name"] == P["style"])
    wall = P.get("wall_color") or r.choice(fam["wall"])
    wall2 = P.get("wall_color2") or (r.choice(fam["wall"]) if r.random() < .5 else wall)
    acc = P.get("accent") or r.choice(fam["accent"])
    bp = P.get("base")
    if bp == "none" or (bp is None and P.get("wall_color")):
        base = None                                                  # wall material runs to the pavement
    elif bp in ("clinker", "stone"):
        base = r.choice(BASE_CLINKER if bp == "clinker" else BASE_STONE)
    elif isinstance(bp, str) and bp.startswith("#"):
        base = bp
    else:
        # 2000s flats are often one colour to the pavement; a plinth on every building breaks the look
        base = None if r.random() < .8 else r.choice(BASE_CLINKER if fam["base"] == "clinker" else BASE_STONE)
    fstyle = P.get("window") or r.choice(["dark", "dark", "white", "brown", "white"])
    bo = P.get("balcony")
    rail = {"open": "metal", "glazed": "glass", "none": None}.get(bo, fam["rail"])
    if bo == "mixed": rail = "metal" if r.random() < .5 else "glass"
    roofc = P.get("roof_color") or r.choice(ROOF_C if (P.get("roof") or fam["top"]) in ("gabled", "hipped", "mansard") else ROOF_GRAY)
    shops_on = P.get("shops", True)
    parts = b["parts"]
    if parts:                                                     # parts must cover the footprint box, else build the whole block
        xs = [p[0] for p in b["ring"]]; ys = [p[1] for p in b["ring"]]
        pxs = [q[0] for p in parts for q in p["ring"]]; pys = [q[1] for p in parts for q in p["ring"]]
        if max(min(pxs) - min(xs), max(xs) - max(pxs), min(pys) - min(ys), max(ys) - max(pys)) > .7: parts = []
    if parts:
        polys = [Polygon(p["ring"], p.get("holes") or []) for p in parts]
        asum = sum(p.area for p in polys) or 1
        budf = max(1, b["area"] / 1500)                           # the checker budgets the whole building, split by part area
        hmax = max((p.get("min_height") or 0) + p["height"] for p in parts)
        top = max(b["height"], hmax)
        f = (top - .5) / hmax if hmax < top - 1.5 else 1.0        # parts must reach the eaves the data says
        for k, pr in enumerate(parts):
            pr2 = dict(pr)
            if f != 1.0 and (pr.get("min_height") or 0) + pr["height"] >= hmax - .01: pr2["height"] = pr["height"] * f
            v = PV(b, pr2, [polys[j] for j in range(len(polys)) if j != k])
            _block(v, m, lod, rng_(b, pr2), P, fam, wall, wall2, acc, base, fstyle, rail, shops_on, roofc, budf * polys[k].area / asum)
    else:
        _block(b, m, lod, r, P, fam, wall, wall2, acc, base, fstyle, rail, shops_on, roofc)

def rng_(b, pr):
    from ks import rng
    return rng(b["id"], pr["id"])

def _block(V, m, lod, r, P, fam, wall, wall2, acc, base, fstyle, rail, shops_on, roofc, budf=None):
    lv = max(1, int(P.get("levels") or V.levels)); st = V.storey
    z1 = V.zg + (P.get("height") or (V.z1 - V.zg)); g = V.zg - V.z0
    roof = P.get("roof") or fam["top"]
    mat = "plaster" if lod < 2 else "flat"; bmat = ("clinker" if fam["base"] == "clinker" else "stone") if lod < 2 else "flat"
    top_f = lv - 1 if roof in ("setback", "mansard") and lv >= 4 else lv      # residential floors 1..top_f-1 on the main block
    nf = max(0, top_f - 1)
    main = V.main_edge(); main_i = main["i"] if main else None
    ins = P.get("insulated")
    zter = V.zg + (lv - 1) * st if roof in ("setback", "mansard") and lv >= 4 else None   # terrace level: walls stop here
    # a mansard cap only reads on a small, regular penthouse ring; big or L-shaped rings get a flat
    # roof instead. Decided from the ring alone (no rng), so lod 2 can colour the deck the same.
    mans_pitch = False
    if roof == "mansard":
        _r2 = _biggest(V.poly().buffer(-1.6)) if lv >= 4 else None
        mans_pitch = bool(_r2) and Polygon(_r2).area > 40 and _mansard_ok(_r2)
    per = [w for _, w in walls(V)]
    if budf is None: budf = max(1, V.area / 1500)
    budget = 26000 * budf
    if lod == 2:                                                  # far LOD: simplified ring, one or two colour bands
        bud = 140 * budf
        tol = .3; sim = Polygon(V.ring).simplify(tol)
        R2 = [list(c) for c in sim.exterior.coords][:-1]
        while len(R2) > 3 and 3 * len(R2) - 2 > bud and tol < 1.5:
            tol *= 2; R2 = [list(c) for c in Polygon(V.ring).simplify(tol).exterior.coords][:-1]
        if len(R2) < 3: R2 = [list(p) for p in V.ring]
        # keep the footprint box: push back any extreme the simplification ate
        ox0 = min(p[0] for p in V.ring); ox1 = max(p[0] for p in V.ring)
        oy0 = min(p[1] for p in V.ring); oy1 = max(p[1] for p in V.ring)
        for ax in (0, 1):
            lo0, hi0 = (ox0, ox1) if ax == 0 else (oy0, oy1)
            cur = [p[ax] for p in R2]
            if min(cur) - lo0 > .4:
                i = min(range(len(R2)), key=lambda i: R2[i][ax]); R2[i][ax] = lo0
            if hi0 - max(cur) > .4:
                i = max(range(len(R2)), key=lambda i: R2[i][ax]); R2[i][ax] = hi0
        n = len(R2)
        two = 4 * n + (n - 2) <= bud
        for i in range(n):
            w = Wall(R2[i], R2[(i + 1) % n], V.z0, V.z1)
            if w.L < .05: continue
            if two:
                m.wall("flat", w.sub(0, w.L, None, V.zg + st), color=base or wall); m.wall("flat", w.sub(0, w.L, V.zg + st, None), color=wall)
            else: m.wall("flat", w, color=wall)
        rc = roofc if roof not in ("gabled", "hipped", "mansard") or mans_pitch else "#82817b"
        m.polygon("flat", R2, z1, [], rc)
        return
    # ---- plan every wall once: bays, balcony groups, stair core, garage, detail tier
    # balconies concentrate on the front wall and the two closest road walls
    elig = set()
    roads = sorted([(e.get("road_dist", 99), -w.L, i) for i, (e, w) in enumerate(walls(V)) if e and e.get("road_dist", 99) < 25])
    for _, _, i in roads[:2]: elig.add(i)
    plans = []
    for wi, (e, w) in enumerate(walls(V)):
        if w.L < .05: continue
        party = bool(e and e["party"] > .5)
        front = e is not None and e["i"] == main_i
        road = e is not None and e.get("road_dist", 99) < 25
        shops = [p for p in V.pois if shops_on and e is not None and p["edge"] == e["i"] and (p.get("level") in (0, "0", None))]
        ents = [p for p in V.entrances if e is not None and p["edge"] == e["i"]]
        n = max(1, round(w.L / 3.2)); s = w.L / n
        roles = ["win"] * n; groups = []; gspan = {}
        if rail and nf >= 1 and w.L > 7 and not party and (front or wi in elig):
            k = 0
            while k < n:
                if r.random() < .45 and n - k >= 2:
                    gd = min(n - k, 2 if r.random() < .7 else 3); gi = len(groups); groups.append((k, gd)); k += gd
                    for j in range(k - gd, k): gspan[j] = gi
                else: k += 1
        for a, d in groups:
            for j in range(a, a + d): roles[j] = "balc"
        core = -1
        if not party and nf >= 2 and ((front and w.L > 12 and r.random() < .6) or r.random() < .15):
            c = n // 2 if front else r.randrange(n)
            if roles[c] == "win": roles[c] = "core"; core = c
        gar = []
        if not shops and not party and w.L > 10 and r.random() < .55:
            for _ in range(2 if w.L > 22 and r.random() < .6 else 1):   # a row of garage doors on long base walls
                u = r.randrange(max(1, int((w.L - 4) // 8))) * 8 + 2
                if u + 2.8 < w.L - .5 and all(abs(u - g0) > 5.5 for g0 in gar): gar.append(u)
        # a synthetic entrance on the main edge when the data tags none at all: a long facade with
        # no door reads as a wall, and every block of flats has one
        ent_s = []
        if front and not shops and not ents and not V.entrances and w.L > 6:
            u = w.L * r.uniform(.35, .65)
            if all(abs(u - g0 - 1.3) > 3.2 for g0 in gar): ent_s.append(u)
        # ground-floor windows every ~8 m along a blank base wall, clear of doors and garages
        busy = [(g0 - .4, g0 + 3.0) for g0 in gar] + [(e0 - 1.6, e0 + 1.6) for e0 in ent_s]
        busy += [(q["at"] - 1.0, q["at"] + 1.0) for q in ents]
        gws = []
        if not shops and not party and w.L > 14:
            k = max(1, round(w.L / 8))
            for j in range(k):
                u = w.L * (j + .5) / k - .6
                if u < .6 or u + 1.2 > w.L - .6: continue
                if any(u + 1.8 > a and u - .6 < b for a, b in busy): continue
                gws.append(u)
        segs = []; i0 = 0                                          # balcony groups and single bays become wall segments
        while i0 < n:
            if roles[i0] == "balc":
                i1 = i0
                while i1 < n and roles[i1] == "balc" and i1 - i0 < 3 and gspan.get(i1) == gspan.get(i0): i1 += 1
            else: i1 = i0 + 1
            segs.append((i0, i1)); i0 = i1
        cols = []                                                  # per-segment facade colour, drawn here and not in the
        for a, b in segs:                                          # lod loop, so lod 0 and lod 1 never disagree
            if roles[a] in ("balc", "core") and r.random() < .85: cols.append(acc)
            elif r.random() < .22: cols.append(wall2)
            else: cols.append(wall)
        plans.append(dict(e=e, w=w, party=party, front=front, road=road, shops=shops, ents=ents,
                          n=n, s=s, roles=roles, groups=groups, gspan=gspan, core=core, gar=gar,
                          ent_s=ent_s, gws=gws, cols=cols, segs=segs, tier="full"))
    # ---- budget: demote walls full -> mid -> plain (ribbon glazing) until the estimate fits
    def wcost(p):
        w = p["w"]
        if p["party"] or w.L < 1.2: return 4
        c = 18 + 80 * len(p["shops"]) + 120 * (len(p["ents"]) + len(p["ent_s"])) + 48 * len(p["gar"])
        c += 36 * len(p["gws"])
        if p["tier"] == "plain": return c + nf * (2 * p["n"] + 10)
        c += p["n"] * nf * (12 + (34 if p["tier"] == "full" else 24))
        if rail: c += sum(d for _, d in p["groups"]) * nf * 58 + len(p["groups"]) * 30
        return c
    def total(): return sum(wcost(p) for p in plans) + 800
    order = [i for i, p in enumerate(plans) if not p["front"] and not p["party"] and p["w"].L >= 1.2]
    order.sort(key=lambda i: (not plans[i]["road"], -plans[i]["w"].L))
    sfront = sother = True                                         # lod1 floor-glazing strips, dropped when they don't fit
    boxes = rail is not None and nf >= 1
    flat1 = False                                                  # lod1: a pitched roof that doesn't fit becomes flat
    pitched1 = roof in ("gabled", "hipped", "mansard")
    if lod == 1:                                            # far LOD: mirror what lod1 draws, drop strips then boxes if over
        lbud = 1800 * budf
        nr = min(len(V.ring), 50)                               # roof ring after simplification
        def l1cost(p, strip):
            w = p["w"]
            if p["party"] or w.L < 1.2: return 2
            c = 4 + 2 * len(p["shops"])
            for u0, u1 in p["segs"]:
                c += 2 + (2 * (u1 - u0) if (strip and p["tier"] == "plain") else 2 if strip else 0) * nf
            if rail and p["front"]: c += 10 * nf * sum(d for _, d in p["groups"])
            return c
        def l1_total(sf, so, pitch):
            t = sum(l1cost(p, sf if p["front"] else so) for p in plans) + (50 if pitch else 2) * nr + 12
            if roof in ("setback", "mansard") and lv >= 4: t += 12 * nr + 200
            return t
        if l1_total(True, True, False) > lbud * .93: sother = False
        if l1_total(True, False, False) > lbud * .93: sfront = False
        if l1_total(False, False, False) > lbud * .93: sfront = sother = False
        if pitched1: flat1 = l1_total(sfront, sother, True) > lbud * .95
        boxes = boxes and l1_total(sfront, sother, pitched1 and not flat1) <= lbud * .92
    k = 0
    while total() * 1.05 > budget * .96 and k < 4 * len(order):
        p = plans[order[k % len(order)]]
        if p["tier"] == "full": p["tier"] = "mid"
        elif p["tier"] == "mid": p["tier"] = "plain"
        else: break
        k += 1
    for _ in range(2):                                      # put detail back where the budget allows, most visible walls first
        for i in order:
            p = plans[i]
            if p["tier"] == "full": continue
            old = p["tier"]; p["tier"] = "mid" if old == "plain" else "full"
            if total() > budget * .93: p["tier"] = old
    for p in plans:
        e, w = p["e"], p["w"]
        if p["party"] or w.L < 1.2:
            m.wall(mat, w, color=wall); continue
        # ---- ground floor band: clinker / stone with shops, entrances, garage doors
        gb = w.sub(0, w.L, None, V.zg + st)
        ops = []
        for q in p["shops"]:
            u0 = max(.15, q["at"] - 2.3); u1 = min(w.L - .15, q["at"] + 2.3)
            if u1 - u0 > 1.2: ops.append(Opening(u0, g + .15, u1 - u0, st - .5, .2))
        for q in p["ents"]: ops.append(Opening(q["at"] - .7, g + .05, 1.4, 2.3, .2))
        for u in p["gar"]: ops.append(Opening(u, g + .1, 2.6, st - .7, .2))
        for u in p["ent_s"]: ops.append(Opening(u - 1.2, g + .05, 2.4, 2.3, .2))   # wide enough for the door unit
        for u in p["gws"]: ops.append(Opening(u, g + 1.0, 1.2, 1.4, .16))
        gmat, gcol = (bmat, base) if base else (mat, wall)               # plinth colour, or the wall to the pavement
        m.wall(gmat, gb, ops if lod == 0 else (), color=gcol)
        if lod == 0:
            m.block("concrete", w, 0, g + st - .06, w.L, .12, 0, .07, "#c9c5bb")
            for q in p["shops"]:
                u0 = max(.15, q["at"] - 2.3); u1 = min(w.L - .15, q["at"] + 2.3)
                if u1 - u0 > 1.2: shopfront(m, gb, u0, u1, g, st - .15, 0, r, q.get("name"), (q.get("kind") or "").split("=")[-1])
            for q in p["ents"]: entrance(m, gb, q["at"], g, 0, "modern", r)
            for u in p["ent_s"]: entrance(m, gb, u, g, 0, "modern", r)
            for u in p["gar"]: garage(m, gb, u, g + .1, 2.6, st - .7)
            for u in p["gws"]: window(m, gb, u, g + 1.0, 1.2, 1.4, 0, fstyle, r, sill=False, blind=False)
        if lod == 1:
            for q in p["shops"]:
                u0 = max(.15, q["at"] - 2.3); u1 = min(w.L - .15, q["at"] + 2.3)
                if u1 - u0 > 1.2: m.panel("glass", gb, u0, g + .3, u1 - u0, st - .6, .02, GLASS)
        # ---- upper floors
        up = w.sub(0, w.L, V.zg + st, z1=zter); n, s = p["n"], p["s"]
        strip = sfront if p["front"] else sother
        plan = {}
        for k in range(n):
            if p["roles"][k] == "win": plan[k] = (min(2.0, s - .5) if r.random() < .3 else min(1.5, s - .5), )
        for si, (u0, u1) in enumerate(p["segs"]):
            role = p["roles"][u0]
            seg = up.sub(u0 * s, u1 * s); vl0 = u0 * s
            if p["tier"] == "plain":
                # ribbon glazing: no openings, one glass panel per bay, a floor band
                m.wall(mat, seg, color=wall2 if role == "core" else wall)
                for f in range(nf):
                    if f * st + 2.4 > up.H - .1: continue
                    if lod == 0: m.block("plaster", seg, .04, f * st + .55, seg.L - .08, .10, 0, .04, "#d3cfc6")
                    if lod == 1 and not strip: continue
                    for k in range(u0, u1):
                        ww = min(1.9, s - .7)
                        m.panel("glass", seg, k * s - vl0 + (s - ww) / 2, f * st + .95, ww, 1.45, .02, GLASS)
                continue
            col = p["cols"][si]
            ops = []
            for k in range(u0, u1):
                rl = p["roles"][k]
                if rl == "balc":
                    ww = min(2.2, s - .5)
                    for f in range(nf):
                        if f * st + .02 + 2.2 > up.H - .1: continue
                        ops.append(Opening(k * s - vl0 + (s - ww) / 2, f * st + .02, ww, 2.2, .16))
                elif rl == "core":
                    for f in range(nf):
                        if f * st + .8 + 1.3 > up.H - .1: continue
                        ops.append(Opening(k * s - vl0 + (s - .8) / 2, f * st + .8, .8, 1.3, .3))
                else:
                    ww, = plan[k]
                    wh = 1.9 if ww > 1.6 else 1.5
                    for f in range(nf):
                        if f * st + .9 + wh > up.H - .1: continue
                        ops.append(Opening(k * s - vl0 + (s - ww) / 2, f * st + .9, ww, wh, .16))
            if lod == 1:
                m.wall(mat, seg, color=col)
                if strip:
                    for f in range(nf): m.panel("glass", seg, .25, f * st + .9, seg.L - .5, 1.3, .02, GLASS)
                if role == "balc" and boxes and p["front"]:
                    for f in range(nf): balc(m, seg, .1, f * st, seg.L - .2, 1.35, 1, r, rail, False)
                continue
            m.wall(mat, seg, ops, color=col)
            for k in range(u0, u1):
                rl = p["roles"][k]
                if rl == "balc":
                    ww = min(2.2, s - .5); u = k * s - vl0 + (s - ww) / 2
                    for f in range(nf):
                        if f * st + .02 + 2.2 > up.H - .1: continue
                        window(m, seg, u, f * st + .02, ww, 2.2, 0, fstyle, r, sill=False, blind=False)
                        balc(m, seg, k * s - vl0 + .1, f * st, s - .2, 1.35, 0, r, rail, r.random() < .30)
                elif rl == "core":
                    for f in range(nf):
                        if f * st + .8 + 1.3 > up.H - .1: continue
                        window(m, seg, k * s - vl0 + (s - .8) / 2, f * st + .8, .8, 1.3, 0, fstyle, r, sill=False, blind=False)
                else:
                    ww, = plan[k]; wh = 1.9 if ww > 1.6 else 1.5; u = k * s - vl0 + (s - ww) / 2
                    for f in range(nf):
                        if f * st + .9 + wh > up.H - .1: continue
                        if p["tier"] == "full": window(m, seg, u, f * st + .9, ww, wh, 0, fstyle, r, blind=(.35 if r.random() < .12 else False))
                        else: window(m, seg, u, f * st + .9, ww, wh, 0, fstyle, r, sill=False, blind=False)
                        if p["tier"] == "full":
                            if not p["front"] and r.random() < .06: ac_unit(m, seg, k * s - vl0 + .12, f * st + 1.0, r)
                            if r.random() < .04: satellite(m, seg, k * s - vl0 + .3, f * st + 1.7, r)
                    if ins is not None and r.random() < ins:
                        patch(m, seg, k * s - vl0 + .08, (k + 1) * s - vl0 - .08, f_lo(nf, st), f_hi(nf, st), r.choice(style.INSULATION))
            if role == "balc" and u1 - u0 >= 2:
                ht = (nf - 1) * st + 2.35
                m.block("plaster", seg, -.12, ht, (u1 - u0) * s + .24, .16, 0, .10, col)
                for uu in (-.12, (u1 - u0) * s - .02): m.block("plaster", seg, uu, 0, .14, ht, 0, .10, col)
        if lod == 0 and w.L > 12: downpipe(m, w, w.L - .3, 0, (zter or V.z1) - V.z0)
    # ---- top: setback terrace or mansard, else flat roof
    rv = _roofv(V) if lod == 1 else V                              # cheap roof ring for jagged outlines
    if roof in ("setback", "mansard") and lv >= 4:
        P0 = V.poly().buffer(-1.6); ring2 = _biggest(P0)
        if ring2 and Polygon(ring2).area > 40:
            zs = V.zg + (lv - 1) * st
            ter = Polygon([tuple(p[:2]) for p in V.ring], [list(h) for h in V.holes]).buffer(-.02, join_style=2).difference(P0)
            m.shape("flat" if lod == 2 else "concrete", ter, zs, "#b0aca3")
            if lod < 2: rail_ring(m, [tuple(p[:2]) for p in V.ring], zs, lod)
            rr = Fake(ring2, [], Polygon(ring2).area)
            for i in range(len(ring2)):
                w = Wall(ring2[i], ring2[(i + 1) % len(ring2)], zs, z1)
                if w.L < 1.2:
                    if lod < 2: m.wall(mat, w, color=wall2)
                    continue
                if lod == 0:
                    # solid penthouse: a small punched window on the long walls, never a glass colonnade
                    ph = z1 - zs; ops2 = []
                    if w.L > 5.0 and ph > 2.2:
                        nk = 1 if w.L <= 10 else 2
                        for j in range(nk):
                            u = w.L * (j + .5) / nk - .6
                            if u > .4 and u + 1.2 < w.L - .4: ops2.append(u)
                    if ops2:
                        hh = min(1.35, ph - 1.5)
                        m.wall(mat, w, [Opening(u, 1.0, 1.2, hh, .16) for u in ops2], color=wall2)
                        for u in ops2: window(m, w, u, 1.0, 1.2, hh, 0, fstyle, r, sill=False, blind=False)
                    else:
                        m.wall(mat, w, color=wall2)
                else:
                    m.wall(mat, w, color=wall2)
                    if lod == 1 and w.L > 2: m.panel("glass", w, .3, .9, w.L - .6, 1.4, .02, GLASS)
            rr1 = _roofv(rr) if lod == 1 else rr
            if mans_pitch and not flat1: pitched_roof(m, rr1, z1, lod, r, "hipped", _pitch_cap(rr1.ring, z1, V.zg, .4, 24), .4, roofc)
            else: my_flat(m, rr1, z1, lod, r)
            return
    if roof in ("gabled", "hipped") and not flat1: pitched_roof(m, rv, z1, lod, r, roof, _pitch_cap(rv.ring, z1, V.zg, .4, 28), .4, roofc)
    else:
        # the "box" family gets a taller solid parapet; a separate railing set above the fascia
        # floated in the air (the old rail_ring at z1 + .58 read as a hovering beam)
        my_flat(m, rv, z1, lod, r, hp=.95 if fam["terrace_rail"] else .55)

def f_lo(nf, st): return (nf - 1) * st + .1
def f_hi(nf, st): return (nf - 1) * st + st - .2

def _pitch_cap(ring, z1, zg, ov, pmax):
    """A pitched roof on a wide, low block rises far above the eaves the data says: the checker
    allows at most max(6.5, 35%) of headroom. Lod 1 draws it as a stepped pyramid reaching
    (min(box)/2 + ov) * 4/3.4 * tan(pitch), so cap the pitch to keep the ridge inside that."""
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    d = (min(max(xs) - min(xs), max(ys) - min(ys)) / 2 + ov) * 4 / 3.4
    allow = max(6.5, .35 * (z1 - zg) + 3.5) * .92
    return max(10., min(pmax, math.degrees(math.atan(allow / d))))