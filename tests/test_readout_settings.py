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
third = shown_rcs(make_env(first_person=0))
check("controller.render.hs_fps" in third and "controller.render.hs_cps" in third and any("third_person" in k for k in third),
      "your own third-person view (F5): both counters plus your normal player")
for name, kw in {"other players": dict(first_person=0, local=0), "HUD paper doll": dict(first_person=0, paper=1),
                 "inventory / pause doll": dict(first_person=0, paper=1, ui=1), "inventory live view": dict(first_person=0, ui=1)}.items():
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
    piv = next(b for b in GEO[line]["bones"] if b["name"] == f"hs_{line}")["pivot"]
    r, t = box(line)[1], box(line)[2]
    check(abs(piv[0] - r) < 0.01 and abs(piv[1] - (t + 0)) < 1.5, f"{line}: grows from its top-right corner (pivot {piv[:2]})")
for v, want in ((100, 1.0), (50, 0.5), (300, 3.0), (0, 1.0)):
    check(transform(make_env(settings={"hs:fps_size": v}), "fps")[1] == want, f"size {v}% -> scale {want}")

# 7. locked to the screen: both counters hang off a bone turned exactly like vanilla's first-person body
cam = ANIM["animation.hs.cam"]["bones"]["hs_cam"]["rotation"]
check(cam == ["query.target_x_rotation", "query.target_y_rotation", 0.0], f"hs_cam follows the look direction like vanilla's body: {cam}")
for line in ("fps", "cps"):
    bones = {b["name"]: b for b in GEO[line]["bones"]}
    check(bones["hs_cam"]["pivot"] == [0.0, 24.0, 0.0] and bones["hs_cam"].get("parent") == "hs_cam3p" and bones["hs_cam3p"].get("parent") == "hs_cam3", f"{line}: hs_cam sits at the body pivot, under hs_cam3p / hs_cam3")
    check("parent" not in bones["hs_cam3"] and abs(bones["hs_cam3"]["pivot"][1] - 1.62 * 16 / 0.9375) < 0.01, f"{line}: hs_cam3 turns around the eye")
    check(bones[f"hs_{line}"].get("parent") == "hs_cam", f"{line}: counter is a child of hs_cam, so it turns with the camera")
anim_list = [list(a.keys())[0] if isinstance(a, dict) else a for a in ent["scripts"]["animate"]]
check("hs_cam" in anim_list and anim_list.index("hs_cam") < anim_list.index("hs_fps_tf"), "hs_cam animation runs in first person, before the move/resize")
tp = ANIM["animation.hs.cam_tp"]["bones"]
check("query.camera_rotation(1)" in tp["hs_cam3"]["rotation"][1] and tp["hs_cam3p"]["rotation"][0] == "query.camera_rotation(0)",
      "third person: hs_cam3 turns with the camera, hs_cam3p then tilts with it")
check("camera_distance_range_lerp" in str(tp["hs_cam"]["position"][2]) and 0 < tp["hs_cam"]["scale"] < 1,
      "third person: the counters move back to the camera and shrink to the same on-screen size")
for x in tp["hs_cam3"]["rotation"] + tp["hs_cam3p"]["rotation"] + tp["hs_cam"]["position"]:
    if isinstance(x, str): parse_only(x)
# 8. the arm still swings: the pack's player file sets the swing variable the game's own first-person animations read
#    (1.21.130+: first_person_item_rotation_factor; 1.21.100 - 1.21.120: first_person_rotation_factor)
main_pre = " ".join(ent["scripts"]["pre_animation"])
check("first_person_item_rotation_factor" in main_pre, "main pack sets v.first_person_item_rotation_factor (the 1.21.130+ swing)")
leg = json.load(open(os.path.join(os.path.dirname(__file__), "..", "packs", "HUDSuite_RP_legacy", "entity", "player.entity.json")))
leg_pre = " ".join(leg["minecraft:client_entity"]["description"]["scripts"]["pre_animation"])
check("variable.first_person_rotation_factor" in leg_pre, "legacy pack sets variable.first_person_rotation_factor (the 1.21.100 - 1.21.120 swing)")
done()
