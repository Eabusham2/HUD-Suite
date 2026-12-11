"""FPS and CPS: two models drawn by a HUD control, each with its own show / size / move pack settings."""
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
    for bone in a.get("bones", {}).values():
        for v in bone.values():
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str): parse_only(x)
    for x in a.get("timeline", {}).values(): parse_only(x.split("=", 1)[1].strip().rstrip(";"))
check(True, f"{len(MINE_INIT) + len(MINE_PRE)} script lines, {n} visibility rules, {len(CONDS)} render conditions, animations all parse")

# 2. settings: read only where the game allows it, and every manifest setting is used
ent_txt = json.dumps(ent)
rd_txt = json.dumps(RCS) + json.dumps(ANIM)
check("pack_setting" not in ent_txt, "entity scripts never read pack settings (the game rejects that)")
check(all(f"'{k}'" in rd_txt for k in DEFAULTS), f"every gear setting is read by a render controller or animation: {sorted(DEFAULTS)}")
fps_txt, cps_txt = json.dumps(RCS["controller.render.hs_fps"]) + json.dumps(ANIM["animation.hs.fps_tf"]), json.dumps(RCS["controller.render.hs_cps"]) + json.dumps(ANIM["animation.hs.cps_tf"])
check("hs:cps" not in fps_txt and "hs:show_cps" not in fps_txt and "hs:fps" not in cps_txt and "hs:show_fps" not in cps_txt,
      "FPS and CPS are separate: neither one reads the other's settings")

# 3. where the counters are drawn: only in UI views of the player (the HUD control); never in the world
for name, kw in {"first-person view": dict(first_person=1), "third-person view (F5)": dict(first_person=0),
                 "other players": dict(first_person=0, local=0)}.items():
    sh = shown_rcs(make_env(**kw))
    check(not [k for k in sh if "hs_" in k] and any("player" in k for k in sh), f"{name}: no counters in the world, normal player")
hud = shown_rcs(make_env(first_person=0, ui=1))
check("controller.render.hs_fps" in hud and "controller.render.hs_cps" in hud, "UI view of your player (the HUD control): both counters")
check([k for k, _ in CONDS][-2:] == ["controller.render.hs_fps", "controller.render.hs_cps"], "vanilla render controllers kept, counters added after them")

# 4. what they read
e = make_env()
check(text(e, "fps") == "FPS 144" and text(e, "cps") == "CPS  12", f"defaults: {text(e, 'fps')!r} / {text(e, 'cps')!r}")
check(text(make_env(settings={"hs:show_fps": False}), "fps") == "" and text(make_env(settings={"hs:show_fps": False}), "cps") == "CPS  12", "'Show FPS' off hides only FPS")
check(text(make_env(settings={"hs:show_cps": False}), "cps") == "" and text(make_env(settings={"hs:show_cps": False}), "fps") == "FPS 144", "'Show CPS' off hides only CPS")

# 5. where they land on screen. The HUD control (hud_screen.json) is a live_player_renderer; in it a model point (x, y)
#    is drawn at  right + offset_x - size/2 + x*U,  top + offset_y + (32 - y)*U  with U = 0.9375 * size / 16 (measured)
HUDJ = json.load(open(f"{ROOT}/ui/hud_screen.json"))
ctrl = HUDJ["hs_counters"]["controls"][0]["hs_counters_view"]
check(ctrl["renderer"] == "live_player_renderer" and ctrl["anchor_from"] == ctrl["anchor_to"] == "top_right", "HUD control: live player view anchored top right")
check(any(m.get("value") == [{"hs_counters@hud.hs_counters": {}}] for m in HUDJ["hud_content"]["modifications"]),
      "HUD control is added to hud_content (where the game draws live player views)")
SIZE, (OX, OY) = ctrl["size"][1], ctrl["offset"]
U = 0.9375 * SIZE / 16
def scr(x, y, size=SIZE, ox=OX, oy=OY):
    u = 0.9375 * size / 16
    return ox - size / 2 + x * u, oy + (32 - y) * u
def box(line, dx=0.0, dy=0.0, scale=1.0):
    piv = next(b for b in GEO[line]["bones"] if b["name"] == f"hs_{line}")["pivot"]
    cs = [b["cubes"][1] for b in GEO[line]["bones"] if b.get("cubes")]
    xs = [piv[0] + (c["origin"][0] + k * c["size"][0] - piv[0]) * scale + dx for c in cs for k in (0, 1)]
    ys = [piv[1] + (c["origin"][1] + k * c["size"][1] - piv[1]) * scale + dy for c in cs for k in (0, 1)]
    (l, t), (r, b) = scr(min(xs), max(ys)), scr(max(xs), min(ys))
    return l, r, t, b
