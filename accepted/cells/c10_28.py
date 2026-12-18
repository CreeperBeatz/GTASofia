"""Cell c10_28 (Товарна гара Захарна фабрика, freight siding of the sugar factory):
the ballast beds, sleepers and rails of the freight tracks that cross the yard
(no ground module builds rail_rail track), one rusty goods wagon standing on
the straight, worn dirt tracks between the two old houses and the service road,
a concrete loading apron at the west end of the warehouse, and a few containers
and bins.  Nothing tall goes into a traffic lane or into a building."""
import math
import shapely
from shapely.geometry import LineString, box as SBox
from ks import D, ground, rng, cell_box

# ---------------------------------------------------------------- constants
PAVE_Z = 0.13        # paved path / apron top above terrain
UNPAVE_Z = 0.10      # dirt track: above the 0.06 yard, below the pavement
GAUGE_OFF = 0.7175   # rail centre from track centre (1435 gauge)
SLEEP_STEP = 0.85    # sleeper pitch, m
RUST = ("#6f4a38", "#66443a", "#71503f", "#5f4a3e", "#575049")   # sun-bleached rust, kept grey-brown
DIRT_DARK = ("#b0a48e", "#a89c86", "#9d9184")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- helpers (copied, cell files stand alone)
def _near_box(cell):
    return SBox(*cell_box(cell).bounds)


def _blocked(cell):
    """Traffic lanes (as the checker measures them, plus room for the 2.5 m
    sleepers) and building footprints (plus room for the ballast): track
    centrelines stop 1.75 m clear of both."""
    near = _near_box(cell).buffer(30)
    from ks import roads as R
    lanes = [R.line(r).buffer(r["width"] / 2 - .1 + 1.6, cap_style=2)
             for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    b = shapely.union_all(lanes) if lanes else SBox(1e9, 1e9, 1e9 + 1, 1e9 + 1)
    hs = [p.poly().buffer(1.5) for p in D.buildings if p.poly().intersects(near)]
    if hs:
        b = b.union(shapely.union_all(hs))
    return b.buffer(.25)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _wagon(m, ln, t, lod, r, blocked, cb):
    """One rusty covered goods wagon standing on the rails at fraction t of ln.
    Skipped when the 13 x 3 m footprint would stand in a lane, against a wall
    or past the cell edge."""
    L = ln.length
    p = ln.interpolate(t * L)
    a = ln.interpolate(max(0.0, t * L - 1.0))
    b = ln.interpolate(min(L, t * L + 1.0))
    ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    foot = shapely.box(-6.7, -1.6, 6.7, 1.6)
    ca0, sa0 = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    foot = shapely.affinity.rotate(shapely.affinity.translate(foot, p.x, p.y), ang, origin=(p.x, p.y))
    if foot.intersects(blocked) or not cb.contains(foot):
        return False
    ca, sa = ca0, sa0
    gz = ground(p.x, p.y)
    def put(dx, dy, dz):
        return (p.x + dx * ca - dy * sa, p.y + dx * sa + dy * ca, gz + dz)
    body = r.choice(RUST)
    m.box("metal_dark", put(0, 0, .78), (12.6, 2.9, .3), ang, "#43464a")            # underframe
    for s in (-1, 1):                                                                 # bogies
        m.box("metal_dark", put(s * 4.3, 0, .55), (2.3, 2.2, .5), ang, "#3a3d40")
    m.box("metal", put(0, 0, 2.15), (12.2, 2.85, 2.4), ang, body)                    # body
    m.box("metal", put(0, 0, 3.42), (12.4, 2.95, .16), ang, "#5c564c")               # roof
    for s in (-1, 1):                                                                 # sliding doors
        m.box("metal", put(s * 1.2, 1.45 * (1 if s > 0 else -1), 2.05), (2.1, .07, 2.2), ang,
              r.choice(RUST), bottom=False)
    if lod == 0:
        for s in (-1, 1):                                                             # buffer beams + stanchions
            m.box("metal_dark", put(s * 6.35, 0, .95), (.18, 2.9, .5), ang, "#3a3d40")
        for u in (-4.5, -1.5, 1.5, 4.5):
            for s in (-1, 1):
                m.box("metal_dark", put(u, s * 1.46, 2.15), (.14, .08, 2.4), ang, "#4a4438", bottom=False)
    return True


def _tracks(m, cell, lod, r, blocked, cb):
    """Ballast, sleepers and rails for every rail_rail road piece inside the cell.
    Pieces are cut where they cross a road or enter a building; near-duplicates
    (the same track listed by two roads) are drawn once."""
    taken = []
    for rd in D.roads:
        if rd["kind"] != "rail_rail" or rd.get("tunnel") or len(rd["pts"]) < 2:
            continue
        ln = LineString([p[:2] for p in rd["pts"]])
        if not ln.intersects(cb):
            continue
        cut = ln.intersection(cb).difference(blocked)
        for g in getattr(cut, "geoms", [cut]):
            if not isinstance(g, LineString) or g.length < 6:
                continue
            mid = shapely.Point(g.interpolate(.5 * g.length))
            if any(t.distance(mid) < .35 for t in taken):
                continue
            taken.append(g)
            _track_piece(m, g, lod, r)
    return taken


def _track_piece(m, ln, lod, r):
    L = ln.length
    if lod >= 1:                                       # far: a flat ballast band only
        m.drape("ballast", ln.buffer(1.6, cap_style=2, join_style=2), .10, 8)
        return
    n = max(2, int(L / 3.0) + 1)
    pts = [(ln.interpolate(L * i / (n - 1)).x, ln.interpolate(L * i / (n - 1)).y) for i in range(n)]
    # open path (closed=True would wrap the polyline into a loop and spike the
    # mitres 4.5 m past the ends); the cross-sections stay open below
    m.sweep("ballast", [(-1.8, 0.0), (-1.15, .22), (1.15, .22), (1.8, 0.0)], pts, z=ground, closed=False, caps=True)
    for s in (-GAUGE_OFF, GAUGE_OFF):
        m.sweep("rail", [(s - .035, .30), (s + .035, .30), (s + .035, .47), (s - .035, .47)],
                pts, z=ground, closed=False, caps=True, color="#8e8b85")   # weathered steel, not chrome
    k = 0
    while k * SLEEP_STEP + .3 < L:
        t = k * SLEEP_STEP + .3
        p = ln.interpolate(t)
        a = ln.interpolate(max(t - .3, 0.0))
        b = ln.interpolate(min(t + .3, L))
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy) or 1.0
        ang = math.degrees(math.atan2(dy / d, dx / d)) + 90   # long axis across the track
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        hx, hy, ax, ay = ca * 1.25, sa * 1.25, -sa * .12, ca * .12   # half length, half thickness
        z = ground(p.x, p.y) + .36
        m.quad("wood", (p.x - hx - ax, p.y - hy - ay, z), (p.x + hx - ax, p.y + hy - ay, z),
               (p.x + hx + ax, p.y + hy + ay, z), (p.x - hx + ax, p.y - hy + ay, z), "#6b5c49")
        k += 1


