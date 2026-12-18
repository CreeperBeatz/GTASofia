"""Which buildings change shape when the viewer switches to the simpler level? lodcheck.py [--json FILE]
Reads what the city builder measured for every cell in full detail: the overlap of the outlines of the near model and the far level, seen from three sides (1 = equal), and the share of the surface the far picture could not take from the near model.
Listed are buildings with an overlap below 0.8 or more than 25 % missing, counted per module. Colours are not compared here: the far picture is rendered from the near model."""
import os, sys, json, glob, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
WORK = "/srv/krasno/work/city"

def region(a):
    r, cells = a; os.environ.update(KS_REGION=r, KS_GEN=os.environ.get("KS_GEN", "accepted")); os.nice(15)
    from ks import cells as C, build as B
    from ks.data import D
    out, n = [], collections.Counter()
    for c in cells:
        F = C.load(f"{WORK}/{r}/{c}") or {}; low = {q[0]: q[1:] for q in F.get("low") or []}
        for b in D.in_cell("buildings", c):
            m = B.arch_of(b); m = m if isinstance(m, str) else m[0]; n[m] += 1
            if b["id"] in low: s, miss = low[b["id"]]; out.append(dict(building=b["id"], cell=c, module=m, overlap=s, missing=round(miss, 2)))
    return out, n
if __name__ == "__main__":
    jobs = []
    for f in sorted(glob.glob(WORK + "/r*_*.json")):
        c = [k for k, s in json.load(open(f))["cells"].items() if s.get("tags", {}).get("q", 0) >= 1]
        if c: jobs.append((os.path.basename(f)[:-5], c))
    L, N = [], collections.Counter()
    with ProcessPoolExecutor(4, mp.get_context("spawn"), max_tasks_per_child=1) as ex:
        for o, n in ex.map(region, jobs): L += o; N += n
    M = collections.defaultdict(list)
    for q in L: M[q["module"]].append(q)
    print(f"{sum(len(c) for _, c in jobs)} cells in full detail, {sum(N.values())} buildings, {len(L)} differ")
    for m, q in sorted(M.items(), key=lambda x: -len(x[1])): w = min(q, key=lambda v: min(v["overlap"])); print(f"{m}: {len(q)} of {N[m]}, worst {w['building']} in {w['cell']}, overlap {w['overlap']}, missing {w['missing']}")
    if "--json" in sys.argv: json.dump(L, open(sys.argv[sys.argv.index("--json") + 1], "w"))
