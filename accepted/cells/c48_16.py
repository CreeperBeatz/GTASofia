"""Cell c48_16 - Hristo Botev north-west: a low house neighbourhood (511-та, 527-ма,
the service lane, the eastern tangent). What the generic modules leave empty here:
every front door opens straight onto lawn, gardens have no boundary, no worn paths,
no drive pads, no clothes lines, and the two common greens between the lanes are bare.
So: worn footpaths door-to-pavement, gravel drive pads in front of houses and the
garage row, front garden boundaries (clipped hedge / low wall / tube fence with a
gate gap at the door), clothes lines and small vegetable plots behind the houses,
and on the common greens a desire-line path with benches under the old trees.
Nothing is placed in a traffic lane; heights follow ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely import affinity
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

GRAVEL = ("#e8e4dc", "#dcd8d0", "#d0ccc4")          # worn gravel, light tints only
SOIL_T = ("#b4c2d2", "#a8b8cc")                      # cool tint: keeps the soil texture's rust down
CONC = ("#a09c94", "#98948c")                        # weathered concrete for low walls and posts
BRICKW = ("#a87e64", "#96705a")                      # low brick wall courses
METAL = "#6d7073"
DRY = ("#b7b189", "#aca77f", "#c2bb92")                # multiply tints: sun-dried lawn patches

WALK_STEP = .25                                      # probe step door -> pavement


def _roads_near(bx):
    """Road centre lines whose centre lies near this cell, as LineStrings."""
    x0, y0, x1, y1 = bx.bounds
    out = []
    for r in D.roads:
        pts = [p[:2] for p in r["pts"]]
        cx, cy = np.mean(pts, 0)
        if x0 - 90 < cx < x1 + 90 and y0 - 90 < cy < y1 + 90:
            out.append((LineString(pts), r.get("width", 6.0)))
    return out


def _outward(ring, i, nrm):
    c = np.mean(np.asarray(ring), 0)
    mid = (np.asarray(ring[i]) + np.asarray(ring[(i + 1) % len(ring)])) / 2
    return nrm if np.dot(nrm, mid - c) > 0 else -nrm


def _front(b):
    """(edge i, outward normal, door point p0, unit u from door to nearest road, t_block)."""
    ring = b["ring"]; n = len(ring)
    eds = {e["i"]: e for e in b.get("edges") or []}
    i = None
    ed = b.get("entrances") or []
    if ed: i = ed[0]["edge"]
    if i is None or eds.get(i, {}).get("party", 0) > .5:
        cands = [e for e in eds.values() if e.get("road") and e.get("party", 0) < .5]
        i = min(cands, key=lambda e: e.get("road_dist", 99))["i"] if cands else i
    if i is None:
        i = (b.main_edge() or {}).get("i")
    if i is None: return None
    e = eds.get(i) or {}
    p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % n], float)
    dirv = (q - p) / max(np.hypot(*(q - p)), 1e-9)
    nrm = _outward(ring, i, np.asarray(e.get("normal") or [-dirv[1], dirv[0]], float))
    du = np.hypot(*(q - p)) / 2
    if ed and ed[0]["edge"] == i: du = float(ed[0].get("at", du))
    du = min(max(du, .5), np.hypot(*(q - p)) - .5)
    p0 = p + dirv * du
    roads = _roads_near(cell_box("c48_16"))
    best, bd = None, 1e9
    for ls, w in roads:
        t = ls.project(Point(p0))
        d = np.hypot(*(np.array(ls.interpolate(t).coords[0]) - p0)) - w / 2
        if d < bd: bd, best = d, (np.array(ls.interpolate(t).coords[0]), w)
    if best is None: return None
    rp, rw = best
    u = (rp - p0) / max(np.hypot(*(rp - p0)), 1e-9)
    return i, nrm, dirv, du, p0, u, rp


def _walk(p0, u, block, bx, tmax=42.0):
    """Metres from p0 along u until the traffic/pavement sheet (or the cell edge)."""
    t = .4
    while t < tmax:
        q = p0 + u * t
        if block.contains(Point(q)) or not bx.buffer(.5).contains(Point(q)):
            return max(.6, t - WALK_STEP)
        t += WALK_STEP
    return tmax


def _ribbon(p0, u, t_end, width, r):
    m1 = p0 + u * (t_end * .5) + np.array([-u[1], u[0]]) * r.uniform(-.7, .7)
    return LineString([p0, m1, p0 + u * t_end]).buffer(width, cap_style=2, join_style=2)


def build(cell, m, lod):
    bx = cell_box(cell)
    sf = {k: g.intersection(bx) for k, g in surfaces(cell).items() if g is not None}
    block = unary_union([g for g in (sf.get("carriageway"), sf.get("pavement")) if g is not None and not g.is_empty])
    bpoly = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", cell)}
    allb = unary_union(list(bpoly.values()))          # every footprint, own included
    bs = sorted(D.in_cell("buildings", cell), key=lambda b: b["id"])

    for b in bs:
        r = rng(b["id"], "yard")
        fr = _front(b)
        if fr is None: continue
        i, nrm, dirv, du, p0, u, rp = fr
        t_block = _walk(p0, u, block, bx)
        ring = b["ring"]; n = len(ring)

        # ---- worn footpath door -> pavement
        own = bpoly[b["id"]]
        others = unary_union([q for k, q in bpoly.items() if k != b["id"]])
        if b["kind"] != "shed" or r.random() < .3:
            g = _ribbon(p0 + u * .9, u, t_block - 1.25, .55, r).intersection(bx).difference(own).difference(others)
            if g.area > 1.5:
                mat, tint = ("gravel", r.choice(GRAVEL)) if r.random() < .65 else ("soil", r.choice(SOIL_T))
                m.drape(mat, g, .085, 2 if lod == 0 else 8, tint)

        # ---- drive pad in front (house and garage only, when the yard is deep enough)
        if b["kind"] in ("house", "yes", "garages") and t_block > 8.0 and r.random() < .6:
            c = p0 + u * max(2.2, t_block - 3.1)
            ang = math.degrees(math.atan2(u[1], u[0]))
            pad = affinity.rotate(sbox(-2.7, -1.5, 2.7, 1.5), ang, origin=(0, 0))
            pad = affinity.translate(pad, c[0], c[1]).intersection(bx)
            pad = pad.difference(own).difference(others)
            if pad.area > 6 and pad.intersection(block).area < .5:
                m.drape("gravel", pad, .07, 2, r.choice(GRAVEL))

        if lod: continue                       # lod 1: the worn paths and pads are enough
        # ---- front garden boundary with a gate gap at the door
        eds = {ee["i"]: ee for ee in b.get("edges") or []}
        e = eds.get(i) or {}
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % n], float)

        def ok(z):                                  # inside the cell, out of traffic and paving
            return bx.buffer(-.2).contains(Point(z)) and not block.contains(Point(z)) \
                and not R.in_lane(z[0], z[1], .2)

        def clear(z, buf=.25):                      # not touching any building, own included
            return not allb.buffer(buf).contains(Point(z))

        def okb(z):                                 # boundary furniture: extra room off the paving
            return ok(z) and not block.buffer(.8).contains(Point(z))

        if e.get("road") and e.get("party", 0) < .5 and np.hypot(*(q - p)) >= 4.5:
            mid = (p + q) / 2
            tb = _walk(mid, nrm, block, bx)             # wall -> pavement, along the normal
            off = min(max(tb - .5, 1.15), 10.0)         # boundary at the pavement line
            gate = p0 + nrm * off
            segs = [(p + nrm * off, gate - dirv * .95), (gate + dirv * .95, q + nrm * off)]
            segs = [(a, bb) for a, bb in segs if np.hypot(*(bb - a)) > 1.2 and all(okb(z) for z in (a, bb))
                    and okb((a + bb) / 2)
                    and all(clear(z) for z in (a, bb))
                    and LineString([a, bb]).intersection(allb.buffer(.25)).length < .02]
            kind = r.random()
            if kind < .45:                                              # clipped hedge
                for a, bb in segs:
                    kit.hedge(m, np.array([a, bb]), [ground(*a), ground(*bb)],
                              .95 + r.uniform(-.08, .15), lod, rng(b["id"], "hdg"))
            elif kind < .7:                                             # low concrete wall
                for a, bb in segs:
                    L = np.hypot(*(bb - a)); ang = math.degrees(math.atan2((bb - a)[1], (bb - a)[0]))
                    ns = max(1, int(round(L / 1.8)))
                    for k in range(ns):
                        cc = a + (bb - a) * (k + .5) / ns
                        if not okb(cc): continue
                        m.box("concrete", (cc[0], cc[1], ground(*cc) + .22), (L / ns - .05, .24, .5),
                              ang, r.choice(CONC))
            elif kind < .9:                                             # metal tube fence
                for a, bb in segs:
                    L = np.hypot(*(bb - a)); ns = max(1, int(round(L / 2.0)))
                    pts = [a + (bb - a) * k / ns for k in range(ns + 1)]
                    if not all(okb(z) for z in pts): continue
                    for cc in pts:
                        m.box("metal_dark", (cc[0], cc[1], ground(*cc) + .5), (.05, .05, 1.0), 0, METAL)
                    for k in range(ns):
                        if not okb((pts[k] + pts[k + 1]) / 2): continue
                        za, zb = ground(*pts[k]), ground(*pts[k + 1])
                        for hz in (.95, .55):
                            m.tube("metal_dark", [[*pts[k], za + hz], [*pts[k + 1], zb + hz]], .024, 4, METAL)

        # ---- dry, worn patches on the front lawn (a real lawn is never uniform)
        gg = sf.get("grass")
        if gg is not None and not gg.is_empty:
            rc = np.asarray(ring, float).mean(0)
            for k in range(1 + int(r.random() * 2.999)):
                ang = r.uniform(0, 2 * math.pi)
                cxy = rc + np.array([math.cos(ang), math.sin(ang)]) * r.uniform(2.5, 7.5)
                if not bx.buffer(-1).contains(Point(cxy)) or not clear(cxy, .3):
                    continue
                patch = affinity.rotate(sbox(-1.9, -1.2, 1.9, 1.2), math.degrees(ang), origin=(0, 0))
                patch = affinity.translate(patch, cxy[0], cxy[1]).intersection(gg) \
                    .difference(allb).difference(block)
                if patch.area > 3:
                    m.drape("grass", patch, .075, 3, r.choice(DRY))

        # ---- back yard: clothes line and a small vegetable plot behind the back wall
        if b["kind"] in ("house", "yes") and r.random() < .5 and eds:
            i2 = max(eds, key=lambda k: eds[k].get("road_dist") or -1)
            p2, q2 = np.asarray(ring[i2], float), np.asarray(ring[(i2 + 1) % n], float)
            d2 = q2 - p2; nrm2 = _outward(ring, i2, np.array([-d2[1], d2[0]]) / max(np.hypot(*d2), 1e-9))
            cc = (p2 + q2) / 2 + nrm2 * 2.3
            perp = np.array([-nrm2[1], nrm2[0]])
            a, bb = cc - perp * 1.7, cc + perp * 1.7
            if all(ok(z) and all(not qq.buffer(.5).contains(Point(z)) for qq in bpoly.values())
                   for z in (cc, a, bb)) \
                    and LineString([a, bb]).intersection(allb.buffer(.5)).length < .1:
                for pp in (a, bb):
                    m.box("wood", (pp[0], pp[1], ground(*pp) + 1.15), (.07, .07, 2.3), 0, "#8a7a68")
                m.tube("metal_dark", [[*a, ground(*a) + 2.25], [*bb, ground(*bb) + 2.25]], .008, 4, "#4a4d50")
                v = cc + nrm2 * 2.1
                plot = affinity.rotate(sbox(-1.5, -.9, 1.5, .9), math.degrees(math.atan2(nrm2[1], nrm2[0])), origin=(0, 0))
                plot = affinity.translate(plot, v[0], v[1]).intersection(bx).difference(allb)
                if plot.area > 4 and not block.contains(Point(v)):
                    m.drape("soil", plot, .07, 4, "#aebccb")

    # ---- the two common greens: desire-line paths (benches and a table come with place())
    for pts, w in (
        ([(7831.5, 1697.5), (7837.0, 1668.0), (7840.3, 1643.0), (7852.0, 1637.0)], .8),
        ([(7911.0, 1635.0), (7925.0, 1629.5), (7936.4, 1628.0), (7952.0, 1620.0)], .8),
    ):
        g = LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(bx).difference(allb)
        if g.area > 2:
            m.drape("gravel", g, .085, 2, "#dcd8d0")

    # ---- dry patches on the two common greens
    gg = sf.get("grass")
    if gg is not None and not gg.is_empty:
        rc = rng(cell, "dry")
        for x0, y0, x1, y1 in ((7836.0, 1636.0, 7862.0, 1668.0), (7920.0, 1616.0, 7960.0, 1638.0)):
            for k in range(5):
                cxy = np.array([rc.uniform(x0, x1), rc.uniform(y0, y1)])
                patch = affinity.rotate(sbox(-2.6, -1.6, 2.6, 1.6), rc.uniform(0, 360), origin=(0, 0))
                patch = affinity.translate(patch, cxy[0], cxy[1]).intersection(gg) \
                    .difference(allb).difference(block)
                if patch.area > 6:
                    m.drape("grass", patch, .075, 3, rc.choice(DRY))


def place(cell):
    """Benches under the old trees on the commons, a picnic table, waste containers
    by the shed cluster - none of them in a traffic lane."""
    r = rng(cell, "place")
    items = [
        ("furniture/bench", 7841.9, 1643.9, math.degrees(math.atan2(1652.0 - 1643.9, 7836.0 - 7841.9))),
        ("furniture/bench", 7937.8, 1629.9, math.degrees(math.atan2(1628.0 - 1629.9, 7924.0 - 7937.8))),
        ("furniture/picnic_table", 7847.5, 1636.5, 24.0),
        ("furniture/container_green", 7833.6, 1712.0, 8.0),
        ("furniture/container", 7852.6, 1690.5, -12.0),
    ]
    for name, x, y, rot in items:
        if R.in_lane(x, y, .3):
            q = R.push_out(x, y, .6)
            if q is None: continue
            x, y = q
        if not cell_box(cell).buffer(1).contains(Point(x, y)): continue
        yield name, x, y, ground(x, y) + .05, rot + r.uniform(-3, 3), 1.0