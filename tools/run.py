"""Runs the agents: keeps N OpenCode sessions busy, checks their work, publishes what passes. State in /srv/krasno/work/state.json, so it can be restarted."""
import re, json, os, sys, time, subprocess, threading, shutil, hashlib, glob, signal, collections, traceback
W, P, A, SITE = "/srv/krasno/work", "/srv/krasno/project", "/srv/krasno/project/accepted", "/srv/krasno/site"
N = int(os.environ.get("AGENTS", 28)); LK = threading.RLock(); GATE = threading.Semaphore(4); FEED = collections.deque(maxlen=12)
def tasks():
    """tasks.json = shared modules; area_tasks.json = the city, neighbourhood by neighbourhood (tools/tasks_area.py), in order."""
    return [t for f in ("tasks.json", "area_tasks.json") if os.path.exists(f"{W}/{f}") for t in json.load(open(f"{W}/{f}"))]
def tstamp(): return [os.stat(f"{W}/{f}").st_mtime_ns for f in ("tasks.json", "area_tasks.json") if os.path.exists(f"{W}/{f}")]
ACT = {}
T = {t["id"]: t for t in tasks()}; SF = W + "/state.json"; S = json.load(open(SF)) if os.path.exists(SF) else {}
def reload():
    """Pick up new or changed tasks from tasks.json while running."""
    L = tasks(); ids = {t["id"] for t in L}
    for k in [k for k in T if k not in ids]: T.pop(k)                       # removed from the list: its agent stops
    for t in L: T[t["id"]] = t; S.setdefault(t["id"], dict(state="todo", live=False, rounds=0, tokens=0))
reload()
def up():
    import urllib.request
    try: return urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=5).status == 200
    except Exception: return False
def wait_model():
    """Block while the model is off (GPUs shut down, loading). Nothing counts as a failure meanwhile."""
    w = False
    while not up(): w = True; PAUSED[0] = True; time.sleep(10)
    if w: PAUSED[0] = False; time.sleep(5)
    return w
PAUSED = [False]
def note(i):
    """Text in work/ID/note.txt (or work/note_ID.txt before the workspace exists) is handed to the agent once, with its next message."""
    r = ""
    for f in (f"{W}/{i}/note.txt", f"{W}/note_{i}.txt"):
        if os.path.exists(f): r += "\n\nIMPORTANT NEW INFORMATION FROM THE PROJECT LEAD:\n" + open(f, encoding="utf-8").read(); os.replace(f, f + ".sent")
    return r

def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
def save():
    with LK: json.dump(S, open(SF + ".t", "w"), indent=0); os.replace(SF + ".t", SF)
def own(t, rel): return any(rel == o or o.endswith("/") and rel.startswith(o) for o in t["owns"])
def files(t): return [f for f in t["owns"] if os.path.isfile(f"{W}/{t['id']}/{f}")]
def sig(t): return hashlib.md5(b"".join(open(f"{W}/{t['id']}/{f}", "rb").read() for f in sorted(files(t)))).hexdigest()
def put(src, dst): os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst + ".new~"); os.replace(dst + ".new~", dst)

def workspace(t):
    d = f"{W}/{t['id']}"
    if os.path.exists(d + "/AGENTS.md"): return d
    os.makedirs(d + "/out", exist_ok=True)
    os.path.lexists(d + "/cityphotos") or os.symlink("/srv/krasno/city/photos", d + "/cityphotos")
    for x in ("ks", "data", "photos", "docs", "node_modules"): os.path.lexists(f"{d}/{x}") or os.symlink(f"{P}/{x}", f"{d}/{x}")
    shutil.copytree(A, d + "/gen", dirs_exist_ok=True, ignore=shutil.ignore_patterns("web", "*~", "__pycache__", "assets", "overrides", "cells"))
    if t["id"] == "signs": shutil.copytree(A + "/assets", d + "/gen/assets", dirs_exist_ok=True)
    elif not os.path.lexists(d + "/gen/assets"): os.symlink(A + "/assets", d + "/gen/assets")
    for x in ("overrides", "cells"):                                        # only the own cells: thousands of others exist
        os.makedirs(f"{d}/gen/{x}", exist_ok=True)
        for o in t["owns"]:
            if o.startswith(f"gen/{x}/") and os.path.exists(f"{A}/{o[4:]}"): shutil.copy(f"{A}/{o[4:]}", f"{d}/{o}")
    if any(o.startswith("web/") for o in t["owns"]): shutil.copytree(P + "/web", d + "/web", dirs_exist_ok=True)
    elif not os.path.lexists(d + "/web"): os.symlink(P + "/web", d + "/web")
    shutil.copy(P + "/AGENTS.md", d + "/AGENTS.md"); return d