(fl, fr, ft, fb), (cl, cr, ct, cb) = box("fps"), box("cps")
check(abs(fr + 4) < 0.01 and abs(cr + 4) < 0.01, f"right edges 4 px from the right of the screen ({fr:.2f}, {cr:.2f})")
check(abs(ft - 4) < 0.01 and abs(ct - 14) < 0.01, f"FPS top 4 px from the top, CPS one line (10 px) under it ({ft:.2f}, {ct:.2f})")
check(abs((fb - ft) - 7) < 0.01 and abs((fr - fl) - 41) < 0.01, f"text is 7 px tall and 41 px wide, like vanilla text ({fb - ft:.2f} x {fr - fl:.2f})")
bl, bt = scr(-8, 32); br, bb = scr(8, 0)
check(bl > 0, f"the player model itself lands off screen, right of the edge ({bl:.2f} .. {br:.2f} px past it)")
# other views of the player: the counters land far to the left of the model, past the screen's left edge
for name, size, room in (("inventory preview", 30, 600), ("HUD paper doll (top-left corner)", 15, 100), ("big skin preview", 120, 600)):
    piv = next(b for b in GEO["fps"]["bones"] if b["name"] == "hs_fps")["pivot"]
    x = abs(piv[0]) * 0.9375 * size / 16
    check(x > room, f"{name} ({size} px view): the counters land {x:.0f} px to its left, off screen")

# 6. move / resize, each counter on its own (HUD pixels: left and down)
for line in ("fps", "cps"):
    other = "cps" if line == "fps" else "fps"
    (x0, y0, _), s0 = transform(make_env(), line)
    st = {f"hs:{line}_x": 40, f"hs:{line}_y": 30, f"hs:{line}_size": 150}
    (x1, y1, _), s1 = transform(make_env(settings=st), line)
    (xo, yo, _), so = transform(make_env(settings=st), other)
    check((x0, y0, s0) == (0, 0, 1.0), f"{line}: defaults -> no offset, 100 %")
    l0, r0, t0, b0 = box(line)
    l1, r1, t1, b1 = box(line, x1, y1, s1)
    check(abs((r1 - r0) + 40) < 0.01 and abs((t1 - t0) - 30) < 0.01, f"{line}: move left 40 / down 30 -> {r1 - r0:+.2f}, {t1 - t0:+.2f} px")
    check(abs((b1 - t1) - 1.5 * (b0 - t0)) < 0.01, f"{line}: size 150 % -> 1.5x taller, growing from its top-right corner")
    check((xo, yo, so) == (0, 0, 1.0), f"{line}: moving/resizing it leaves {other} where it is")
for v, want in ((100, 1.0), (50, 0.5), (300, 3.0), (0, 1.0)):
    check(transform(make_env(settings={"hs:fps_size": v}), "fps")[1] == want, f"size {v}% -> scale {want}")
for k in ("hs:fps_x", "hs:fps_y", "hs:cps_x", "hs:cps_y"):
    m = next(x for x in man["settings"] if x.get("name") == k)
    check(m["min"] == 0 and m["max"] >= 200, f"{k}: slider 0 .. {m['max']} px")

# 7. the counters' parent undoes the few whole-model turns of the HUD view (gliding, riding, swimming)
hold = ANIM["animation.hs.hold"]["bones"]["hs_hold"]
check(all("parent" not in b for b in GEO["fps"]["bones"] if b["name"] == "hs_hold"), "hs_hold is a root bone (not moved by body animations)")
check("query.is_gliding" in json.dumps(hold) and "query.is_riding" in json.dumps(hold) and "query.is_swimming" in json.dumps(hold), "hs_hold handles gliding, riding and swimming")
anim_list = [list(a.keys())[0] if isinstance(a, dict) else a for a in ent["scripts"]["animate"]]
check(anim_list.index("hs_hold") < anim_list.index("hs_fps_tf"), "hs_hold runs before the move/resize")

# 8. the arm still swings: the pack's player file sets the swing variable the game's own first-person animations read
#    (1.21.130+: first_person_item_rotation_factor; 1.21.100 - 1.21.120: first_person_rotation_factor)
main_pre = " ".join(ent["scripts"]["pre_animation"])
check("first_person_item_rotation_factor" in main_pre, "main pack sets v.first_person_item_rotation_factor (the 1.21.130+ swing)")
leg = json.load(open(os.path.join(os.path.dirname(__file__), "..", "packs", "HUDSuite_RP_legacy", "entity", "player.entity.json")))
leg_pre = " ".join(leg["minecraft:client_entity"]["description"]["scripts"]["pre_animation"])
check("variable.first_person_rotation_factor" in leg_pre, "legacy pack sets variable.first_person_rotation_factor (the 1.21.100 - 1.21.120 swing)")
done()
