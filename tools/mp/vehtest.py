"""Browser tests of the vehicle types (start a test relay first: MP_PORT=8192 MP_ORIGINS=http://127.0.0.1:8090 python relay.py): vehtest.py drive|crowd|old PORT BASEURL [hour]  (pictures in /tmp/vehtest/)
drive: Drive mode, picker, every type driven for a few seconds (speed, fps, errors). crowd: 40 other cars of all types from vsim.py, lineup picture, fps. old: the same crowd seen by a page."""
import sys, json, time, subprocess, math, os
from playwright.sync_api import sync_playwright
MODE, PORT, BASE = sys.argv[1], sys.argv[2], sys.argv[3]; HOUR = sys.argv[4] if len(sys.argv) > 4 else "13"; OUT = "/tmp/vehtest/"; os.makedirs(OUT, exist_ok=True)
X0, Y0 = float(os.environ.get("VX", 150)), float(os.environ.get("VY", -60)); CAM = (X0 - 40, Y0 - 40, 120, 0.8, -0.5)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=vulkan", "--enable-features=Vulkan", "--disable-vulkan-surface", "--ignore-gpu-blocklist", "--enable-gpu", "--autoplay-policy=no-user-gesture-required"])
    g = b.new_page(viewport=dict(width=1280, height=760)); L = []
    g.on("console", lambda m: L.append(f"{m.type}: {m.text}")); g.on("pageerror", lambda e: L.append("ERR " + str(e)))
    g.add_init_script("(() => { const W = window.WebSocket; window.WebSocket = function (u, p) { return new W(String(u).replace(/wss?:\\/\\/[^/]+\\/live/, 'ws://127.0.0.1:%s/live'), p); }; window.WebSocket.prototype = W.prototype; Object.assign(window.WebSocket, { CONNECTING: 0, OPEN: 1, CLOSING: 2, CLOSED: 3 }); try { sessionStorage.colour = 1; } catch {} })()" % PORT)
    t0 = time.time(); g.goto(BASE + "?cam=" + ",".join(map(str, CAM)) + "&hour=" + HOUR); g.wait_for_function("window.ready === true", timeout=180000); print("ready after", round(time.time() - t0), "s")
    fps = lambda s=4: (lambda n: (g.wait_for_timeout(s * 1000), round((g.evaluate("window.ksFrames") - n) / s, 1))[1])(g.evaluate("window.ksFrames"))
    shot = lambda n: g.screenshot(path=OUT + n + ".jpg", type="jpeg", quality=82)
    if MODE == "drive":
        g.wait_for_function("window.ks && window.ks.drive", timeout=60000); g.mouse.click(640, 300); g.keyboard.press("Digit3"); g.wait_for_timeout(2500)
        print("picker open:", g.evaluate("!document.getElementById('garage')?.hidden"), "cards:", g.evaluate("document.querySelectorAll('#garage li').length"), "vehicles api:", g.evaluate("Object.keys(ks.vehicles || {})")); shot("picker")
        g.wait_for_function("ks.drive.group.visible && !ks.drive.state.loading", timeout=60000)
        order = [int(t) for t in os.environ.get("TYPES", "1,2,3,4,5,6,7,8,9,0").split(",")]
        for i, t in enumerate(order):
            if i % 2 == 0:
                if g.evaluate("document.getElementById('garage').hidden"): g.keyboard.press("KeyV"); g.wait_for_timeout(400)
                g.click(f"#garage li:nth-child({t + 1}) button")
            else: g.evaluate(f"ks.vehicles.set({t})")
            g.wait_for_function(f"ks.drive.type === {t} && ks.drive.model.type === {t if t else 'undefined'}", timeout=30000); g.keyboard.press("KeyR"); g.wait_for_timeout(1500)
            if t == 7: g.keyboard.press("KeyB")
            g.keyboard.down("KeyW"); f = fps(4); sp = g.evaluate("ks.drive.state.kmh"); g.keyboard.up("KeyW"); shot(f"drive_{t}")
            g.keyboard.press("KeyC"); g.wait_for_timeout(700); shot(f"hood_{t}"); g.keyboard.press("KeyC"); g.wait_for_timeout(700); shot(f"inside_{t}"); g.keyboard.press("KeyC")
            s = g.evaluate("[ks.drive.type, ks.drive.car.c.m, ks.drive.state.gear, ks.drive.car.rescues || 0, document.getElementById('garage').hidden, !document.getElementById('vehbar').hidden, ks.drive.state.siren]")
            print(f"type {t}: {sp:.0f} km/h after 4 s, fps {f}, [type, mass, gear, rescues, picker hidden, bar shown, siren] {s}"); g.keyboard.down("KeyS"); g.wait_for_timeout(2500); g.keyboard.up("KeyS")
        print("stored:", g.evaluate("localStorage.vehicle")); g.keyboard.press("Digit2"); g.wait_for_timeout(1500); print("walk: parked car visible", g.evaluate("ks.drive.group.visible"), "nearest", g.evaluate("JSON.stringify(ks.vehicles.nearest(-ks.cam.position.z * 0 + ks.cam.position.x, -ks.cam.position.z, 15))")); shot("parked")
    else:
        g.wait_for_function("window.ks && window.ks.ground", timeout=60000); g.wait_for_timeout(3000)
        l = g.evaluate(f"(() => {{ const l = ks.ground.lane({X0}, {Y0}, 0, 80); return l && [l.x, l.y, l.z, l.yaw]; }})()"); print("lane", l); C = []
        x, y, z, yaw = l
        for k in range(10):
            q = g.evaluate(f"(() => {{ const l = ks.ground.lane({x - math.sin(yaw) * k * 7.5}, {y + math.cos(yaw) * k * 7.5}, {yaw}, 20); return l && [l.x, l.y, l.z, l.yaw]; }})()")
            if q: C.append([q[0], q[1], q[2], q[3], k, (k * 5) % 12, 0])
        import random; random.seed(3)
        for k in range(30):
            q = g.evaluate(f"(() => {{ const l = ks.ground.lane({X0 + random.uniform(-160, 160)}, {Y0 + random.uniform(-160, 160)}, {random.uniform(0, 6.28)}, 30); return l && [l.x, l.y, l.z, l.yaw]; }})()")
            if q: C.append([q[0], q[1], q[2], q[3], k % 10, k % 12, 1])
        json.dump(C, open(OUT + "cars.json", "w")); sim = subprocess.Popen(["/srv/krasno/tools/py/bin/python", os.path.join(os.path.dirname(os.path.abspath(__file__)), "vsim.py"), PORT, OUT + "cars.json", "75"])
        mid = C[4]; side = mid[3] + math.pi / 2; g.evaluate(f"ks.ctl.look({mid[0]}, {mid[1]}, 30, 24, {{ yaw: {mid[3] + 0.9} }})"); g.wait_for_timeout(12000)
        print("cars known:", g.evaluate("ks.live ? ks.live.cars.size : -1"), "types loaded:", g.evaluate("ks.live && ks.live.fleet.T ? [...ks.live.fleet.T.keys()] : 'old page'"), "types seen:", g.evaluate("ks.live ? [...ks.live.cars.values()].map(c => c.type ?? 'x').join('') : ''"))
        print(f"fps with {len(C)} cars around ({MODE}):", fps(5)); shot(f"{MODE}_lineup")
        g.evaluate(f"ks.ctl.look({mid[0]}, {mid[1]}, 14, 3.5, {{ yaw: {mid[3] + 2.4} }})"); g.wait_for_timeout(5000); shot(f"{MODE}_close")
        g.evaluate(f"ks.ctl.look({X0}, {Y0}, 260, 170, {{ yaw: 0.8 }})"); g.wait_for_timeout(6000); print("fps from above:", fps(5)); shot(f"{MODE}_above"); sim.kill()
    print("console:", [q for q in L if not q.startswith("debug")][:12]); b.close()
