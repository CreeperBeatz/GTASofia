"""Turns the city into work for the AI agents, one neighbourhood (1 km square) at a time. Writes work/area_tasks.json; the runner reads it live.
Order: Krasno Selo first, then always the most important unfinished neighbour of the last area, so the work moves slowly across the map.
Also turns defects seen by area agents into improvement tasks for the shared modules (--improve). Run again at any time: existing tasks keep their ids and state."""
import json, os, re, sys, math, collections
C, W, P = "/srv/krasno/city", "/srv/krasno/work", "/srv/krasno/project"
def bootstrap():
    """Krasno Selo from the sample data, until the city data is there."""
    import xml.etree.ElementTree as ET, pyproj
    sys.path.insert(0, P); from ks.data import D
    f = pyproj.Transformer.from_crs(4326, D.meta["proj"], always_xy=True).transform; Q = []
    for _, e in ET.iterparse("/srv/krasno/raw/ks.osm"):
        if e.tag == "node":
            t = {q.get("k"): q.get("v") for q in e.findall("tag")}
            if t.get("place") in ("quarter", "neighbourhood", "suburb") and t.get("name"): Q.append((*f(float(e.get("lon")), float(e.get("lat"))), t["name"], t.get("name:en") or t.get("int_name")))
            e.clear()
    g = {}
    for c, v in D.cells.items():
        b = v["bounds"]; k = (int((b[0] + 1800) // 1000), int((b[1] + 1600) // 1000)); a = g.setdefault(k, dict(area=f"a{k[0]}_{k[1]}", bounds=[k[0] * 1000 - 1800, k[1] * 1000 - 1600, k[0] * 1000 - 800, k[1] * 1000 - 600], cells=[], cell_buildings={}, buildings=0, d=0)); a["cells"].append(c); a["cell_buildings"][c] = v["buildings"]; a["buildings"] += v["buildings"]; a["d"] += v["in_district"]
    for a in g.values(): x, y = a["bounds"][0] + 500, a["bounds"][1] + 500; q = min(Q, key=lambda q: math.dist(q[:2], (x, y))) if Q else (0, 0, "Красно село", "Krasno Selo"); a.update(name=q[2], name_lat=q[3] or q[2], home=a["d"] > 25)
    N = [b for b in D.buildings if b["in_district"] and b["name"]]; N.sort(key=lambda b: -(b["area"] * b["levels"] + (6000 if b["kind"] in ("church", "temple", "chapel") else 0) + (3000 if b["photos"] else 0)))
    return list(g.values()), [dict(id=b["id"], name=b["name"], area=f"a{int((b['centre'][0] + 1800) // 1000)}_{int((b['centre'][1] + 1600) // 1000)}", photos=[q["file"] for q in b["photos"]]) for b in N[:39]]
BOOT = None if os.path.exists(C + "/areas.json") else bootstrap()
AR = BOOT[0] if BOOT else json.load(open(C + "/areas.json", encoding="utf-8")); AR = AR["areas"] if isinstance(AR, dict) and "areas" in AR else AR; AR = list(AR.values()) if isinstance(AR, dict) else AR
LM = json.load(open(C + "/landmarks.json", encoding="utf-8")) if os.path.exists(C + "/landmarks.json") else (BOOT or bootstrap())[1]; LM = LM.get("landmarks", LM) if isinstance(LM, dict) else LM
ST = json.load(open(W + "/state.json")) if os.path.exists(W + "/state.json") else {}
OLD = [t for t in (json.load(open(W + "/area_tasks.json")) if os.path.exists(W + "/area_tasks.json") else []) if t.get("area") and ST.get(t["id"], {}).get("state", "todo") != "todo"]     # started or finished: never changed
HAVE = {o for t in OLD for o in t["owns"]} | {f"gen/landmarks/{f}" for f in (os.listdir(P + "/accepted/landmarks") if os.path.isdir(P + "/accepted/landmarks") else [])}
A = {a["area"]: a for a in AR if a.get("buildings", 0) > 8}; L = collections.defaultdict(list)
def _near(n):
    """Landmarks in areas with almost no buildings (airport terminal ...) go to the nearest area that has tasks."""
    if n in A: return n
    q = lambda s: tuple(map(int, re.match(r"a(-?\d+)_(-?\d+)", s).groups())); return min(A, key=lambda a: math.dist(q(a), q(n)))
for _l in LM: _l["area"] = _near(_l["area"])
for l in LM: L[l["area"]].append(l)
ij = lambda n: tuple(map(int, re.match(r"a(-?\d+)_(-?\d+)", n).groups()))
START = os.environ.get("START_AREA", "a1_1"); CENTRE = (4, 4)                                  # CENTRE = Serdika
def weight(n): a = A[n]; return min(a["buildings"], 700) / 350 + min(len(L[n]), 12) * .35 - .12 * math.dist(ij(n), CENTRE)
def route():
    left, cur, out = set(A), START if START in A else min(A, key=lambda n: math.dist(ij(n), ij(START))), []
    home = {n for n in A if A[n].get("home")}                                                  # Krasno Selo itself first
    while left:
        out.append(cur); left.discard(cur); home.discard(cur); pool = home or left
        if pool: cur = max(pool, key=lambda n: weight(n) - 6 * max(0, math.dist(ij(n), ij(cur)) - 1) - .25 * math.dist(ij(n), ij(START)) + .3 * sum((ij(n)[0] + i, ij(n)[1] + j) in {ij(o) for o in out} for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0))))
    return out
