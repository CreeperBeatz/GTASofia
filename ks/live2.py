"""City builder: keeps /srv/krasno/site/{world.json, w/rI_J.json, t/*.bin} up to date. Run: KS_GEN=accepted python -m ks.live2
Order: focus area and its neighbours first (after a cooldown), then quick far levels of the whole city in rings, then full detail in the agents' area order, then refreshing old cells.
One process per region (ks/cells.py does the work); this master only hands out jobs and writes the index files."""
import os, sys, json, time, glob, math, re, gzip, traceback, multiprocessing as mp
from multiprocessing.connection import wait
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ACC = ROOT + "/accepted"; CITY = "/srv/krasno/city"
SITE = os.environ.get("KS_SITE", "/srv/krasno/site"); WORK = os.environ.get("KS_CITYWORK", "/srv/krasno/work/city"); ASM = "3"; FARV = "w3"; UVV = re.search(r'^UVV = "(.+?)"', open(ROOT + "/ks/cells.py").read(), re.M)[1]; WORKERS, COOL = int(os.environ.get("KS_WORKERS", 8)), 75
def worker(pipe, region):
    os.environ.update(KS_REGION=region, KS_GEN="accepted"); os.nice(max(0, 19 - os.nice(0)))
    try:
        from ks.data import D
        D.use(region)
        from ks import cells as C, build as B
        B.ground_modules(); B._clo("arch/fallback.py"); pipe.send(("up", None, None))
    except Exception: pipe.send(("dead", None, traceback.format_exc(limit=-3))); return
    while True:
        try: j = pipe.recv()
        except EOFError: return
        try: k, a = j; r = C.cell_job(*a) if k == "cell" else C.area_job(*a) if k == "area" else C.region_job(*a) if k == "region" else C.props_job(*a); pipe.send(("ok", j[0], r))
        except Exception: pipe.send(("err", j[0], traceback.format_exc(limit=-4)))
def put(f, o):
    s = json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode()
    for n, b in ((f + ".gz", gzip.compress(s, 6)), (f, s)): open(n + ".new", "wb").write(b); os.replace(n + ".new", n)
def js(f, d=None):
    try: return json.load(open(f))
    except Exception: return d
class Region:
    def __init__(s, n, info):
        s.n, s.info = n, info; i, j = map(int, re.fullmatch(r"r(-?\d+)_(-?\d+)", n).groups()); s.o = (-1800 + 2000 * i, -1600 + 2000 * j); s.dir = f"{CITY}/regions/{n}/"; s.ok = s.full = False; s.retry = 0; s.dv = ""
        s.st = js(f"{WORK}/{n}.json") or dict(cells={}, areas={}, R=None, props={}); s.cells = {c: tuple(map(int, re.fullmatch(r"c(-?\d+)_(-?\d+)", c).groups())) for c in info["cells"]}; s.dirtyA, s.dirtyR, s.dirtyP, s.changed = {}, 0, False, False; s.tA = {}; s.tR = 0; s.busy = set()
    def ready(s):
        if time.time() > s.retry:
            try: s.dv = FARV + "".join("%x%x" % (q.st_mtime_ns, q.st_size) for q in (os.stat(s.dir + f) for f in ("surfaces.pkl", "buildings.json", "terrain.npy")))
            except OSError: s.dv = ""
            h = lambda f: os.path.exists(s.dir + f); s.ok = all(map(h, ("surfaces.pkl", "terrain.npy", "buildings.json", "cells.json"))); s.full = s.ok and h("roadnet.pkl"); s.retry = time.time() + 20
        return s.ok
    def names(s): return sorted({n for c in s.st["cells"].values() for n in c.get("rec", {}).get("names") or ()})
    def publish(s, v):
        P = {n: s.st["props"].get(n) for n in s.names()}
        put(f"{SITE}/w/{s.n}.json", dict(v=v, R=s.st["R"], areas={a: r for a, r in s.st["areas"].items() if r}, cells={c: {k: x for k, x in q["rec"].items() if k != "names"} for c, q in s.st["cells"].items() if q.get("rec")}, props={n: p for n, p in P.items() if p})); open(f"{WORK}/{s.n}.json.new", "w").write(json.dumps(s.st)); os.replace(f"{WORK}/{s.n}.json.new", f"{WORK}/{s.n}.json"); s.changed = False
