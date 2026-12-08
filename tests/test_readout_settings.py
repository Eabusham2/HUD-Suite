"""v3.4: FPS and CPS are two first-person models, each with its own show / size / move pack settings."""
import json, os
from readout_common import *

# 1. everything parses
for s in MINE_INIT + MINE_PRE: parse_only(s.split("=", 1)[1].strip().rstrip(";"))
n = 0
for rc in RCS.values():
    for r in rc["part_visibility"]:
        (b, c), = r.items()
        if isinstance(c, str): parse_only(c); n += 1
for _, c in CONDS: parse_only(c)
for a in ANIM.values():
    for bone in a["bones"].values():
        for v in bone.values():
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str): parse_only(x)
check(True, f"{len(MINE_INIT) + len(MINE_PRE)} script lines, {n} visibility rules, {len(CONDS)} render conditions, animations all parse")

# 2. settings: read only where the game allows it, and every manifest setting is used
ent_txt = json.dumps(ent)
rd_txt = json.dumps(RCS) + json.dumps(ANIM)
check("pack_setting" not in ent_txt, "entity scripts never read pack settings (the game rejects that)")
check(all(f"'{k}'" in rd_txt for k in DEFAULTS), f"every gear setting is read by a render controller or animation: {sorted(DEFAULTS)}")
fps_txt, cps_txt = json.dumps(RCS["controller.render.hs_fps"]) + json.dumps(ANIM["animation.hs.fps_tf"]), json.dumps(RCS["controller.render.hs_cps"]) + json.dumps(ANIM["animation.hs.cps_tf"])
check("hs:cps" not in fps_txt and "hs:show_cps" not in fps_txt and "hs:fps" not in cps_txt and "hs:show_fps" not in cps_txt,
      "FPS and CPS are separate: neither one reads the other's settings")

# 3. where the counters are drawn
first = shown_rcs(make_env(first_person=1))
check("controller.render.hs_fps" in first and "controller.render.hs_cps" in first and "controller.render.player.first_person" in first,
      "first-person view: both counters plus the normal first-person hand")
for name, kw in {"third person / world": dict(first_person=0), "HUD paper doll": dict(first_person=0, paper=1),
                 "inventory / pause doll": dict(first_person=0, paper=1, ui=1)}.items():
    sh = shown_rcs(make_env(**kw))
    check(not [k for k in sh if "hs_" in k] and any("player" in k for k in sh), f"{name}: no counters, normal player")
check([k for k, _ in CONDS][-2:] == ["controller.render.hs_fps", "controller.render.hs_cps"], "vanilla render controllers kept, counters added after them")

# 4. what they read
e = make_env()
check(text(e, "fps") == "FPS 144" and text(e, "cps") == "CPS  12", f"defaults: {text(e, 'fps')!r} / {text(e, 'cps')!r}")
check(text(make_env(settings={"hs:show_fps": False}), "fps") == "" and text(make_env(settings={"hs:show_fps": False}), "cps") == "CPS  12", "'Show FPS' off hides only FPS")
check(text(make_env(settings={"hs:show_cps": False}), "cps") == "" and text(make_env(settings={"hs:show_cps": False}), "fps") == "FPS 144", "'Show CPS' off hides only CPS")

# 5. where they sit: top right, FPS above CPS, right edges lined up
def box(line):
    cs = [b["cubes"][1] for b in GEO[line]["bones"] if b.get("cubes")]
    return min(c["origin"][0] for c in cs), max(c["origin"][0] + c["size"][0] for c in cs), max(c["origin"][1] + c["size"][1] for c in cs)
(fl, fr, ft), (cl, cr, ct) = box("fps"), box("cps")
check(fl > 0 and cl > 0, "both lines are right of the screen centre (+x = screen right)")
check(ft > ct and ft > 0, f"FPS line (top y={ft:.1f}) is above the CPS line (top y={ct:.1f})")
check(abs(fr - cr) < 1e-6, "right edges line up")

# 6. move / resize, each counter on its own
for line in ("fps", "cps"):
    other = "cps" if line == "fps" else "fps"
    (x0, y0, _), s0 = transform(make_env(), line)
    (x1, y1, _), s1 = transform(make_env(settings={f"hs:{line}_x": 40, f"hs:{line}_y": -30, f"hs:{line}_size": 150}), line)
    (xo, yo, _), so = transform(make_env(settings={f"hs:{line}_x": 40, f"hs:{line}_y": -30, f"hs:{line}_size": 150}), other)
    check((x0, y0, s0) == (0, 0, 1.0), f"{line}: defaults -> no offset, 100 %")
    check(y1 < 0 and s1 == 1.5, f"{line}: move down/up -30 -> lower on screen ({y1:+.1f}), size 150 % -> x{s1}")
    check(x1 > 0, f"{line}: move left/right +40 -> moves right ({x1:+.1f}; +x = screen right)")
    check((xo, yo, so) == (0, 0, 1.0), f"{line}: moving/resizing it leaves {other} where it is")
    piv = GEO[line]["bones"][0]["pivot"]
    r, t = box(line)[1], box(line)[2]
    check(abs(piv[0] - r) < 0.01 and abs(piv[1] - (t + 0)) < 1.5, f"{line}: grows from its top-right corner (pivot {piv[:2]})")
for v, want in ((100, 1.0), (50, 0.5), (300, 3.0), (0, 1.0)):
    check(transform(make_env(settings={"hs:fps_size": v}), "fps")[1] == want, f"size {v}% -> scale {want}")
done()