DETAIL = """Everything generic already exists: every building, road, tree, lamp and fence of this place is generated from map data by shared modules. Your job is to make THIS place right and recognisable, the way a person who lives there knows it. Keep the facts of the map (positions, outlines, streets); never move or delete real things, never invent landmarks or brand logos.
1. LOOK: `ks info CELL` for each cell (kind, floors, names, streets), then `ks shot --cell CELL --context --view aerial` and `--view street`, and open the pictures. If buildings are marked 'photo', compare with `ks shot --photo FILE.jpg --out out/NAME.jpg`.
2. BUILDINGS: write gen/overrides/CELL.json: {"BUILDING_ID": {"arch": "panel", "wall_color": "#c9b896", "roof": "flat", "balcony": "glazed", "shops": true, "insulated": 0.3, "window": "brown"}}. Only keys from docs/CONTRACT.md plus "arch" and "height". Use what the data tells you (name, use, year, size, shape, street) and what you know about this quarter of Sofia: which era it was built in, typical facades and colours there. Fix wrong archetypes (a garage row drawn as a house, a panel block drawn as brick), avoid rows of identical buildings, give shops to streets that have them. Aim at 30-70 % of the buildings, the visible ones first.
3. PLACE DETAILS: write gen/cells/CELL.py with `def build(cell, m, lod)` (own geometry with the ks.Mesh toolkit; lod 0: max 30,000 triangles, lod 1: max 2,500 or nothing) and optionally `def place(cell)` (yields "module/name", x, y, z, rot_deg, scale using existing props: see `grep -n PROPS gen/props/*.py`). Fill what the generic modules leave empty: courtyards between blocks (worn paths people really take, benches under trees, clothes lines, small gardens fenced with tyres or low wire, tables, sandboxes), squares and parks (paving patterns, flower beds, fountains, monuments that D.points/D.areas name), school yards, market stalls, car parks with booths, garage fronts, transformer huts, metro entrances, terraces of cafes that the data names. Use D.in_cell(...), surfaces(cell), ground(x, y) to find free space. Nothing in traffic lanes or inside buildings, nothing floating: heights from ground(x, y). `from ks import roads as R`: R.in_lane(x, y) tells if a car drives there, R.push_out(x, y) gives the nearest free spot.
4. RENDER AND LOOK AGAIN at street level from at least 3 places per cell (`ks shot --at x,y --to x,y`), name the ugliest thing you see, fix it, repeat twice.
5. review.json in this folder: at most 6 real defects of the SHARED modules that you can't fix here: [{"module": "arch/panel", "where": "command that shows it", "problem": "...", "fix": "..."}]. Only what you saw in a picture."""
def area_tasks(n, pos):
    a = A[n]; nm = a.get("name_lat") or a.get("name_en") or a.get("name") or n; base = dict(group="C", after=None, area=n, area_name=nm, area_name_bg=a.get("name_bg") or a.get("name"), bounds=a["bounds"], area_cells=a["cells"], seq=pos); T = []
    T += [t for t in OLD if t["area"] == n]; G = [l for l in L[n] if f"gen/landmarks/{l['id']}.py" not in HAVE]
    for i in range(0, len(G), 2):
        g = G[i:i + 2]; ids = [l["id"] for l in g]
        T.append(dict(base, id="lm-" + "-".join(ids), title="Landmark: " + ", ".join(l.get("name_lat") or l["name"] for l in g), owns=[f"gen/landmarks/{x}.py" for x in ids], check="ks check --building " + ",".join(ids), quick="ks check --building " + ",".join(ids), polish=1, feed="Landmark " + ", ".join(l["name"] for l in g),
            prompt=f"Model these well-known buildings of Sofia ({nm}) one by one: " + "; ".join(f"{l['id']} = {l['name']}" + (f" (photos: {', '.join(q.replace('photos/landmarks/', 'cityphotos/') for q in l['photos'][:5])})" if l.get("photos") else "") + (f" [{l['about']}]" if l.get("about") else "") for l in g) + ".\nFor each write gen/landmarks/ID.py with build(b, m, lod, r, P) like an archetype (you may import from arch.* and parts.*). Start with ks info ID, open every photo given for it, and use what you know about the real building: era, style, materials, number of columns, domes, towers. Use the real outline, parts and heights from the data. People from Sofia must recognise it at first sight: massing, roof shape and colour, main entrance, facade rhythm, name sign (no invented logos). Budget: lod 0 up to 80,000 triangles for a famous monument, lod 1 up to 5,000, lod 2 up to 400. Render from the same direction as the photos and compare."))
    nb = a.get("cell_buildings") or {}; cells = [c for c in a["cells"] if (not nb or nb.get(c, 0) > 0) and f"gen/overrides/{c}.json" not in HAVE]; rc = lambda c: tuple(map(int, re.match(r"c(-?\d+)_(-?\d+)", c).groups()))
    cells.sort(key=lambda c: (rc(c)[0] // 2, rc(c)[1] * (1 if (rc(c)[0] // 2) % 2 else -1), rc(c)[0])); grp, cur, s = [], [], 0
    for c in cells:
        k = nb.get(c, a["buildings"] / max(1, len(cells)))
        if cur and (len(cur) >= 3 or s + k > 90): grp.append(cur); cur, s = [], 0
        cur.append(c); s += k
    if cur: grp.append(cur)
    for i, g in enumerate(grp):
        ck = "ks check --cell=" + ",".join(g)
        T.append(dict(base, id=f"{n}-{g[0]}", title="Streets and courtyards", owns=[f"gen/overrides/{c}.json" for c in g] + [f"gen/cells/{c}.py" for c in g] + ["review.json"], check=ck, quick=ck, polish=0, feed=f"{nm}: streets and courtyards {i + 1}", prompt=f"You work on one part of the neighbourhood {nm}" + (f" ({a.get('name_bg') or a.get('name')})" if a.get("name_bg") or a.get("name") else "") + f", Sofia: cells {', '.join(g)} (about {int(sum(nb.get(c, 0) for c in g))} buildings). Other agents do the cells next to yours at the same time. Write cell names after '=' because some start with a minus: --cell=c-03_05.\n" + DETAIL))
    return T
def improve():
    """One task per shared module with enough new defects."""
    f, old = W + "/defects.jsonl", W + "/improve.json"; I = json.load(open(old)) if os.path.exists(old) else dict(used=0, tasks=[], n={}); D = [json.loads(x) for x in open(f, encoding="utf-8")] if os.path.exists(f) else []; g = collections.defaultdict(list); st = json.load(open(W + "/state.json")); pend = I.get("pending", []) + D[I["used"]:]; keep = []
    for d in pend: g[re.sub(r"^gen/|\.py$", "", str(d.get("module", ""))).strip()].append(d)
    for m, L_ in g.items():
        k, _, x = m.partition("/"); ck = dict(arch=f"ks check --arch {x}", ground=f"ks check --ground {x}", parts=f"ks check --part {x}", props=f"ks check --props {x}").get(k)
        if not ck or not os.path.exists(f"{P}/accepted/{m}.py"): continue
        busy = any(t["owns"] == [f"gen/{m}.py"] and st.get(t["id"], {}).get("state") not in ("done", "failed", "cancelled") for t in I["tasks"])
        if busy or m in ("props/vehicles", "props/trees", "ground/barriers") or len(L_) < (2 if I["n"].get(m, 0) < 2 else 5): keep += L_; continue      # props and barriers: built by hand
        I["n"][m] = I["n"].get(m, 0) + 1
        I["tasks"].append(dict(id=f"improve-{m.replace('/', '-')}-{I['n'][m]}", title=f"Improving all {x} in the city", owns=[f"gen/{m}.py"], check=ck + (" --full" if k == "ground" else ""), quick=ck + (" --sample 60" if k in ("arch", "parts") else ""), polish=0, group="I", after=None, feed=f"Improved everywhere: {x}", prompt=f"gen/{m}.py is live and used all over Sofia. Agents who checked the streets reported these defects:\n" + "\n".join(f"- {d.get('problem')} | seen with: {d.get('where')} | idea: {d.get('fix')}" for d in L_[-14:]) + "\n\nLook at each with the given command (some may be wrong or already fixed), fix the real ones at the root, worst and most frequent first, without breaking what works: keep function signatures, speed and triangle budgets. Render before and after on at least 5 different buildings or cells and look at the pictures."))
    I.update(used=len(D), pending=keep); json.dump(I, open(old + ".t", "w"), ensure_ascii=False); os.replace(old + ".t", old); return I["tasks"]
if __name__ == "__main__":
    R = route(); T = improve(); n0 = len(T)
    for i, n in enumerate(R): T += area_tasks(n, i)
    json.dump(T, open(W + "/area_tasks.json.t", "w"), ensure_ascii=False, indent=1); os.replace(W + "/area_tasks.json.t", W + "/area_tasks.json")
    print(len(R), "areas", len(T), "tasks,", n0, "improvements,", sum(t["id"].startswith("lm-") for t in T), "landmark tasks; first:", [A[n].get("name") for n in R[:12]])