class Master:
    def __init__(m):
        for d in (SITE + "/t", SITE + "/w", WORK): os.makedirs(d, exist_ok=True)
        ix = js(CITY + "/index.json"); only = os.environ.get("KS_REGIONS"); m.R = {n: Region(n, i) for n, i in ix["regions"].items() if not only or n in only.split(",")}; m.W = {}; m.sig = None; m.tsig = 0; m.epoch = int(time.time()); m.log = 0; m.err = {}; m.tm = {}; m.n = 0; m.bad = {}; w = js(SITE + "/world.json", {}); m.v = w.get("v", 0); m.rv = {n: r["v"] for n, r in w.get("regions", {}).items()}; m.tf = 0; m.fb = [-800, -600, 200, 400]; m.focus = None; m.mats(); m.want = {}; m.cellreg = {c: n for n, r in m.R.items() for c in r.cells}; f = "/srv/krasno/work/want.log"; m.wpos = os.path.getsize(f) if os.path.exists(f) else 0
    def mats(m):
        K = js(ACC + "/materials.json", {}); o = js(SITE + "/mats.json", {"mats": []}); new = o["mats"] + [k for k in [*K, *(k + "#m" for k, d in K.items() if d.get("tex") and list(d.get("size") or []) == [1, 1] and not d.get("alphaTest"))] if k not in o["mats"]]
        if new != o["mats"] or not os.path.exists(SITE + "/mats.json"): put(SITE + "/mats.json", {"mats": new[:250]})
    def scan(m):
        s = [(f, os.stat(f).st_mtime_ns) for f in sorted(glob.glob(ACC + "/**/*.*", recursive=True) + [f"{ROOT}/ks/{n}.py" for n in ("mesh", "cells", "bake", "tile", "pack", "build", "roads", "kit", "classify")] + glob.glob(CITY + "/regions/*/*.*")) if "/assets/tex" not in f and not f.endswith(".new") and os.path.exists(f)]
        if s != m.sig and time.time() - m.tsig > COOL: m.sig, m.tsig, m.epoch = s, time.time(), int(time.time()); m.mats()
        if time.time() - m.tf > 5: m.tf = time.time(); m.focus = js(SITE + "/focus.json"); m.fb = (m.focus or {}).get("bounds") or m.fb
    def dist(m, x, y, s): b = m.fb; return math.hypot(max(b[0] - x - s, x - b[2], 0), max(b[1] - y - s, y - b[3], 0))
    def wants(m):
        """Cells in which visitors stand (public page: GET /want/cCC_RR, nginx writes only the path to this file). At most 24 waiting, each for at most 15 minutes"""
        now = time.time(); m.want = {c: t for c, t in m.want.items() if now - t < 900}; f = "/srv/krasno/work/want.log"
        try: n = os.path.getsize(f)
        except OSError: return
        if n == m.wpos: return
        with open(f, "rb") as h: h.seek(m.wpos if m.wpos < n else 0); b = h.read(65536)
        m.wpos = n
        if n > 1 << 20:
            try: os.truncate(f, 0); m.wpos = 0
            except OSError as e: print("ERR want.log", e, flush=True)
        for c in dict.fromkeys(x.decode() for x in re.findall(rb"/want/(c-?\d{1,3}_-?\d{1,3})\b", b)):
            r = m.cellreg.get(c)
            if r and len(m.want) < 24 and c not in m.want and ((g := m.R[r].st["cells"].get(c, {}).get("tags", {})).get("q", 1) < 1 or g.get("uv") != UVV): m.want[c] = now
    def jobs(m):
        """Open jobs, best first: (class, distance, region, kind, what, quality)"""
        now = time.time(); J = []
        for r in m.R.values():
            if not r.ready(): continue
            for c, (i, j) in r.cells.items():
                if m.bad.get((r.n, c)) == m.epoch or c in r.busy: continue
                s = r.st["cells"].get(c) or {}; q = s.get("tags", {}).get("q", -1); d = m.dist(-1800 + 200 * i, -1600 + 200 * j, 200); ep = s.get("ep", 0)
                if d < 600 and r.full:
                    if q >= 1 and s["tags"].get("uv") != UVV: J.append((1, 500 + d, r.n, "cell", c, 2))          # old texture coordinates: the fast way first, the normal refresh later
                    elif q < 1 or ep < m.epoch: J.append((1, d if q < 1 else 900 if s.get("dv") != r.dv else 1000 + (ep - m.epoch) / 1e4 if m.epoch - ep > 600 else 2000 + d, r.n, "cell", c, 1))          # cells left behind for 10 minutes go first, so none starves while modules keep changing
                elif q < 0 or q < 1 and s.get("dv") != r.dv: J.append((2, d, r.n, "cell", c, 0))
                elif q >= 1 and r.full and s["tags"].get("uv") != UVV: J.append((1.5, m.want[c], r.n, "cell", c, 2) if c in m.want else (2, d if d < 1000 else 1000 + math.hypot(200 * i - 4700, 200 * j - 3100), r.n, "cell", c, 2))          # near tiles with old texture coordinates: the agents' area, then from the centre outwards
                elif q >= 1 and r.full and s.get("dv") != r.dv: J.append((2, 1e5 + d, r.n, "cell", c, 1))          # full cells on older ground or building data
                elif q < 1:
                    if r.full: J.append((1.5, m.want[c], r.n, "cell", c, 1) if c in m.want else (3, d if d < 1000 else 1000 + math.hypot(200 * i - 4700, 200 * j - 3100), r.n, "cell", c, 1))          # visitors first, then the agents' area with its neighbours, then from the centre outwards
                elif ep < m.epoch and r.full: J.append((4, d + (ep - m.epoch) / 2, r.n, "cell", c, 1))
            fr = m.dist(*r.o, 2000) < 600
            if r.dirtyP and "P" not in r.busy: J.append((0 if fr else 2, 0, r.n, "props", "P", 0))
            for a, t in r.dirtyA.items():
                if a in r.busy: continue
                A, Bb = map(int, a[1:].split("_")); k = [c for c, (i, j) in r.cells.items() if i // 5 == A and j // 5 == Bb]; opn = any(c in r.busy or (r.st["cells"].get(c) or {}).get("dv") != r.dv for c in k)
                if not opn and now - t > 4 or now - r.tA.get(a, 0) > (90 if fr else 600) and now - t > (25 if fr else 600): J.append((1 if fr else 2, -1, r.n, "area", a, 0))
            if r.dirtyR and "R" not in r.busy and not r.dirtyA and now - r.tR > 120 and (now - r.dirtyR > (30 if fr else 900) or all((r.st["cells"].get(c) or {}).get("dv") == r.dv for c in r.cells)): J.append((2, -2, r.n, "region", "R", 0))
        J.sort(key=lambda j: j[:2]); return J
    def start(m, w, j):
        r = m.R[j[2]]; kind, x = j[3], j[4]; r.busy.add(x); w["job"] = j; w["t"] = time.time()
        if kind == "cell": s = r.st["cells"].get(x) or {}; a = (x, j[5], s.get("tags", {}), s.get("keys", {}))
        elif kind == "area": A, Bb = map(int, x[1:].split("_")); r.tA[x] = time.time(); w["mark"] = r.dirtyA.get(x); a = ([c for c, (i, k) in r.cells.items() if i // 5 == A and k // 5 == Bb], -1800 + 1000 * A, -1600 + 1000 * Bb, f"{WORK}/{r.n}")
        elif kind == "region": w["mark"] = r.dirtyR; a = (list(r.cells), *r.o, f"{WORK}/{r.n}")
        else: r.dirtyP = False; a = (r.names(),)
        w["p"].send((kind, a))
    def finish(m, w, st, res):
        j = w["job"]; w["job"] = None; q = m.tm.setdefault(f"{j[0]}{j[3][0]}{'' if j[3] != 'cell' or st == 'err' else '+' if res['rec'] else '-'}", [0, 0.]); q[0] += 1; q[1] += time.time() - w["t"]; r = m.R[j[2]]; kind, x = j[3], j[4]; r.busy.discard(x); m.n += 1
        if st == "err":
            print("ERR job", j[2:5], res[-600:], flush=True)
            if kind == "cell": m.bad[r.n, x] = m.epoch
            elif kind == "area": r.dirtyA[x] = time.time() + 300    # once more in 5 minutes
            elif kind == "region": r.dirtyR = r.tR = time.time()
            return
        if kind == "cell":
            s = r.st["cells"].setdefault(x, {}); s["tags"] = res["tags"]
            if not res.get("fast"): s["ep"] = w["epoch"]; s["dv"] = w["dv"]
            if res["keys"]: s["keys"] = res["keys"]
            if res["rec"]:
                rc = s.setdefault("rec", {}); rc.update(res["rec"]); rc["q"] = res["tags"]["q"]; r.changed = True; i, k = r.cells[x]
                if set(res["rec"]) - {"B", "G"}: r.dirtyA.setdefault(f"a{i // 5}_{k // 5}", time.time()); r.dirtyR = r.dirtyR or time.time()          # near tiles alone leave the far levels as they are
                if "names" in res["rec"] and (r.st.get("pep", 0) < w["epoch"] or any(n not in r.st["props"] for n in rc["names"])): r.dirtyP = True
            for e in res["errs"]:
                k = e.split(" ")[0] + e.split(": ", 1)[-1][:60]; m.err[k] = m.err.get(k, 0) + 1
                if m.err[k] < 3: print("ERR", e[:300], flush=True)
        elif kind == "area":
            r.st["areas"][x] = res; r.changed = True
            if r.dirtyA.get(x) == w["mark"]: r.dirtyA.pop(x, None)
        elif kind == "region":
            r.st["R"], r.st["Q"] = res or (None, None); r.tR = time.time(); r.changed = True
            if r.dirtyR == w["mark"]: r.dirtyR = 0
        else:
            r.st["props"].update(res[0]); r.st["pep"] = w["epoch"]; r.changed = True; [print("ERR", e[:200], flush=True) for e in res[1][:5]]
    def publish(m):
        ch = [r for r in m.R.values() if r.changed]
        if not ch: return
        m.v += 1
        for r in ch: m.rv[r.n] = m.v; r.publish(m.v)
        f = m.focus or {}; put(SITE + "/world.json", dict(v=m.v, t=round(time.time()), grid=[-1800, -1600], cell=200, regions={n: dict(v=m.rv[n], b=[*r.o, r.o[0] + 2000, r.o[1] + 2000], n=len(r.cells), q=[sum(c.get("tags", {}).get("q", -1) >= k for c in r.st["cells"].values()) for k in (0, 1)], R=r.st["R"], Q=r.st.get("Q")) for n, r in m.R.items() if n in m.rv}, focus={k: f[k] for k in ("area", "name", "name_bg", "bounds", "agents", "done", "total") if k in f}, far=js(SITE + "/far.json")))
    def gc(m):
        U = set(); old = time.time() - 5400
        for r in m.R.values():
            for c in r.st["cells"].values(): x = c.get("rec", {}); U |= {q[0] for q in (*(x.get("B") or ()), x.get("G"), x.get("L1"), x.get("I")) if q}
            U |= {q[0] for q in (*r.st["areas"].values(), r.st["R"], r.st.get("Q")) if q} | {q[0] for p in r.st["props"].values() for q in p[0] if q}
        for f in os.scandir(SITE + "/t"):
            if "t/" + f.name not in U and not f.name.startswith("far") and f.stat().st_mtime < old: os.remove(f.path)
    def run(m):
        ctx = mp.get_context("spawn"); tp = tj = ts = 0; tg = time.time(); J = []
        for r in m.R.values():                                         # after a restart: unfinished assemblies
            for c in r.st["cells"]:
                a = "a%d_%d" % tuple(v // 5 for v in r.cells[c]) if c in r.cells else None
                if a and a not in r.st["areas"]: r.dirtyA[a] = 1.
            if r.st["cells"] and not (r.st["R"] and r.st.get("Q")): r.dirtyR = 1.
            if r.st.get("av") != ASM:                                  # the assembly of the far levels has changed
                for c in r.st["cells"]: i, j = r.cells[c]; r.dirtyA[f"a{i // 5}_{j // 5}"] = 1.
                r.dirtyR = 1. if r.st["cells"] else 0; r.st["av"] = ASM
            r.dirtyP = any(n not in r.st["props"] for n in r.names())
        while True:
            now = time.time()
            if now - ts > 3: m.scan(); ts = now
            if now - tj > 1.5: m.wants(); J = m.jobs(); tj = now
            else: J = [j for j in J if j[4] not in m.R[j[2]].busy]
            # two lanes: "hot" = changes near the agents (a few workers, always the newest code), "cold" = everything else (workers stay in their region)
            hot, cold = [j for j in J if j[0] <= 1], [j for j in J if j[0] > 1]; HOT = min(2, WORKERS // 2) if cold else WORKERS
            if os.path.exists("/srv/krasno/city.new"): cold = []                       # a new version of the city data is about to be swapped in: far cells wait for it
            for pid, w in list(m.W.items()):
                if w["job"] is not None or not w["up"]: continue
                if w["dv"] != m.R[w["r"]].dv: w["born"] = 0
                L = hot if w["hot"] else cold; age = now - w["born"]; top = next((j[0] for j in L if j[0] != 1.5), 0)
                mine = next((j for j in L if j[2] == w["r"] and (w["hot"] or j[0] in (top, 1.5, 2))), None)
                if mine and w["born"] and (w["epoch"] == m.epoch if w["hot"] else age < (900 if mine[0] == 2 else 300)): L.remove(mine); J.remove(mine); m.start(w, mine)
                elif L or age > 600 or w["epoch"] != m.epoch: w["p"].close(); w["proc"].join(2); w["proc"].is_alive() and w["proc"].kill(); del m.W[pid]
            while len(m.W) < WORKERS:
                n = {}; h = sum(w["hot"] for w in m.W.values())
                for w in m.W.values(): n[w["r"], w["hot"]] = n.get((w["r"], w["hot"]), 0) + 1
                j = next((j for j in hot if n.get((j[2], True), 0) < 6), None) if h < HOT else None; H = j is not None
                if not j: j = next((j for j in cold if n.get((j[2], False), 0) < 2), None) if len(m.W) - h < WORKERS - (min(len(hot), 1) if h else 0) else None
                if not j: break
                a, b = ctx.Pipe(); p = ctx.Process(target=worker, args=(b, j[2]), daemon=True); p.start(); b.close(); m.W[p.pid] = dict(proc=p, p=a, r=j[2], hot=H, job=None, up=False, epoch=m.epoch, dv=m.R[j[2]].dv, born=time.time())
                if sum(1 for j2 in cold if j2[2] == j[2]) < 1 and not H: break
            ev = wait([w["p"] for w in m.W.values()], .5) if m.W else []
            if not m.W: time.sleep(1)
            for c in ev:
                pid, w = next((i, w) for i, w in m.W.items() if w["p"] is c)
                try: st, _, res = c.recv()
                except (EOFError, OSError, ConnectionError):
                    if w["job"]: x = w["job"]; print("ERR worker died", x[2:5], flush=True); m.R[x[2]].busy.discard(x[4]); m.bad[x[2], x[4]] = m.epoch
                    w["p"].close(); del m.W[pid]; continue
                if st == "up": w["up"] = True
                elif st == "dead": print("ERR worker start", w["r"], res[-500:], flush=True); r = m.R[w["r"]]; r.ok = r.full = False; r.retry = time.time() + 120; tj = 0; del m.W[pid]
                else: m.finish(w, st, res)
            if now - tp > 4: m.publish(); tp = now
            if now - tg > 900: m.gc(); tg = now
            if now - m.log > 60:
                m.log = now; new = sum(c.get('tags', {}).get('q', -1) >= 0 and c.get('dv') == r.dv for r in m.R.values() for c in r.st['cells'].values()); cs = [c.get("tags", {}).get("q", -1) for r in m.R.values() for c in r.st["cells"].values()]; tot = sum(len(r.cells) for r in m.R.values()); print(time.strftime("%H:%M:%S"), f"jobs done {m.n}, cells far {new}/{tot}, full {sum(q >= 1 for q in cs)} ({sum(c.get('tags', {}).get('q', -1) >= 1 and c['tags'].get('uv') != UVV for r in m.R.values() for c in r.st['cells'].values())} with old textures), next {J[0][:5] if J else None}, {len(J)} open, workers {[w['r'] + '*' * w['hot'] for w in m.W.values()]}, seconds { {k: f'{a}x{t / a:.1f}' for k, (a, t) in sorted(m.tm.items())} }", flush=True); m.tm = {}
if __name__ == "__main__": os.nice(5); Master().run()
