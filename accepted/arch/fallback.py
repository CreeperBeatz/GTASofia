"""Generic building that uses every shared part. Shown until an archetype exists. Good example of how the parts fit together."""
from ks import Wall, rng
from parts.windows import facade
from parts.balconies import balcony
from parts.entrances import entrance
from parts.roofs import flat_roof, pitched_roof
from parts.shops import shopfront
from parts.clutter import ac_unit
import style
def walls(b):
    """(edge record or None, Wall) for the outline and the courtyards; every Wall faces outwards."""
    R = b.ring; E = {e["i"]: e for e in b.edges}
    for i in range(len(R)): yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)
    for h in b.holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h))); h = h if a < 0 else h[::-1]
        for i in range(len(h)): yield None, Wall(h[i], h[(i + 1) % len(h)], b.z0, b.z1)
def build(b, m, lod, r, P):
    flats = b.kind in ("apartments", "residential", "yes") and b.levels > 2; color = P.get("wall_color") or r.choice(style.PLASTER); mat = "flat" if lod == 2 else "plaster"; g = b.zg - b.z0; st = b.storey; main = b.main_edge()
    for e, w in walls(b):
        if w.L < .05: continue
        if e and e["party"] > .5 or w.L < 2.2: m.wall(mat, w, color=color); continue
        n = max(1, round(w.L / 3.2)); s = w.L / n; shops = e and flats and [p for p in b.pois if p["edge"] == e["i"] and (p.get("level") or 0) == 0]; front = e is main; mid = n // 2; bal = flats and w.L > 8 and (front or r.random() < .5)
        facade(m, w, lod, r, mat, color, b.levels, n, st, g, skip=(lambda f, k: f == 0 and (bool(shops) or front and k == mid)))
        if front: entrance(m, w, (mid + .5) * s, g, lod, "brick", r)
        if shops:
            for k in range(n):
                if not (front and k == mid): shopfront(m, w, k * s + .15, (k + 1) * s - .15, g, min(st, 3.2), lod, r)
        if bal:
            for k in range(n):
                if k % 3 == 1:
                    for f in range(1, b.levels): balcony(m, w, k * s + .2, g + f * st, s - .4, 1.2, lod, "glazed" if rng(b.id, e and e["i"], f, k).random() < .45 else "open", r)
        if lod == 0 and flats:
            for f in range(1, b.levels):
                for k in range(n):
                    if rng(b.id, w.p[0], f, k).random() < .12: ac_unit(m, w, k * s + .1, g + f * st + .1, r)
    roof = P.get("roof") or (b.roof or {}).get("shape")
    if roof in ("gabled", "hipped") or not roof and b.levels <= 3 and b.area < 400 and b.kind != "retail": pitched_roof(m, b, b.z1, lod, r, "hipped", 28, .5, r.choice(style.ROOF_TILE))
    else: flat_roof(m, b, b.z1, lod, r)
