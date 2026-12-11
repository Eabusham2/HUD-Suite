"""FPS / CPS behaviour: runs the shipped entity Molang through molang_sim (FPS smoothing, CPS counting, digits)."""
from readout_common import *

import random
# The game keeps one set of variables for your player but draws it twice a frame here, as in game:
# the world draw (first-person arm/body) and the HUD copy (is_in_ui), each with its own clock and swing value.
def run_frames(e, n, dt, at_fn=None, ui_at=None):
    for i in range(n):
        e.wt = getattr(e, "wt", 0.0) + dt
        e.q["query.delta_time"] = dt
        e.q["query.is_in_ui"] = 0; e.q["query.life_time"] = e.wt
        e.vars["variable.attack_time"] = at_fn(e.wt) if at_fn else 0.0
        for s in MINE_PRE: e.run(s)
        e.q["query.is_in_ui"] = 1; e.q["query.life_time"] = e.wt + 517.25
        e.q["query.delta_time"] = random.choice([dt, 0.0004, 1.5])   # UI copies: their own (unreliable) frame times
        e.vars["variable.attack_time"] = ui_at(e.wt) if ui_at else random.choice([0.0, 0.2, 0.6, 0.0])
        for s in MINE_PRE: e.run(s)

# 4. FPS
for target in (60, 144, 240, 30):
    e = make_env(); run_frames(e, int(target * 2), 1 / target)
    check(abs(e.vars["variable.hs_fps"] - target) <= 1, f"steady {target} fps -> shows {e.vars['variable.hs_fps']:.0f}")
e = make_env(); updates = []; last = None
for i in range(240):
    run_frames(e, 1, 1/120)
    if e.vars["variable.hs_fps"] != last: updates.append(e.wt); last = e.vars["variable.hs_fps"]
check(len(updates) <= 10, f"display changes at most ~4x/s (changed {len(updates)}x in 2s)")
e = make_env(); run_frames(e, 50, 0.0)
check(0 <= e.vars["variable.hs_fps"] <= 999, f"zero frame time is ignored (shows {e.vars['variable.hs_fps']:.0f})")
e = make_env(); seen = []
for i in range(4 * 30):
    run_frames(e, 1, 1 / 30)
    if e.wt > 2: seen.append(e.vars["variable.hs_fps"])
check(min(seen) >= 29 and max(seen) <= 31, f"30 fps with UI copies drawing at odd times -> {min(seen):.0f}..{max(seen):.0f}")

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
for cps in (1, 2, 3, 4, 5, 6):
    for fps in (144, 60, 30):
        clicks = [1.0 + k / cps for k in range(cps * 3)]
        e = make_env(); seen = []
        def at_fn(t, f=swing_fn(clicks)): return f(t)
        for i in range(int(3.9 * fps)):
            run_frames(e, 1, 1/fps, at_fn)
            if 2.5 < e.wt < 3.9: seen.append(e.vars["variable.hs_cps"])
        avg = sum(seen) / len(seen)
        check(abs(avg - cps) <= 0.6, f"{cps} cps clicking at {fps} fps (a swing per click) -> reads {avg:.1f}")
# a dip or a one-frame gap inside one swing is not a second click
def dippy(click_times, dur=0.3):
    base = swing_fn(click_times)
    def at(t):
        v = base(t)
        frac = v * dur
        if 0.12 < frac < 0.13: return 0.0          # one-frame gap mid-swing
        if 0.2 < frac < 0.21: return v - 0.05      # small step back (interpolation jitter)
        return v
    return at
clicks = [1.0 + k / 3 for k in range(9)]; e = make_env(); seen = []
for i in range(int(3.9 * 144)):
    run_frames(e, 1, 1/144, dippy(clicks))
    if 2.5 < e.wt < 3.9: seen.append(e.vars["variable.hs_cps"])
check(abs(sum(seen) / len(seen) - 3) <= 0.6, f"3 cps with a gap and a step back inside each swing -> reads {sum(seen)/len(seen):.1f}")
e = make_env()
run_frames(e, int(3 * 144), 1/144, swing_fn([1.0 + k / 10 for k in range(5)]))   # last click 1.4s, check at 3.0s
check(e.vars["variable.hs_cps"] == 0, f"drops to 0 after clicking stops (reads {e.vars['variable.hs_cps']:.0f})")
clicks = [1.0 + k / 12 for k in range(36)]; e = make_env(); seen = []
for i in range(int(3.9 * 144)):
    run_frames(e, 1, 1/144, swing_fn(clicks, restart=False))
    if 2.5 < e.wt < 3.9: seen.append(e.vars["variable.hs_cps"])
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
        if 2.5 < e.wt < 3.9: seen.append(e.vars["variable.hs_cps"])
    print(f"INFO {cps:2d} cps if the game only restarts a swing past halfway (Java rule) -> reads {sum(seen)/len(seen):.1f}")

e = make_env(); run_frames(e, 3 * 144, 1/144)
check(e.vars["variable.hs_cps"] == 0, f"no clicks: a HUD copy with its own swing value adds nothing (reads {e.vars['variable.hs_cps']:.0f})")


# 6. digit rendering: exactly one glyph per slot, right-aligned numbers, no leading zeros
for fps, cps in ((0, 0), (7, 3), (60, 8), (144, 12), (999, 20), (100, 10)):
    e = make_env()
    t1, t2 = text(e, "fps", fps, cps), text(e, "cps", fps, cps)
    check(t1 == f"FPS{fps:>4}" and t2 == f"CPS{cps:>4}", f"fps={fps} cps={cps} renders {t1!r} / {t2!r}")
    glyphs = [b for line in ("fps", "cps") for b in visible(e, line)]
    xs = [(round(b["cubes"][1]["origin"][0], 3), round(b["cubes"][1]["origin"][1], 3)) for b in glyphs]
    check(len(xs) == len(set(xs)), f"  no two glyphs drawn in the same slot")
done()