def sh(d, cmd, to=900):
    env = dict(os.environ, PATH="/srv/krasno/tools:" + os.environ["PATH"]); p = subprocess.Popen(cmd, shell=True, cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try: out, _ = p.communicate(timeout=to); return p.returncode == 0, out[-3500:]
    except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL); p.wait(); return False, f"the check took longer than {to} s: the code is too slow"

DEBUG = re.compile(r"""["']#(?:f00|0f0|00f|f0f|0ff|ff0000|00ff00|0000ff|ff00ff|00ffff)["']""", re.I)
def lint(t):
    """Things that must never go live: test colours and files that need a private helper."""
    d = f"{W}/{t['id']}"; o = []
    for f in files(t):
        if not f.endswith(".py"): continue
        for n, l in enumerate(open(f"{d}/{f}", encoding="utf-8"), 1):
            if DEBUG.search(l.split("#  ")[0]): o.append(f"{f}:{n}: pure test colour, use a real material colour: {l.strip()[:90]}")
            m = re.match(r"\s*(?:from|import)\s+(?:gen\.)?(cells|landmarks)(?:\.|\s+import\s+)(\w+)", l)
            if m and f"gen/{m[1]}/{m[2]}.py" not in t["owns"]: o.append(f"{f}:{n}: imports {m[1]}.{m[2]}, which is not published with your files. Put the helper functions into each file that needs them.")
    return o
def publish(t, quick=False):
    """Check the owned files; if fine copy them to accepted/ and into everyone's working copy."""
    d = f"{W}/{t['id']}"; miss = [o for o in t["owns"] if o != "review.json" and not o.startswith(("gen/overrides/", "gen/cells/", "gen/landmarks/" if t.get("area") else "-")) and not os.path.exists(f"{d}/{o}")]
    if miss: return False, "missing files: " + ", ".join(miss)
    bad = lint(t)
    if bad: return False, "\n".join(bad[:8])
    s = sig(t)
    with GATE: ok, out = sh(d, t["quick"] if quick else t["check"])
    if not ok: return False, out
    if sig(t) != s: return False, "The files changed during the check. Run it again."
    with LK:
        for f in files(t):
            if f == "review.json": shutil.copy(f"{d}/{f}", f"{W}/review_{t['id']}.json"); continue
            if f.startswith("web/"): put(f"{d}/{f}", f"{P}/{f}"); put(f"{d}/{f}", f"{SITE}/{f[4:]}"); continue
            put(f"{d}/{f}", f"{A}/{f[4:]}"); put(f"{d}/{f}", f"{P}/{f}")
            if "/assets/" in f: put(f"{d}/{f}", f"{SITE}/{f[4:]}")
            for o, st in S.items():
                if f.startswith(("gen/overrides/", "gen/cells/")): break
                if o in T and o != t["id"] and st["state"] == "running" and os.path.isdir(f"{W}/{o}/gen") and not own(T[o], f): put(f"{d}/{f}", f"{W}/{o}/{f}")
        new = not S[t["id"]]["live"]; S[t["id"]].update(live=True, sig=s); FEED.appendleft(("New: " if new else "Improved: ") + t["feed"]); save()
    log("LIVE", t["id"], "quick" if quick else "full"); return True, out

def act(p):
    """Plain words for the public list of agents."""
    n, a = p.get("tool"), p.get("state", {}).get("input", {}); f, c = str(a.get("path") or a.get("filePath") or ""), str(a.get("command", ""))
    if n == "read": return "Looking at a photo" if "photos/" in f else "Looking at its render" if f.endswith((".jpg", ".png")) else "Reading"
    if n in ("edit", "write", "patch", "apply_patch", "multiedit"): return "Writing code"
    return "Rendering" if "ks shot" in c else "Checking its work" if "ks check" in c else "Looking up map data" if "ks info" in c or "ks list" in c else "Working"
