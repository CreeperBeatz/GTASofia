"""Trees of the city: models of the kit (leaf cards = pictures of real branch ends, grown skeletons), placed from D.points['tree'].

Model by species / leaf type / height / crown width; place(cell) yields (name, x, y, z, rot_deg, scale) with scale = h / NOMINAL height.
Colour varies per tree in the renderer. lod 2 is drawn as an impostor (assets/kit/impostors.json); its mesh here is only a fallback.
"""
import math
import shapely
from ks import D, ground, rng, surfaces, kit, roads

# nominal height and crown width of each model in metres (measured from the models)
NOMINAL = {"lime": (16.2, 9.6), "lime_b": (14.4, 9.0), "chestnut": (15.4, 11.0), "plane": (22, 13.6), "maple": (12.7, 8.6), "oak": (17.6, 13.0), "ash": (15.8, 9.8), "ash_b": (13, 9.0), "birch": (14.4, 6.2),
           "poplar": (24.3, 4.6), "poplar_b": (24.4, 11.6), "willow": (11.4, 10.6), "fruit": (5.5, 4.6), "street": (6.9, 3.8), "pine": (17.8, 9.4), "spruce": (18.2, 6.8), "spruce_b": (11, 5.2), "thuja": (5.8, 2.5), "shrub": (2.0, 2.7), "shrub_b": (3.0, 3.0)}
BUDGET = {n: (1500, 150, 150) for n in NOMINAL}
LOD = {n: (55, 130, 6000) for n in NOMINAL}; LOD.update({"fruit": (40, 100, 3000), "street": (40, 100, 3000), "thuja": (40, 100, 3000), "shrub": (30, 70, 700), "shrub_b": (30, 80, 1200)})
PROPS = {n: (lambda m, lod, n=n: kit.add(m, "tree/" + n, min(lod, 1))) for n in NOMINAL}

# ---------------------------------------------------------------- which model
SPECIES = {"aesculus": ("chestnut",), "castanea": ("chestnut",), "juglans": ("ash_b", "chestnut"), "tilia": ("lime", "lime_b"), "fraxinus": ("ash",), "ulmus": ("lime_b", "oak"), "platanus": ("plane",), "quercus": ("oak",),
           "populus": ("poplar_b", "poplar"), "ailanthus": ("ash",), "robinia": ("ash_b", "ash"), "gleditsia": ("ash_b",), "sophora": ("ash_b",), "styphnolobium": ("ash_b",), "betula": ("birch",), "salix": ("willow",), "acer": ("maple",), "carpinus": ("maple",), "fagus": ("oak",),
           "corylus": ("lime_b",), "catalpa": ("chestnut", "street"), "malus": ("fruit",), "prunus": ("fruit",), "cerasus": ("fruit",), "pyrus": ("fruit",), "crataegus": ("fruit",), "morus": ("maple",),
           "picea": ("spruce", "spruce_b"), "abies": ("spruce", "spruce_b"), "pseudotsuga": ("spruce",), "cedrus": ("spruce", "pine"), "pinus": ("pine",), "thuja": ("thuja",), "cupressus": ("thuja",), "juniperus": ("thuja",), "libocedrus": ("thuja",), "taxus": ("thuja",)}
# planted in Sofia's streets and between its blocks: model -> share
MIX = {"lime": .2, "lime_b": .16, "chestnut": .13, "maple": .14, "ash": .11, "ash_b": .08, "plane": .05, "oak": .05, "poplar_b": .05, "poplar": .03, "birch": .06, "fruit": .02, "willow": .01}
SMALL = {"fruit": .45, "street": .35, "maple": .1, "birch": .1}
SKIP = ("building", "tram_bed", "water", "cycleway", "pitch", "playground", "cut")
RAISE = ("pavement", "path_paved", "steps")

def _draw(r, mix, ratio):
    """Weighted choice; models whose crown width / height is far from the tree's become unlikely."""
    w = [(n, q * (math.exp(-4.5 * math.log((NOMINAL[n][1] / NOMINAL[n][0]) / ratio) ** 2) if ratio else 1)) for n, q in mix.items()]; t = r.random() * sum(q for _, q in w)
    for n, q in w:
        t -= q
        if t <= 0: return n
    return w[0][0]

def _pick(p, r):
    """(model, height, crown width) of a tree record."""
    h, crown, leaf = p.get("h"), p.get("crown"), p.get("leaf"); s = (p.get("species") or p.get("genus") or "").lower().split(); sp = SPECIES.get(s[0]) if s else None; x, y = p["x"], p["y"]
    if leaf == "conifer" and not sp:
        hh = h or ((crown or 4) * 2.1 + 2); n = "thuja" if hh < 6 else "pine" if crown and crown / hh > .55 else "spruce_b" if hh < 13 else "pine" if r.random() < .3 else "spruce"
    elif sp: n = sp[0] if len(sp) == 1 or r.random() < .65 else sp[1]
    else:
        hh = h or (crown * 1.35 + 2.4 if crown else None); ratio = crown / h if crown and h else None
        if hh and hh < 3.2: n = "shrub_b" if hh > 2.2 else "shrub"
        elif hh and hh < 6.5: n = _draw(r, SMALL, ratio)
        else:
            near = rng(round(x / 70), round(y / 70), "row"); n = _draw(near, MIX, None) if r.random() < .6 else None       # neighbours in a row are mostly of one kind
            if n is None or (ratio and abs(math.log(NOMINAL[n][1] / NOMINAL[n][0] / ratio)) > .45): n = _draw(r, MIX, ratio)
    H, W = NOMINAL[n]
    if not h: h = min(crown / W * H, 1.25 * H) * r.uniform(.92, 1.12) if crown else H * r.uniform(.68, .95)
    k = h / H
    if crown: k = min(max(math.sqrt(k * crown / W), k * .84), k * 1.18)
    return n, min(max(k, .3), 1.45)

def place(cell):
    T = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    if not T: return
    sf = surfaces(cell)
    def uni(keys):
        g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]; g = shapely.union_all(g) if g else shapely.Polygon(); shapely.prepare(g); return g
    EX, PAV, CAR = uni(SKIP), uni(RAISE), uni(("carriageway", "parking")); seen = set()
    for p in T:
        x, y = p["x"], p["y"]
        if (round(x), round(y)) in seen: continue
        seen.add((round(x), round(y))); r = rng(x, y, "tree")
        if CAR.contains(shapely.Point(x, y)):                        # crown seen from above over a road: the trunk stands beside it
            q = roads.push_out(x, y, .7)
            if q is None or math.dist(q, (x, y)) > 3.5: continue
            x, y = q
        if roads.blocks_lane(x, y, 0, .2, .2): continue              # the trunk only: crowns may hang over the street
        pt = shapely.Point(x, y)
        if EX.contains(pt): continue
        n, k = _pick(p, r); yield n, x, y, ground(x, y) + (.13 if PAV.contains(pt) else 0.0), r.uniform(0, 360), k * r.uniform(.95, 1.05)
