"""Publishes every running task's files that pass the quick check (used before a shutdown; needs no GPU)."""
src = open("/srv/krasno/project/tools/run.py", encoding="utf-8").read(); exec(src[:src.index("def agent(")])
from concurrent.futures import ThreadPoolExecutor
GATE = threading.Semaphore(8)
def go(k):
    t = T[k]
    if k.startswith("web") or not files(t) or S[k].get("sig") == sig(t): return k, "unchanged or web"
    try: ok, out = publish(t, t["group"] == "A"); return k, "PUBLISHED" if ok else "not ready: " + out[-140:].replace("\n", " ")
    except Exception as e: return k, repr(e)
for r in ThreadPoolExecutor(8).map(go, [k for k in T if S[k]["state"] == "running"]): print(*r, flush=True)