# ---------------------------------------------------------------- ground plan
# worn dirt tracks: service road -> the two houses at the south end
PATHS = [
    ([(253, 4097), (249, 4086), (245, 4074), (240, 4063)], 2.2),
    ([(246, 4070), (250, 4058), (253, 4047), (254, 4042)], 1.8),
    ([(243, 4062), (236, 4058), (231, 4062)], 1.6),          # between the two houses
    # house door to the yard gate, along the fence
    ([(256, 4104), (262, 4108), (268, 4112)], 1.8),
]
# concrete apron at the west end of the freight warehouse + gravel pad by the gate
APRONS = [
    ((243.5, 4123.5), (253.0, 4140.0)),
    ((259.0, 4108.0), (272.0, 4118.0)),
]


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "gara")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    blocked = _blocked(cell)
    cb = _near_box(cell)
    pieces = _tracks(m, cell, lod, r, blocked, cb)
    if fine:
        for pts, w in PATHS:
            _ribbon(m, pts, w, "gravel", "#c3b9a3", UNPAVE_Z, step, r, True, DIRT_DARK + DIRT_LIGHT)
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, PAVE_Z, 8, "#a9a59d")
            for _ in range(2):                                # oil stains, patched pours
                cx = r.uniform(min(x0, x1) + .4, max(x0, x1) - .4)
                cy = r.uniform(min(y0, y1) + .4, max(y0, y1) - .4)
                s = r.uniform(.3, .8)
                m.drape("concrete", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7),
                        PAVE_Z + .02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        # one rusty wagon on the longest straight piece, clear of the warehouse
        if pieces:
            ln = max(pieces, key=lambda g: g.length)
            if ln.length > 20:
                if not _wagon(m, ln, .5, lod, r, blocked, cb) and ln.length > 30:
                    _wagon(m, ln, .3, lod, r, blocked, cb)
                if ln.length > 55 and r.random() < .7:
                    _wagon(m, ln, .18, lod, r, blocked, cb)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/container", 347.0, 4131.0, 15),           # east of the warehouse, in the yard
        ("furniture/container_green", 353.5, 4128.5, -8),
        ("furniture/bin_steel", 231.0, 4070.0, 20),           # west of house m2023924068, off the service road
        ("furniture/bin_steel", 247.0, 4043.0, 130),          # west of house m2025724039
        ("furniture/bollard", 260.5, 4104.5, 0),              # yard gate, east of the service road
        ("furniture/bollard", 263.0, 4101.5, 0),
        ("furniture/cabinet", 268.0, 4113.5, 200),            # switch cabinet by the gate
        ("vehicles/ducato", 251.0, 4093.0, 205),              # van parked off the service road
    ):
        yield n, x, y, ground(x, y) + (.10 if y > 4105 else 0.0), rot + r.uniform(-6, 6), 0.95 + .1 * r.random()