def agent(t, msg, limit=2700):
    """One OpenCode turn. Returns when the agent stops."""
    i = t["id"]; d = f"{W}/{i}"; sid = "ses_" + hashlib.sha1(i.encode()).hexdigest()[:26]
    env = dict(os.environ, XDG_DATA_HOME=d + "/.data", PATH="/srv/krasno/tools:" + os.environ["PATH"], OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    p = subprocess.Popen(["opencode", "run", "--auto", "--standalone", "--format", "json", "--session", sid, msg], cwd=d, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=open(d + "/err.log", "a"), text=True, start_new_session=True)
    last = [time.time()]; t0 = time.time(); final = [""]
    def rd():
        with open(d + "/log.jsonl", "a") as L:
            for l in p.stdout:
                last[0] = time.time(); L.write(l); L.flush()
                try: e = json.loads(l)
                except Exception: continue
                if e.get("type") == "tool_use": ACT[i] = (act(e["part"]), time.time())
                if e.get("type") == "step_finish": k = e["part"].get("tokens", {}); S[i]["tokens"] += k.get("output", 0) + k.get("reasoning", 0); S[i]["steps"] = S[i].get("steps", 0) + 1
                if e.get("type") == "text": final[0] = e["part"].get("text", "")[-600:]
    th = threading.Thread(target=rd, daemon=True); th.start(); seen, tried, nextq = None, S[i].get("sig"), time.time() + 100
    while p.poll() is None:
        time.sleep(3)
        if i not in T: os.killpg(p.pid, signal.SIGTERM); time.sleep(3); p.poll() is None and os.killpg(p.pid, signal.SIGKILL); break
        if time.time() - last[0] > 900 or time.time() - t0 > limit:
            log("stop turn", i); os.killpg(p.pid, signal.SIGTERM); time.sleep(4)
            if p.poll() is None: os.killpg(p.pid, signal.SIGKILL)
            break
        if time.time() > nextq and not i.startswith("web") and files(t):        # show work in progress as soon as it passes a quick check
            s = sig(t)
            if s == seen and s != tried: tried = s; t.get("area") and publish(t, True)      # shared modules are used all over the city: only finished versions go live
            seen = s; nextq = time.time() + (25 if s != tried else 75)
    p.wait(); th.join(5); return p.returncode, final[0]

def collect(t, d):
    """Defects that area agents saw in shared modules: gathered for tools/tasks_area.py, which turns them into improvement tasks."""
    try:
        for x in json.load(open(d + "/review.json", encoding="utf-8"))[:12]:
            with LK, open(W + "/defects.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(dict(x, by=t["id"], t=time.time()), ensure_ascii=False) + "\n")
    except Exception: pass
POLISH = "Your check passes and your work is live. Now act as a strict art director who sees it for the first time. Open 3 photos of the real thing again, render 4 different examples (choose other ones than before) at street level and from above, and look at each picture. List the 5 most visible differences from reality or ugly spots (wrong proportions, repetition, flicker, gaps, floating parts, flat or wrong colours). Fix all five, render again to prove it, then make your check pass again."
def work(t):
    i = t["id"]; s = S[i]; d = workspace(t); fin = ""
    try:
        msg = f"Task {i}: {t['title']}\nYou own: {', '.join(t['owns'])}\nYour check: {t['check']}\n\n{t['prompt']}\n\nWork on your own until it is finished; nobody can answer questions." if not s.get("steps") else "Continue your task where you stopped. Finish it and make your check pass."
        pol, errs = 0 if s.get("first") else t["polish"], 0
        for _ in range(14):
            if i not in T: log("CANCELLED", i); s["state"] = "cancelled"; save(); return
            t = T[i]; st = s.get("steps", 0); wait_model(); rc, fin = agent(t, msg + note(i)); s["rounds"] += 1; save()
            if i not in T: continue
            if not up(): wait_model(); msg = "The model was switched off for a while. Continue your task where you stopped, finish it and make your check pass."; continue
            if rc and s.get("steps", 0) == st:
                errs += 1; log("agent error", i, rc, open(d + "/err.log").read()[-300:].replace("\n", " ")); time.sleep(15)
                if errs > 4: break
                continue
            ok, out = publish(t)
            if ok and not pol and not (os.path.exists(d + "/note.txt")): break
            if ok and not pol: msg = "Your check passes. There is new information; act on it, then make your check pass again."; continue
            if ok: pol -= 1; s["first"] = True; msg = POLISH
            else: log("check failed", i, out[-160:].replace("\n", " ")); msg = f"Your check does not pass yet:\n\n{out[-3000:]}\n\nFind the cause, fix it in your own files and run the check again until it prints CHECK OK."
        s["state"] = "done" if s["live"] else "failed"; s["note"] = fin
        if t.get("area"): collect(t, d); shutil.rmtree(d, ignore_errors=True)
    except Exception: traceback.print_exc(); s["state"] = "failed"
    s["t1"] = time.time(); log(s["state"].upper(), i, "rounds", s["rounds"], "tokens", s["tokens"]); save()

def ready(t):
    if any(S[k]["state"] == "running" and k != t["id"] and set(T[k]["owns"]) & set(t["owns"]) - {"review.json"} for k in list(T)): return False      # never two agents in one file
    return not t["after"] or all(S[k]["state"] in ("done", "failed", "cancelled") or S[k].get("first") for k in T if T[k]["group"] == t["after"])
def webver(): return hashlib.md5(b"".join(open(f, "rb").read() for f in sorted(glob.glob(SITE + "/*.js") + glob.glob(SITE + "/*.html") + glob.glob(SITE + "/engine/*.js") + glob.glob(SITE + "/ui/*.js")))).hexdigest()[:8]
def jput(n, o): json.dump(o, open(f"{SITE}/{n}.t", "w"), ensure_ascii=False); os.replace(f"{SITE}/{n}.t", f"{SITE}/{n}")
FC = [None]
def order():
    """Areas in working order with the state of their tasks."""
    O = {}
    for k, t in list(T.items()):
        if t.get("area"): O.setdefault(t["area"], []).append(k)
    return O
FIN = ("done", "failed", "cancelled")
def typical():
    """Median tokens a finished task of each kind took."""
    g = collections.defaultdict(list)
    for k, t in list(T.items()):
        if S[k]["state"] == "done" and S[k]["tokens"]: g[kind(t)].append(S[k]["tokens"])
    return {k: sorted(v)[len(v) // 2] for k, v in g.items() if len(v) >= 3}
def kind(t): return "landmark" if t["id"].startswith("lm-") else "streets" if t.get("area") else "shared"
def pct(k, ty):
    """Progress of one task in %. Estimate: work done so far compared with a typical task of its kind, held inside the stage it has really reached (nothing live < 60, live < 85, check passed < 97)."""
    t, v = T[k], S[k]
    if v["state"] in FIN: return 100
    if v["state"] != "running" and not v["tokens"]: return 0
    x = v["tokens"] / max(1, ty.get(kind(t), 110000 if kind(t) == "shared" else 60000)); lo, hi = (85, 97) if v.get("first") else (40, 85) if v["live"] else (2, 60)
    return round(max(lo, min(hi, 100 * x)))
def summary():
    """Everything the website's progress bars need."""
    ty = typical(); K = list(T); pc = {k: pct(k, ty) for k in K}; out = {}
    for n in ("shared", "streets", "landmark"): L = [k for k in K if kind(T[k]) == n]; out[n] = dict(done=sum(S[k]["state"] in FIN for k in L), total=len(L), pct=round(sum(pc[k] for k in L) / max(1, len(L)), 1))
    O = order(); now = time.time(); rec = [S[k]["t1"] for k in K if T[k].get("area") and S[k]["state"] == "done" and S[k].get("t1", 0) > now - 5400]; eta = None
    if len(rec) >= 12: left = sum(1 - pc[k] / 100 for k in K if T[k].get("area")); span = max(900, now - max(min(rec), now - 5400)); eta = round(now + left / (len(rec) / span))
    return dict(pct=round(sum(pc.values()) / max(1, len(pc)), 1), groups=out, areas=dict(done=sum(all(S[k]["state"] in FIN for k in L) for L in O.values()), total=len(O)), eta=eta), pc
def focus(pc):
    """The area everybody works in: the first one in the list that is not finished. The website and the tile builder follow it."""
    O = order(); fin = ("done", "failed", "cancelled"); L = [a for a in O if any(S[k]["state"] not in fin for k in O[a])]; a = L[0] if L else None
    if not a: return
    K = O[a]; t = T[K[0]]; nm = lambda x: T[O[x][0]]["area_name"]
    jput("focus.json", dict(area=a, name=t["area_name"], name_bg=t.get("area_name_bg"), bounds=t["bounds"], cells=t["area_cells"], agents=sum(S[k]["state"] == "running" for k in K), done=sum(S[k]["state"] in fin for k in K), total=len(K), next=[dict(area=x, name=nm(x), bounds=T[O[x][0]]["bounds"]) for x in L[1:4]], finished=[dict(area=x, name=nm(x), bounds=T[O[x][0]]["bounds"]) for x in O if x not in L], areas=len(O), pct=round(sum(pc.get(k, 0) for k in K) / len(K), 1), tasks=[dict(id=k, title=T[k]["title"], kind=kind(T[k]), cells=[o[10:-3] for o in T[k]["owns"] if o.startswith("gen/cells/")], state="done" if S[k]["state"] in FIN else "working" if S[k]["state"] == "running" else "waiting", pct=pc.get(k, 0)) for k in K], shared=sum(S[k]["state"] == "running" for k in list(T) if not T[k].get("area"))))
    if FC[0] != a: FC[0] = a; log("FOCUS", a, t["area_name"])
def progress():
    while True:
        try:
            R = sum(S[k]["state"] == "running" for k in T); D = sum(S[k]["state"] in ("done", "failed", "cancelled") for k in T)
            sm, pc = summary(); now = time.time(); RU = sorted((k for k in list(T) if S[k]["state"] == "running"), key=lambda k: S[k].get("t0", 0))
            jput("agents.json", dict(t=now, model=not PAUSED[0], agents=[dict(id=k, title=T[k]["title"], area=T[k].get("area_name", "All of Sofia"), act="Waiting for the model" if PAUSED[0] else ACT[k][0] if k in ACT and now - ACT[k][1] < 240 else "Thinking", since=round(S[k].get("t0", now)), pct=pc.get(k, 0), steps=S[k].get("steps", 0), tokens=S[k]["tokens"]) for k in RU])); focus(pc)
            json.dump(dict(sm, state="finished" if D == len(T) else "paused, model is off" if PAUSED[0] else "building", done=D, total=len(T), running=R, feed=list(FEED), app=webver(), materials=hashlib.md5(open(SITE + "/materials.json", "rb").read()).hexdigest()[:8], tokens=sum(S[k]["tokens"] for k in T), t=time.time()), open(SITE + "/progress.t", "w"), ensure_ascii=False); os.replace(SITE + "/progress.t", SITE + "/progress.json")
        except Exception as e: log("progress", e)
        time.sleep(3)
for k in T:
    if S[k]["state"] == "cancelled": S[k]["state"] = "todo"
    if S[k]["state"] == "running": S[k]["state"] = "todo"
for k in sorted((k for k in T if S[k]["live"]), key=lambda k: S[k].get("t1", 0)): FEED.appendleft("New: " + T[k]["feed"])
threading.Thread(target=progress, daemon=True).start(); log("start", len(T), "tasks", N, "agents")
mt = tstamp(); last_end = time.time()
while True:
    m2 = tstamp()
    if m2 != mt:
        try: reload(); mt = m2; log("tasks reloaded:", len(T))
        except Exception as e: log("reload", e)
    todo = [k for k in T if S[k]["state"] == "todo"]; run = sum(S[k]["state"] == "running" for k in T)
    for k in todo:
        if run >= N: break
        if ready(T[k]): S[k].update(state="running", t0=time.time()); run += 1; log("START", k); threading.Thread(target=work, args=(T[k],), daemon=True).start(); time.sleep(.5)
    save()
    if todo or run: last_end = time.time()
    time.sleep(2)
