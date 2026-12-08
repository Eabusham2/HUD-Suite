"""FPS / CPS behaviour: runs the shipped entity Molang through molang_sim (FPS smoothing, CPS counting, digits)."""
from readout_common import *

def run_frames(e, n, dt, at_fn=None):
    for i in range(n):
        e.q["query.delta_time"] = dt; e.q["query.life_time"] += dt
        e.vars["variable.attack_time"] = at_fn(e.q["query.life_time"]) if at_fn else 0.0
        for s in MINE_PRE: e.run(s)

# 4. FPS
for target in (60, 144, 240, 30):
    e = make_env(); run_frames(e, int(target * 2), 1 / target)
    check(abs(e.vars["variable.hs_fps"] - target) <= 1, f"steady {target} fps -> shows {e.vars['variable.hs_fps']:.0f}")
e = make_env(); updates = []; last = None
for i in range(240):
    run_frames(e, 1, 1/120)
    if e.vars["variable.hs_fps"] != last: updates.append(e.q["query.life_time"]); last = e.vars["variable.hs_fps"]
check(len(updates) <= 10, f"display changes at most ~4x/s (changed {len(updates)}x in 2s)")
e = make_env(); run_frames(e, 50, 0.0)
check(0 <= e.vars["variable.hs_fps"] <= 999, f"zero frame time is clamped (shows {e.vars['variable.hs_fps']:.0f})")

# 5. CPS from attack_time (swing 0->1 over 0.3 s, restarted by every click)
def swing_fn(click_times, restart=True, dur=0.3):
    def at(t):
        past = [c for c in click_times if c <= t]
        if not past: return 0.0
        start = past[-1] if restart else None
        if not restart:  # a click only starts a swing if no swing running
            start = None
            for c in past:
                if start is None or c - start >= dur: start = c
        p = (t - start) / dur
        return p if p < 1 else 0.0
    return at
for cps in (1, 5, 8, 12, 16, 20):
    clicks = [1.0 + k / cps for k in range(cps * 3)]
    e = make_env(); seen = []
    def at_fn(t, f=swing_fn(clicks)): return f(t)
    for i in range(int(3.9 * 144)):
        run_frames(e, 1, 1/144, at_fn)
        if 2.5 < e.q["query.life_time"] < 3.9: seen.append(e.vars["variable.hs_cps"])
    avg = sum(seen) / len(seen)
    check(abs(avg - cps) <= 1.0, f"{cps:2d} cps clicking (swing restarts each click) -> reads {avg:.1f}")
e = make_env()
run_frames(e, int(3 * 144), 1/144, swing_fn([1.0 + k / 10 for k in range(5)]))   # last click 1.4s, check at 3.0s
check(e.vars["variable.hs_cps"] == 0, f"drops to 0 after clicking stops (reads {e.vars['variable.hs_cps']:.0f})")
clicks = [1.0 + k / 12 for k in range(36)]; e = make_env(); seen = []
for i in range(int(3.9 * 144)):
    run_frames(e, 1, 1/144, swing_fn(clicks, restart=False))
    if 2.5 < e.q["query.life_time"] < 3.9: seen.append(e.vars["variable.hs_cps"])
print(f"INFO 12 cps if the game never restarts a running swing -> reads {sum(seen)/len(seen):.1f}")
def half_restart(click_times, dur=0.3):
    def at(t):
        start = None
        for c in click_times:
            if c > t: break
            if start is None or c - start >= dur / 2: start = c
        if start is None: return 0.0
        p = (t - start) / dur
        return p if p < 1 else 0.0
    return at
for cps in (6, 8, 12, 16):
    clicks = [1.0 + k / cps for k in range(cps * 3)]; e = make_env(); seen = []
    for i in range(int(3.9 * 144)):
        run_frames(e, 1, 1/144, half_restart(clicks))
        if 2.5 < e.q["query.life_time"] < 3.9: seen.append(e.vars["variable.hs_cps"])
    print(f"INFO {cps:2d} cps if the game only restarts a swing past halfway (Java rule) -> reads {sum(seen)/len(seen):.1f}")

# 6. digit rendering: exactly one glyph per slot, right-aligned numbers, no leading zeros
for fps, cps in ((0, 0), (7, 3), (60, 8), (144, 12), (999, 20), (100, 10)):
    e = make_env()
    t1, t2 = text(e, "fps", fps, cps), text(e, "cps", fps, cps)
    check(t1 == f"FPS{fps:>4}" and t2 == f"CPS{cps:>4}", f"fps={fps} cps={cps} renders {t1!r} / {t2!r}")
    glyphs = [b for line in ("fps", "cps") for b in visible(e, line)]
    xs = [(round(b["cubes"][1]["origin"][0], 3), round(b["cubes"][1]["origin"][1], 3)) for b in glyphs]
    check(len(xs) == len(set(xs)), f"  no two glyphs drawn in the same slot")
done()
