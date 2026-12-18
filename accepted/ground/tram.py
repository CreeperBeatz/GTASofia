"""Tram tracks: bed, rails, sleepers, platforms, poles and overhead wires.

Takes over the tram_bed surface class (ballast). Track centre lines come from
D.tram and from roads of kind rail_tram; the two sources overlap heavily, so
lines that run within DUP of an already accepted one are trimmed away.

  - separate bed (tram_bed area): ballast + concrete sleepers, rails on top
  - in-street track: grooved rails laid straight on the asphalt / paving
  - platforms at D.points tram_stop: paved slab with a yellow edge line
  - paved strip: wherever the line runs beside a pavement, the whole gap between
    the ballast (or the road) and the pavement gets a slab paving at pavement
    height with the yellow edge line at the ballast side - the map only marks
    short tram_stop platforms, the rest used to render as bare yard soil and a
    saturated grass band ("building site" at eye height)
  - concrete poles every 30-35 m beside the track with a cross-span; the
    contact wire runs 5.5 m above the rail head, messenger wire above it
  - trolleybus: double wires over streets tagged trolley_wire / trolleybus

Depot service tracks (service=yard / siding / spur) get rails and sleepers
but no catenary; dense cells (>1.5 km of track) use double sleeper pitch.

Wires are lod 0 only. Pole positions follow one rule in both lods (they are
computed from arc length along the FULL track, so they line up cell to cell).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks.mesh import _offset
import ground.terrain as T

T.DONE |= {"tram_bed"}

GAUGE = 1.009                          # m, Sofia narrow gauge
RAIL_W = 0.07                          # rail head width
RAIL_OFF = GAUGE / 2 + RAIL_W / 2      # rail centre from track centre: 0.5395
SLOT_W, SLOT_D = 0.011, 0.035          # half width / depth of the flange groove
SLEEP_L, SLEEP_W, SLEEP_H = 2.5, 0.24, 0.16
SLEEP_PITCH = 0.68
SLEEP_Z0 = 0.02                        # sleeper bottom above the ballast
RAIL_BED_H = 0.11                      # rail height above the sleeper head
STREET_H = 0.09                        # rail height above the asphalt
WIRE_CLEAR = 5.5                       # contact wire above the rail head
RISE, SAG = 0.9, 0.55                  # messenger above contact at supports / sag at mid-span
ZIGZAG = 0.12                          # lateral stagger of the contact wire
POLE_OFF = {"bed": 3.4, "street": 2.9}
POLE_FAR = 6.8                            # fallback when the near side is occupied by another track
POLE_CLEAR = 2.2                          # a pole stays this far from any other centre line
POLE_R = 0.11
POLE_TOP = 1.5                           # pole top above the cross-span arm (real poles ~9 m)
PLAT_W, PLAT_H, PLAT_OFF = 3.0, 0.22, 2.75
PAVE_Z = 0.13                    # strip paving at pavement height (paths.py PAVE_Z)
STRIP_HALF = 9.0                 # search corridor: how far from the track centre a pavement may sit
STRIP_MIN_W = 1.2                # a gap narrower than this is not a platform strip
STRIP_MIN_A = 25.0               # m2: slivers are ignored
STRIP_CHUNK = 30.0               # slab tint changes per chunk so the strip is not one flat colour
YELLOW = "#c9a227"               # worn ochre edge line, same as the platform's
SLAB_TINTS = ("#d8d2c4", "#cac4b6", "#bcb6a8", "#d0cabc")   # dusty tan slabs, never fresh white
DUP = 1.2                              # centre lines closer than this are one track
DECK_CLEAR = 4.8                       # no catenary pole this close to a bridge deck (structures.py owns it)
WIRE_R = 0.02
TROL_OFF, TROL_H = 0.45, 5.8
RAIL_TINT = "#7d7469"                   # rusty web, toned head: rails read dark, not pale
BALLAST_DZ = 0.03                       # keeps the bed clear of yard/industrial pads drawn at 0

# grooved rail cross-section, left side up over the head (open at the bottom)
def _profile(h):
    w = RAIL_W / 2
    return [(-w, 0), (-w, h), (-SLOT_W, h), (-SLOT_W, h - SLOT_D), (SLOT_W, h - SLOT_D), (SLOT_W, h), (w, h), (w, 0)]
PROF_BED, PROF_STREET = _profile(RAIL_BED_H), _profile(STREET_H)
# plain head for depot service tracks: the flange groove only reads in-street
def _plain(h):
    w = RAIL_W / 2
    return [(-w, 0), (-w, h), (w, h), (w, 0)]
PLAIN_BED, PLAIN_STREET = _plain(RAIL_BED_H), _plain(STREET_H)

_C = {}


def _parts(g):
    return [q for q in shapely.get_parts(g) if q.geom_type == "LineString" and q.length > 2]


def _lines():
    """All tram track centre lines, de-duplicated: D.tram + rail_tram roads.
    Each line carries svc=True for depot service tracks (yard / siding / spur),
    which get rails but no catenary. Bridge tracks belong to structures.py."""
    if "lines" in _C: return _C["lines"]
    from ks import roads as R
    cands, brs = [], []
    for r in D.roads:
        if r["kind"] != "rail_tram" or r.get("tunnel") or len(r["pts"]) <= 1: continue
        if R.kind(r) == "bridge":
            g = LineString(r["pts"]); shapely.prepare(g)      # block D.tram fragments, draw nothing
            brs.append(g)
            continue
        cands.append((LineString(r["pts"]), r["id"], any(k == "service" for k in (r.get("tags") or {}))))
    cands.sort(key=lambda c: -c[0].length)                 # long ways first: they win
    cands += [(LineString(t["pts"]), "t%d" % i, False) for i, t in enumerate(D.tram) if len(t["pts"]) > 1]
    acc = []                                               # [(bounds, prepared, geom)]
    for g in brs: acc.append((g.bounds[0], g.bounds[1], g.bounds[2], g.bounds[3], g, g))
    out = []

    def _far(p):
        for x0, y0, x1, y1, pg, _ in acc:
            if x0 - DUP <= p.x <= x1 + DUP and y0 - DUP <= p.y <= y1 + DUP and shapely.distance(pg, p) <= DUP:
                return False
        return True

    for g, lid, svc in cands:
        if g.length < 6: continue
        n = max(8, int(g.length / 6))
        pts = [g.interpolate(g.length * i / (n - 1)) for i in range(n)]
        runs, cur = [], []
        for p in pts:
            if _far(p):
                if cur and p.distance(cur[-1]) > 18: runs.append(cur); cur = []
                cur.append(p)
            elif len(cur) > 1: runs.append(cur); cur = []
        if len(cur) > 1: runs.append(cur)
        runs = [r for r in runs if len(r) > 1 and LineString(r).length >= 8]
        if not runs: continue
        geom = LineString(runs[0]) if len(runs) == 1 else shapely.unary_union([LineString(r) for r in runs])
        shapely.prepare(geom)
        acc.append((geom.bounds[0], geom.bounds[1], geom.bounds[2], geom.bounds[3], geom, geom))
        out.append(dict(g=geom, id=lid, svc=svc, bb=geom.bounds))
    _C["decks"] = [(g.bounds[0], g.bounds[1], g.bounds[2], g.bounds[3], g) for g in brs]
    _C["lines"] = out
    return out


def _tan(g, s):
    a, b = g.interpolate(max(0, s - 0.6)), g.interpolate(min(g.length, s + 0.6))
    d = np.array([b.x - a.x, b.y - a.y]); l = np.hypot(*d)
    return d / l if l > 1e-9 else np.array([1.0, 0.0])


def _flat(g):
    x0, y0, x1, y1 = g.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1 + 6, 12), np.arange(y0, y1 + 6, 12))
    z = ground(xs.ravel(), ys.ravel())
    return bool(z.max() - z.min() < 0.5)


def _railtop(p, bedp):
    """Height of the rail head above the terrain at p."""
    return SLEEP_Z0 + SLEEP_H + RAIL_BED_H if bedp is not None and shapely.distance(bedp, p) < 1.0 else STREET_H


def build(cell, m, lod):
    bx = cell_box(cell)
    bed = surfaces(cell).get("tram_bed")
    bedp = bed if bed is not None and not bed.is_empty else None
    if bedp is not None: shapely.prepare(bedp)

    # --- ballast bed
    if bedp is not None:
        m.drape("ballast", bed, BALLAST_DZ, 16 if lod else (8 if _flat(bed) else 4))

    lines = _lines()
    bb = bx.bounds
    # --- platforms at tram stops first: catenary poles must not stand on them
    if "stops" not in _C: _C["stops"] = D.points.get("tram_stop", [])
    plats = []
    for st in _C["stops"]:
        if st["cell"] != cell: continue
        _platform(m, st, lines, bx, plats)
    jobs, tot = [], 0.0
    for L in lines:
        x0, y0, x1, y1 = L["bb"]
        if x1 < bb[0] or x0 > bb[2] or y1 < bb[1] or y0 > bb[3]: continue
        g = L["g"]
        if not shapely.intersects(g, bx): continue
        clip = g.intersection(bx)
        parts = _parts(clip)
        if not parts: continue
        tot += sum(p.length for p in parts)
        jobs.append((L, parts))
    pitch = SLEEP_PITCH if tot <= 1500 else SLEEP_PITCH * 2   # dense yards: coarser sleepers
    for L, parts in jobs:
        g = L["g"]
        r = rng(L["id"], "tram")
        seg = r.uniform(30, 35); ph = r.uniform(0, seg)
        side = 1 if r.random() < 0.5 else -1
        # --- rails and sleepers
        for part in parts:
            _rails(m, part, g, bedp, lod, pitch, L["svc"], L["id"])
        # --- poles, catenary (not on depot service tracks)
        if not L["svc"]:
            _catenary(m, g, parts, seg, ph, side, bedp, lod, bx, L["id"], plats)

    # --- paved strip along the whole stretch beside a pavement, not just at mapped stops
    _strips(m, cell, bx, jobs, plats, bedp, lod)

    # --- trolleybus double wires
    if lod == 0:
        if "trol" not in _C:
            _C["trol"] = [(LineString(r["pts"]), r["id"]) for r in D.roads
                          if len(r["pts"]) > 1 and any("trolley" in k.lower() or "trolley" in str(v).lower()
                                                       for k, v in r.get("tags", {}).items())]
        for g, lid in _C["trol"]:
            x0, y0, x1, y1 = g.bounds
            if x1 < bb[0] or x0 > bb[2] or y1 < bb[1] or y0 > bb[3]: continue
            for part in _parts(g.intersection(bx)):
                for sgn in (1, -1):
                    off = _offset(np.asarray(part.coords)[:, :2], sgn * TROL_OFF)
                    m.tube("metal_dark", np.column_stack([off, ground(off[:, 0], off[:, 1]) + TROL_H]),
                           WIRE_R, sides=3, caps=False, color="#565a5e")


def _rails(m, part, g, bedp, lod, pitch, svc, lid):
    """Grooved rails along one clipped part, split where the track leaves the bed.
    Collinear vertices are merged (straight yard tracks become long chords);
    vertices where the track crosses the bed edge are re-inserted exactly."""
    part = part.simplify(0.05)
    coords = [(c[0], c[1]) for c in part.coords]
    if len(coords) < 2: return
    if bedp is not None:
        bbnd = bedp.boundary
        out = [coords[0]]
        for a, b in zip(coords, coords[1:]):
            seg = LineString([a, b])
            ix = bbnd.intersection(seg)
            qs = [q for q in getattr(ix, "geoms", [ix]) if q.geom_type == "Point"]
            for q in sorted(qs, key=lambda q: seg.project(q)): out.append((q.x, q.y))
            out.append(b)
        coords = out
    pts = [coords[0]]
    for a, b in zip(coords, coords[1:]):
        la = math.dist(a, b)
        if la > 30:
            k = int(la // 25)
            pts += [((a[0] + (b[0] - a[0]) * i / k), (a[1] + (b[1] - a[1]) * i / k)) for i in range(1, k)]
        pts.append((b[0], b[1]))
    ib = [bedp is not None and shapely.distance(bedp, Point(p)) < 1.0 for p in pts]
    runs, cur, cur_ib = [], [], ib[0]
    for p, b in zip(pts, ib):
        if b != cur_ib and len(cur) > 1: runs.append((LineString(cur), cur_ib)); cur = []
        cur_ib = b; cur.append(p)
    if len(cur) > 1: runs.append((LineString(cur), cur_ib))
    for run, in_bed in runs:
        if in_bed and lod == 0: _sleepers(m, run, g, pitch, lid)
        r2 = np.asarray([c for c in run.coords])[:, :2]
        z = (lambda xs, ys: ground(xs, ys) + SLEEP_Z0 + SLEEP_H) if in_bed else (lambda xs, ys: ground(xs, ys))
        prof = ((PLAIN_BED if in_bed else PLAIN_STREET) if svc else (PROF_BED if in_bed else PROF_STREET))
        for sgn in (1, -1):
            if lod == 0:
                m.sweep("rail", prof, _offset(r2, sgn * RAIL_OFF), z=z, color=RAIL_TINT)
            else:
                m.ribbon("rail", r2, RAIL_W, z, offset=sgn * RAIL_OFF, color=RAIL_TINT)


def _sleepers(m, run, g, pitch, lid):
    """Concrete sleepers on a pitch grid of the GLOBAL arc length (continuous across cells).
    Top face only: the sides stay buried in the ballast. Per-sleeper stain so the
    row does not read as one repeated plate."""
    s0, s1 = g.project(Point(run.coords[0])), g.project(Point(run.coords[-1]))
    for k in range(math.ceil(s0 / pitch), math.floor(s1 / pitch) + 1):
        s = k * pitch
        p = g.interpolate(s)
        d = _tan(g, s); nrm = np.array([-d[1], d[0]])
        zt = ground(p.x, p.y) + SLEEP_Z0 + SLEEP_H
        w, l = SLEEP_W / 2, SLEEP_L / 2
        Q = lambda a, b: (p.x + d[0] * a + nrm[0] * b, p.y + d[1] * a + nrm[1] * b)
        f = rng(lid + "#" + str(k), "slp").uniform(0.84, 1.06)
        col = "#%02x%02x%02x" % (min(255, int(0xa2 * f)), min(255, int(0x9d * f)), min(255, int(0x92 * f)))
        m.quad("concrete", (*Q(-w, -l), zt), (*Q(w, -l), zt), (*Q(w, l), zt), (*Q(-w, l), zt), color=col)


def _zig(s, ph, seg):
    """Contact-wire stagger: linear between supports, alternating side."""
    u = (s - ph) / seg
    k = math.floor(u); t = u - k
    a = ZIGZAG if k % 2 == 0 else -ZIGZAG
    b = ZIGZAG if (k + 1) % 2 == 0 else -ZIGZAG
    return a + (b - a) * t


def _pole_clear(x, y, self_id):
    for L in _lines():
        if L["id"] == self_id: continue
        x0, y0, x1, y1 = L["bb"]
        if not (x0 - POLE_CLEAR <= x <= x1 + POLE_CLEAR and y0 - POLE_CLEAR <= y <= y1 + POLE_CLEAR): continue
        if shapely.distance(L["g"], Point(x, y)) < POLE_CLEAR: return False
    return True


def _catenary(m, g, parts, seg, ph, side, bedp, lod, bx, self_id, plats):
    """Poles at fixed arc-length stations; contact + messenger wire, lod 0 only."""
    inb = bx.buffer(-1.0)
    stations = [s for s in np.arange(ph, g.length, seg) if inb.contains(g.interpolate(s))]
    for part in parts:
        s0, s1 = g.project(Point(part.coords[0])), g.project(Point(part.coords[-1]))
        if lod: continue
        ss = np.unique(np.append(np.arange(s0, s1, 10.0), [s1, s0]))
        cw, mw, lat = [], [], []
        for s in ss:
            p = g.interpolate(s)
            d = _tan(g, s); nrm = np.array([-d[1], d[0]])
            zc = ground(p.x, p.y) + _railtop(p, bedp) + WIRE_CLEAR
            la = _zig(s, ph, seg)
            u = min(1.0, max(0.0, (s - ph) / seg - math.floor((s - ph) / seg)))
            zm = zc + RISE - SAG * 4 * u * (1 - u)
            q = (p.x + nrm[0] * la, p.y + nrm[1] * la)
            cw.append((q[0], q[1], zc)); mw.append((q[0], q[1], zm)); lat.append(la)
        m.tube("metal_dark", cw, WIRE_R, sides=3, caps=False, color="#565a5e")
        m.tube("metal_dark", mw, WIRE_R * 0.8, sides=3, caps=False, color="#565a5e")
        for s in np.arange(s0 + 4, s1 - 1, 18):         # droppers
            p = g.interpolate(s); d = _tan(g, s); nrm = np.array([-d[1], d[0]])
            la = _zig(s, ph, seg)
            zc = ground(p.x, p.y) + _railtop(p, bedp) + WIRE_CLEAR
            u = min(1.0, max(0.0, (s - ph) / seg - math.floor((s - ph) / seg)))
            zm = zc + RISE - SAG * 4 * u * (1 - u)
            x, y = p.x + nrm[0] * la, p.y + nrm[1] * la
            m.tube("metal_dark", [(x, y, zc), (x, y, zm - 0.02)], 0.012, sides=3, caps=False, color="#565a5e")
    # --- poles with cross-span
    for s in stations:
        p = g.interpolate(s)
        d = _tan(g, s); nrm = np.array([-d[1], d[0]])
        off = POLE_OFF["bed"] if bedp is not None and shapely.distance(bedp, p) < 1.0 else POLE_OFF["street"]
        spot = None
        for o in (off, POLE_FAR, -off):
            x, y = p.x + nrm[0] * side * o, p.y + nrm[1] * side * o
            if not inb.contains(Point(x, y)): continue
            if not _pole_clear(x, y, self_id): continue
            if any(shapely.distance(q, Point(x, y)) < 0.4 for q in plats): continue   # not on the platform
            if any(x0 - DECK_CLEAR <= x <= x1 + DECK_CLEAR and y0 - DECK_CLEAR <= y <= y1 + DECK_CLEAR
                   and shapely.distance(pg, Point(x, y)) < DECK_CLEAR
                   for x0, y0, x1, y1, pg in _C.get("decks", ())): continue          # not through a bridge deck
            spot = (x, y); break
        if spot is None: continue
        x, y = spot
        zb = ground(x, y)
        la = _zig(s, ph, seg)
        wx, wy = p.x + nrm[0] * la, p.y + nrm[1] * la
        zc = ground(wx, wy) + _railtop(p, bedp) + WIRE_CLEAR
        za = zc + RISE                                     # cross-span height
        m.tube("concrete", [(x, y, zb), (x, y, za + POLE_TOP)], POLE_R, sides=3, color="#9b9994")
        if lod: continue
        m.tube("metal_dark", [(x, y, za), (wx, wy, za)], 0.03, sides=3, caps=False, color="#565a5e")
        m.tube("metal_dark", [(x, y, za + POLE_TOP - 0.1), (x + (wx - x) * 0.55, y + (wy - y) * 0.55, za + 0.05)],
               0.02, sides=3, caps=False, color="#565a5e")


def _platform(m, st, lines, bx, plats):
    x, y = float(st["x"]), float(st["y"])
    best, bd = None, 30.0
    for L in lines:
        d = shapely.distance(L["g"], Point(x, y))
        if d < bd: best, bd = L, d
    if best is None: return
    g = best["g"]
    p = g.interpolate(g.project(Point(x, y)))
    d = _tan(g, g.project(Point(x, y))); nrm = np.array([-d[1], d[0]])
    r = rng(x, y, "plat")
    want = 1 if r.random() < 0.5 else -1
    hl = r.uniform(19, 26)
    hw = PLAT_W / 2
    def ring_of(sgn):
        c = np.array([x, y]) + nrm * sgn * PLAT_OFF
        return c, Polygon([(c[0] + d[0] * a + nrm[0] * b, c[1] + d[1] * a + nrm[1] * b)
                           for a, b in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))])
    near = [L2 for L2 in lines if L2 is not best and shapely.distance(L2["g"], Point(x, y)) < 40]
    def score(sgn):                                        # platform must not swallow the other track
        return min([shapely.distance(ring_of(sgn)[1], L2["g"]) for L2 in near] or [99.0])
    side = want if score(want) >= score(-want) else -want
    c, poly = ring_of(side)
    if any(poly.intersection(q).area > 0.3 * poly.area for q in plats): return
    plats.append(poly)
    poly = poly.intersection(bx)
    if poly.is_empty: return
    for q in ([poly] if poly.geom_type == "Polygon" else poly.geoms):
        if q.geom_type != "Polygon" or q.area < 4: continue
        rg = list(q.exterior.coords)[:-1]
        z1 = ground(c[0], c[1]) + PLAT_H
        z0 = float(np.min(ground(np.array(rg)[:, 0], np.array(rg)[:, 1]))) - 0.25
        m.prism("kerb", rg, z0, z1, top_mat="paving")
        e0 = (c[0] - d[0] * hl - nrm[0] * side * (hw - 0.17), c[1] - d[1] * hl - nrm[1] * side * (hw - 0.17))
        e1 = (c[0] + d[0] * hl - nrm[0] * side * (hw - 0.17), c[1] + d[1] * hl - nrm[1] * side * (hw - 0.17))
        e = LineString([e0, e1]).intersection(bx)
        for part in _parts(e):
            m.ribbon("flat", np.asarray(part.coords)[:, :2], 0.3, z1 + 0.02, color="#c9a227")


def _strips(m, cell, bx, jobs, plats, bedp, lod):
    """Paved slab over the whole strip between the ballast (or the road) and the
    pavement wherever the line runs beside a pavement. The map marks only short
    tram_stop platforms; the rest of that strip used to render as bare yard soil
    and a saturated grass band. The paving is draped at pavement height (0.13)
    over everything the terrain had there (grass at 0.06 stays hidden underneath),
    with the yellow edge line kept at the ballast side. Depot service tracks are
    excluded, and the strip never covers a mapped platform's own edge line, a
    bridge deck or another surface that must stay visible (road, water, building).
    """
    S = surfaces(cell)

    def grab(k):
        g = S.get(k)
        return g if g is not None and not g.is_empty else None

    pave = grab("pavement")
    pp = grab("path_paved")
    if pp is not None:
        pave = shapely.union_all([pave, pp]) if pave is not None else pp
    if pave is None or not jobs:
        return
    pave_near = pave.buffer(STRIP_HALF + 1.0)
    bed = bedp
    holes = [g for g in (grab(k) for k in ("carriageway", "cycleway", "parking", "path_unpaved",
                                           "water", "steps", "building", "pavement", "path_paved")) if g is not None]
    decks = _C.get("decks", ())
    pieces = []
    for L, parts in jobs:
        if L["svc"]:
            continue
        for part in parts:
            s = part.buffer(STRIP_HALF)
            if bed is not None:
                s = s.difference(bed)
            for h in holes:
                s = s.difference(h)
            s = s.intersection(pave_near).intersection(bx)
            for q in shapely.get_parts(s):
                if q.geom_type != "Polygon" or q.area < STRIP_MIN_A:
                    continue
                if q.buffer(-STRIP_MIN_W / 2).is_empty:           # a sliver, not a strip
                    continue
                if q.buffer(0.4).intersection(pave).area < 1.5:   # pavement must border it
                    continue
                if bed is not None and q.buffer(0.4).intersection(bed).area < 1.0:
                    continue                                      # must touch the ballast
                if any(shapely.intersects(q, pg.buffer(1.0)) for *_b, pg in decks):
                    continue                                      # never over a bridge deck
                pieces.append(q)
    if not pieces:
        return
    u = shapely.union_all(pieces)                                 # overlapping lines merge, no flicker
    polys = [q for q in shapely.get_parts(u) if q.geom_type == "Polygon" and q.area >= 2]
    if lod:
        for q in polys:
            m.drape("paving_slab", q, PAVE_Z, 16, "#c9c4b8")
        return
    for q in polys:                                               # slab tint per 30 m chunk
        x0, y0, x1, y1 = q.bounds
        k0 = math.floor(x0 / STRIP_CHUNK)
        k1 = math.floor(x1 / STRIP_CHUNK)
        for k in range(k0, k1 + 1):
            piece = q.intersection(sbox(k * STRIP_CHUNK, y0 - 1.0, (k + 1) * STRIP_CHUNK, y1 + 1.0))
            if piece.is_empty or piece.area < 1.0:
                continue
            tint = rng((cell, k, round(y0)), "striptint").choice(SLAB_TINTS)
            for part in shapely.get_parts(piece):
                if part.geom_type == "Polygon" and part.area >= 1.0:
                    m.drape("paving_slab", part, PAVE_Z, 8, tint)
    if bed is None:
        return
    # --- yellow edge line where the strip meets the ballast
    edge = u.boundary.intersection(bed.buffer(0.5))
    runs = [part for L, parts in jobs if not L["svc"] for part in parts]
    zz = lambda xs, ys: ground(xs, ys) + PAVE_Z + 0.02
    for q in shapely.get_parts(edge):
        if q.geom_type != "LineString" or q.length < 1.5:
            continue
        mid = q.interpolate(q.length / 2)
        if any(pl.buffer(0.3).covers(mid) for pl in plats):
            continue                                              # the stop platform draws its own line
        m.ribbon("flat", _pull_in(q, runs), 0.3, zz, YELLOW)


def _pull_in(line, runs):
    """Move boundary points 0.25 m AWAY from the nearest track centre: the strip edge
    sits on the ballast boundary, so the line is pushed onto the paving, never
    overhanging the ballast."""
    out = []
    for x, y in line.coords:
        p = Point(x, y)
        best, bd = None, 1e9
        for g in runs:
            q = g.interpolate(g.project(p))
            d = math.hypot(q.x - x, q.y - y)
            if d < bd:
                best, bd = q, d
        if best is None or bd < 1e-6:
            out.append((x, y))
            continue
        f = min(0.25 / bd, 0.6)
        out.append((x + (x - best.x) * f, y + (y - best.y) * f))
    return out