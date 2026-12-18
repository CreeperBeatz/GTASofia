"""c18_20 — 'Опълченска', Vazrazhdane. Street-level detail.

- worn concrete slab paving over the bare/yard gaps in front of the
  Пиротска shop street (the tenement plasters and shopfronts are overrides),
- cafe tables, planters in front of the shops (no props module has cafe
  furniture yet), benches, bike racks, a post box and a fire hydrant,
- patched plaza paving around both Опълченска metro entrances (the entrance
  boxes themselves are built by gen/ground/structures.py).

Everything is metres, z-up, absolute cell coords.
"""
import math

from shapely.geometry import Point, box

from ks import D, ground, rng, surfaces

CELL = 'c18_20'

# the shop strip along Пиротска: buildings stop at y2575.5..2578.5, the road
# bed starts at ~2596.5; the yard gaps in between get slab paving
STRIP = box(1849, 2575.5, 1981, 2596.6)
METRO = ((1937.29, 2431.49), (1946.18, 2464.29))
PLAZA_R = 7.5
# entrance plinth outer half sizes 1.88 x 1.38 (gen/ground/structures.py
# a,b = 1.6,1.1 + KERB_W 0.28); the plaza patch keeps a hole for it so the
# two surfaces never cross (the plinth top stands above the sheet anyway)
PLAZA_HOLE = box(-1.98, -1.48, 1.98, 1.48)

# classes the ground modules already pave: never drape over them
PAVED = ('building', 'carriageway', 'tram_bed', 'pavement', 'path_paved',
         'cycleway', 'steps', 'cut', 'parking')

SLAB = ['#b7b1a5', '#c0b9ac', '#aca79b', '#b3aa9c', '#c4bcb0', '#a8a49a']
PLAZA_T = ['#a8a49c', '#9e9a92', '#b0aca3']

_cache = {}


def _free(g, sf):
    """Area of g that no ground module covers and no building stands on."""
    for k in PAVED:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    for b in D.buildings:
        p = b.poly()
        if p is not None and g.intersects(p):
            g = g.difference(p)
    return g


def _areas():
    if not _cache:
        sf = surfaces(CELL)
        strip = _free(STRIP, sf)
        plazas = []
        for (ex, ey) in METRO:
            disc = Point(ex, ey).buffer(PLAZA_R, 24).difference(
                box(ex - 1.98, ey - 1.48, ex + 1.98, ey + 1.48))
            plazas.append(_free(disc, sf))
        _cache['strip'], _cache['plazas'] = strip, plazas
    return _cache


def _worn(m, mat, g, dz, tints, seed):
    """Slab paving in 10 m chunks, each with its own faint tint, so the
    sidewalk reads as patched concrete instead of one flat sheet."""
    r = rng(seed, 'worn')
    x0, y0, x1, y1 = g.bounds
    for cx in range(int(math.floor(x0 / 10.0) * 10), int(math.ceil(x1)), 10):
        for cy in range(int(math.floor(y0 / 10.0) * 10), int(math.ceil(y1)), 10):
            q = g.intersection(box(cx, cy, cx + 10.0, cy + 10.0))
            if q.is_empty:
                continue
            for p in ([q] if q.geom_type == 'Polygon' else list(q.geoms)):
                if p.area >= 1.0:
                    m.drape(mat, p, dz, step=2.0, color=r.choice(tints))


def _table(m, x, y, rot, z):
    """Small round cafe table + two stools; dark steel, muted wood top."""
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    cx, cy = x + 0.75 * ux, y + 0.75 * uy
    ring = [(cx + 0.35 * math.cos(t), cy + 0.35 * math.sin(t))
            for t in [i * math.pi / 6 for i in range(12)]]
    m.polygon('wood', ring, z + 0.74)
    m.tube('metal_dark', [[cx, cy, z], [cx, cy, z + 0.72]], 0.03, sides=6)
    m.polygon('metal_dark', [(cx + 0.18 * math.cos(t), cy + 0.18 * math.sin(t))
                             for t in [i * math.pi / 6 for i in range(12)]], z + 0.03)
    for s in (-0.62, 0.62):
        px, py = x + s * ux, y + s * uy
        m.polygon('metal_dark',
                  [(px + 0.16 * math.cos(t), py + 0.16 * math.sin(t))
                   for t in [i * math.pi / 6 for i in range(12)]], z + 0.45)
        m.tube('metal_dark', [[px, py, z], [px, py, z + 0.43]], 0.05, sides=6)


def _planter(m, x, y, z):
    """Square planter: concrete rim, dry earth inside."""
    m.box('concrete', (x, y, z + 0.225), (0.8, 0.8, 0.45))
    m.box('soil', (x, y, z + 0.43), (0.66, 0.66, 0.10), bottom=False)


def build(cell, m, lod):
    strip, plazas = _areas()['strip'], _areas()['plazas']
    if lod > 1:
        return
    if lod == 0:
        _worn(m, 'paving_slab', strip, 0.12, SLAB, CELL)
        for i, q in enumerate(plazas):
            _worn(m, 'paving', q, 0.14, PLAZA_T, f'{CELL}plaza{i}')
        z = lambda x, y: ground(x, y) + 0.12
        # cafe furniture in the open patches in front of the shops
        for (x, y, rot) in ((1912.5, 2580.0, 0.0), (1924.0, 2579.0, 0.5),
                            (1885.8, 2589.9, 0.0)):
            _table(m, x, y, rot, z(x, y))
        for (x, y) in ((1901.0, 2577.0), (1940.0, 2590.0), (1852.5, 2579.0)):
            _planter(m, x, y, z(x, y))
    else:
        m.drape('paving_slab', strip, 0.12, step=2.0)
        for q in plazas:
            m.drape('paving', q, 0.14, step=2.0)


def _pz(x, y):
    """z for placed props: on my slab paving, else on the map surface."""
    if _areas()['strip'].contains(Point(x, y)):
        return ground(x, y) + 0.12
    for q in _areas()['plazas']:
        if q.contains(Point(x, y)):
            return ground(x, y) + 0.14
    return ground(x, y) + 0.06


def place(cell):
    """Street furniture in front of the shop row (verified open spots)."""
    r = rng(CELL, 'place')
    for (x, y) in ((1934.0, 2592.0), (1888.0, 2590.0), (1960.0, 2586.0)):
        yield 'furniture/bin_steel', x, y, _pz(x, y), r.choice((0, 30, 90)), 1.0
    for (x, y, rot) in ((1856.0, 2578.0, 0), (1963.0, 2587.0, 180),
                        (1897.0, 2590.0, 90)):
        yield 'furniture/bench', x, y, _pz(x, y), rot, 1.0
    for (x, y) in ((1942.0, 2436.5), (1860.0, 2578.0)):
        yield 'furniture/bike_rack', x, y, _pz(x, y), 0, 1.0
    yield 'furniture/postbox', 1860.0, 2579.5, _pz(1860.0, 2579.5), 0, 1.0
    yield 'furniture/hydrant', 1899.0, 2577.0, _pz(1899.0, 2577.0), 0, 1.0