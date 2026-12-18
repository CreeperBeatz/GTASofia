"""Live builder: watches accepted/ and rebuilds only what changed into /srv/krasno/site/tiles + manifest.json. Run: KS_GEN=accepted python -m ks.live
Pieces (one building, one ground module of one cell ...) come from the cache in ks/pack.py; a tile is written again only when one of its pieces changed."""
import os, sys, json, time, glob, hashlib, multiprocessing as mp, gzip
SITE = "/srv/krasno/site"; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ACC = ROOT + "/accepted"
WORKERS, COOL, BATCH = int(os.environ.get("KS_WORKERS", 8)), 75, 48
md = lambda s: hashlib.md5(s.encode()).hexdigest()[:14]
def write(f, data):
    for n, b in ((f, data), (f + ".gz", gzip.compress(data, 5))): open(n + ".new", "wb").write(b); os.replace(n + ".new", n)
def planner(_):
    from ks import build as B
    from ks.data import D
    P = {c: [[*k, v] for k, v in B.plan(c).items()] for c in D.cells}; N = []
    for p in B.prop_modules():
        try: N += [[f"{p}/{n}", B._clo(f"props/{p}.py")] for n in B.mod("props." + p).PROPS]
        except Exception as e: print("ERR props", p, e, flush=True)
    return P, N, {c: v["bounds"] for c, v in D.cells.items()}
def job(a):
    from ks import build as B, pack as PK
    kind, cell, arg = a; out, errs = [], []
    if kind == "p":
        for l in (0, 1, 2):
            try: m = B.prop(*cell.split("/"), l); f = f"tiles/p_{cell.replace('/', '-')}_{l}_{arg[0]}.glb"; m.glb(f"{SITE}/{f}"); write(f"{SITE}/{f}", open(f"{SITE}/{f}", "rb").read()); out.append((l, f, m.tris, os.path.getsize(f"{SITE}/{f}")))
            except Exception as e: errs.append(f"{cell} lod{l}: {type(e).__name__}: {e}")
        return a, out, errs
    want, old = arg                                           # want: {(layer, lod): (tag, [[kind, id, lod, key]])}, old: {"kind|id|lod": last key}
    for (layer, lod), (tag, pcs) in want.items():
        P = []
        for k, i, l, key in pcs:
            e = B.make(cell, (k, i, l), key, old.get(f"{k}|{i}|{l}"))
            if e: errs.append(f"{k}.{i} lod{l} {cell}: {e}")
            P.append(PK.get(key))
        if layer == "i":
            o = {}
            for q in P:
                for n, L in q.items(): o.setdefault(n, []).extend(L)
            f = f"tiles/i_{cell}_{tag}.json"; s = json.dumps(o, separators=(",", ":")).encode(); write(f"{SITE}/{f}", s); out.append((layer, lod, tag, f, sum(map(len, o.values())), len(s)))
        else: p = PK.merge(P); f = f"tiles/{layer}_{cell}_{lod}_{tag}.glb"; PK.glb(p, f"{SITE}/{f}"); write(f"{SITE}/{f}", open(f"{SITE}/{f}", "rb").read()); out.append((layer, lod, tag, f, PK.tris(p), os.path.getsize(f"{SITE}/{f}")))
    return a, out, errs
def main():
    os.nice(max(0, 19 - os.nice(0))); os.makedirs(SITE + "/tiles", exist_ok=True); os.environ["KS_GEN"] = "accepted"; mf, sf = SITE + "/manifest.json", SITE + "/.live.json"; ctx = mp.get_context("spawn")
    man = json.load(open(mf)) if os.path.exists(mf) else dict(v=0, cells={}, props={}); st = json.load(open(sf)) if os.path.exists(sf) else dict(tags={}, keys={}); last, t_last, left = None, 0, False
    meta = json.load(open(ROOT + "/data/meta.json")); cells = json.load(open(ROOT + "/data/cells.json")); man["meta"] = meta; man["cells"] = {c: man["cells"].get(c) or dict(bounds=v["bounds"], n=v["buildings"], b=[None] * 3, g=[None] * 2, i=None) for c, v in cells.items()}
    def save(f, o): open(f + ".new", "w").write(json.dumps(o, separators=(",", ":"))); os.replace(f + ".new", f)
    def flush(): man["v"] += 1; man["t"] = time.time(); save(mf, man); save(sf, st)
    while True:
        sig = [(f, os.stat(f).st_mtime_ns) for f in sorted(glob.glob(ACC + "/**/*.*", recursive=True) + glob.glob(ROOT + "/ks/*.py") + glob.glob(ROOT + "/data/*.*")) if "/assets/tex" not in f and os.path.exists(f)]
        if sig == last and not left or sig != last and time.time() - t_last < COOL and not left: time.sleep(2); continue
        last, t_last = sig, time.time()
        with ctx.Pool(1) as p1: P, N, bnd = p1.map(planner, [0])[0]
        try: fb = json.load(open(SITE + "/focus.json"))["bounds"]
        except Exception: fb = [-200, -200, 200, 200]
        dist = lambda c: (lambda b: max(fb[0] - b[2], b[0] - fb[2], fb[1] - b[3], b[1] - fb[3], 0))(bnd[c])
        J = [("p", n, [h]) for n, h in N if st["tags"].get("p|" + n) != h]
        for c, pcs in P.items():
            want = {}
            for layer, lod in (("g", 1), ("b", 1), ("b", 2), ("g", 0), ("b", 0), ("i", 0)):
                L = [q for q in pcs if q[0] == layer and q[2] == lod]; tag = md("".join(q[3] for q in L))
                if st["tags"].get(f"{layer}|{c}|{lod}") != tag: want[layer, lod] = (tag, L)
            if want: J.append(("c", c, [want, st["keys"].get(c, {})]))
        J.sort(key=lambda j: (j[0] == "c", j[0] == "c" and dist(j[1]))); n_all = len(J); J = J[:sum(j[0] == "p" for j in J) + BATCH]; left = n_all > len(J)
        if not J: continue
        print(time.strftime("%H:%M:%S"), "building", len(J), "of", n_all, flush=True); t0 = t1 = time.time()
        with ctx.Pool(min(WORKERS, len(J)), maxtasksperchild=60) as pool:
            for a, out, errs in pool.imap_unordered(job, J, chunksize=1):
                for e in errs[:6]: print("ERR", e, flush=True)
                if a[0] == "p":
                    st["tags"]["p|" + a[1]] = a[2][0]
                    for l, f, t, s in out: man["props"].setdefault(a[1], [None] * 3)[l] = [f, t, s]
                else:
                    m = man["cells"][a[1]]; st["keys"][a[1]] = {f"{k}|{i}|{l}": v for k, i, l, v in P[a[1]]}
                    for layer, lod, tag, f, t, s in out:
                        st["tags"][f"{layer}|{a[1]}|{lod}"] = tag
                        if layer == "i": m["i"] = [f, t, s]
                        else: m[layer][lod] = [f, t, s]
                if time.time() - t1 > 1.5: flush(); t1 = time.time()
        flush(); used = {r[0] for c in man["cells"].values() for r in (*c["b"], *c["g"], c["i"]) if r} | {r[0] for p in man["props"].values() for r in p if r}; old = time.time() - 1500
        for f in os.scandir(SITE + "/tiles"):
            if "tiles/" + f.name.removesuffix(".gz") not in used and f.stat().st_mtime < old and not f.name.endswith(".new"): os.remove(f.path)
        print(time.strftime("%H:%M:%S"), "done", len(J), "in", round(time.time() - t0), "s", flush=True)
if __name__ == "__main__": main()
