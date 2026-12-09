"""HUD Suite: FPS + CPS readout drawn in the first-person view (resource pack only, no behavior pack).

How it works
  * In first person the game draws the local player's own model every frame (that is the hand you see),
    in camera space. Flat text geometry added to that render stays put on screen, so it can sit at the
    top right. Only the first-person render draws it: the world, the HUD paper doll, the inventory,
    pause-menu and main-menu dolls and other players never show it (and keep their normal look).
  * FPS = 1 / query.delta_time (smoothed); CPS = rising edges of variable.attack_time over the last second.
    Both run in the player's pre_animation, which the game runs for the real player every frame.
  * FPS and CPS are two separate models, each with its own position and size from the pack settings.
  * Pack settings are read only in render controllers and animations. In entity scripts the game
    rejects them ("pack settings query functions can only be used within an entity-specific context").
All geometry, font pixels, Molang and render controllers below are original.
"""
import json, os, re
from PIL import Image

FP = "variable.is_first_person"    # draw only in the first-person view
LEGACY = bool(os.environ.get("HS_LEGACY"))   # True: build for 1.21.100-1.21.120 (no pack settings; defaults baked in)

def _default(name):
    return next(x for x in SETTINGS if x.get("name") == name)["default"]

def setting_on(name):
    if LEGACY:
        return "1.0" if _default(name) else "0.0"
    return f"query.is_pack_setting_enabled('{name}')"

def setting_num(name):
    if LEGACY:
        return str(float(_default(name)))
    return f"query.get_pack_setting('{name}')"

# ---------------------------------------------------------------- pack settings (gear on the pack; saved per player)
MOVE = 120          # +/- range of the move sliders, in font pixels at 100 % size
SETTINGS = [
    {"type": "label", "text": "FPS and CPS counters (top right, first-person view). Saved automatically."},
    {"type": "toggle", "text": "Show FPS", "name": "hs:show_fps", "default": True},
    {"type": "slider", "text": "FPS size (100 = normal)", "name": "hs:fps_size", "min": 50, "max": 300, "step": 10, "default": 100},
    {"type": "slider", "text": "FPS move left / right", "name": "hs:fps_x", "min": -MOVE, "max": MOVE, "step": 2, "default": 0},
    {"type": "slider", "text": "FPS move down / up", "name": "hs:fps_y", "min": -MOVE, "max": MOVE, "step": 2, "default": 0},
    {"type": "toggle", "text": "Show CPS", "name": "hs:show_cps", "default": True},
    {"type": "slider", "text": "CPS size (100 = normal)", "name": "hs:cps_size", "min": 50, "max": 300, "step": 10, "default": 100},
    {"type": "slider", "text": "CPS move left / right", "name": "hs:cps_x", "min": -MOVE, "max": MOVE, "step": 2, "default": 0},
    {"type": "slider", "text": "CPS move down / up", "name": "hs:cps_y", "min": -MOVE, "max": MOVE, "step": 2, "default": 0},
    {"type": "label", "text": "Chat and captions size: Pause > HUD Editor."},
]

# ---------------------------------------------------------------- 5x7 pixel font (original)
GLYPHS = {
 "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
 "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
 "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
 "3": [".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."],
 "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
 "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
 "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
 "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
 "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
 "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
 "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
 "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
 "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
 "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
}
ORDER = list("0123456789FPSC")
CELL_W, CELL_H, GW, GH = 6, 8, 5, 7
TEX_W, TEX_H = 128, 16
DIGIT_RGB, LABEL_RGB, SHADOW_RGB = (255, 255, 255), (150, 230, 255), (62, 62, 62)


def font_png(path):
    im = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    px = im.load()
    for col, ch in enumerate(ORDER):
        rgb = LABEL_RGB if ch.isalpha() else DIGIT_RGB
        for y, row in enumerate(GLYPHS[ch]):
            for x, c in enumerate(row):
                if c == "#":
                    px[col * CELL_W + x, y] = (*rgb, 255)               # row 0: glyph
                    px[col * CELL_W + x, CELL_H + y] = (*SHADOW_RGB, 255)  # row 1: shadow
    im.save(path)


# ---------------------------------------------------------------- geometry (camera space of the first-person view)
# Text is a flat model Z units ahead of the eye (+z ahead, +y up); its right edge is X_RIGHT units to the right of
# the centre line. The first-person model itself is not locked to the camera: vanilla turns the "body" bone by the
# look direction (query.target_x/y_rotation) to keep the arms in view. The counters hang off their own bone, CAM,
# turned exactly like vanilla's body (same pivot, same rotation), so they stay fixed on screen when you look around.
ADV = 6                       # glyph advance, font pixels
SLOTS = 7                     # "FPS 144" / "CPS  12": label (0-2), gap (3), number right-aligned (4-6)
PX = 1.25                     # model units per font pixel at 100 %
Z = 250.0                     # distance ahead of the eye
X_DIR = 1                     # +x is screen right in the first-person camera space (checked in game)
X_RIGHT = 280.0               # right edge of both lines: near the right edge on 16:10 / 16:9 screens
TOP = {"fps": 190.0, "cps": 190.0 - 11 * 1.25}   # top edge of each line (CPS one line under FPS)
CAM = "hs_cam"                # camera-locked parent bone of both counters
CAM_PIVOT = [0.0, 24.0, 0.0]  # vanilla humanoid body pivot: where the first-person camera sits in this space
# Third person (F5) has no first-person model, so the counters are placed in front of the real camera instead:
# CAM3 turns with the camera around the eye, and CAM is moved back to where the camera is and shrunk so the text
# sits TP_Z units in front of it at the same on-screen size and place as in first person.
CAM3 = "hs_cam3"              # turns with the camera (yaw)
CAM3P = "hs_cam3p"            # then tilts with it (pitch), about the turned frame's own axis
UNITS = 16 / 0.9375           # model units per block (the player model is drawn at 0.9375 scale)
EYE_BLOCKS = 1.62             # player eye height
EYE_Y = EYE_BLOCKS * UNITS
TP_Z = 8.0                    # third person: text distance in front of the camera, model units
TP_EXTRA = 5.2                # third person: the camera sits this many model units further back than computed (measured in game)
# only YOUR player: query.is_local_player reads 0 for players (measured in game). Your own player is the only one that is
# ever drawn in first person, in the inventory or as the HUD paper doll; hs_mine remembers that.
TP = "!variable.is_first_person && variable.hs_mine && !variable.is_paperdoll && !query.is_in_ui && !variable.map_face_icon"


def glyph_bone(name, ch, slot, line, parent):
    col = ORDER.index(ch)
    # slot 0 is the leftmost glyph; the line ends at X_RIGHT
    left = X_RIGHT - (SLOTS * ADV - 1 - slot * ADV) * PX          # screen-left edge of this glyph
    gw, gh = GW * PX, GH * PX
    if X_DIR == 1:
        x = left
    else:                     # mirrored axis: screen-left edge is the larger x
        x = -(left + gw)
    y = TOP[line] - gh
    sh = PX * X_DIR           # shadow: 1 px screen-right / down, slightly further away
    return {"name": name, "parent": parent, "pivot": [0, 0, 0], "cubes": [
        {"origin": [x + sh, y - PX, Z + 0.2], "size": [gw, gh, 0], "uv": {"north": {"uv": [col * CELL_W, CELL_H], "uv_size": [GW, GH]}}},
        {"origin": [x, y, Z], "size": [gw, gh, 0], "uv": {"north": {"uv": [col * CELL_W, 0], "uv_size": [GW, GH]}}}]}


def line_geometry(line, label, var, maxlen):
    """One counter = one model. Returns (geometry, part_visibility rules)."""
    root = f"hs_{line}"
    right = X_RIGHT * (1 if X_DIR == 1 else -1)
    # pivot at the line's top-right corner: "size" grows the text towards the screen centre
    bones = [{"name": CAM3, "pivot": [0.0, EYE_Y, 0.0]}, {"name": CAM3P, "parent": CAM3, "pivot": [0.0, EYE_Y, 0.0]},
             {"name": CAM, "parent": CAM3P, "pivot": CAM_PIVOT},
             {"name": root, "parent": CAM, "pivot": [right, TOP[line], Z]}]
    show = f"{setting_on('hs:show_' + line)}"
    vis = [{"*": show}]
    for i, ch in enumerate(label):
        bones.append(glyph_bone(f"{root}_l{i}", ch, i, line, root))
    # number right-aligned in slots 4..6: one bone set per digit count
    for n in range(1, maxlen + 1):
        lo, hi = (10 ** (n - 1) if n > 1 else 0), 10 ** n
        size_ok = f"{var} >= {lo} && {var} < {hi}" if n < maxlen else f"{var} >= {lo}"
        for k in range(n):
            place = 10 ** (n - 1 - k)
            slot = SLOTS - n + k
            for dgt in range(10):
                name = f"{root}_n{n}_p{place}_{dgt}"
                bones.append(glyph_bone(name, str(dgt), slot, line, root))
                digit = f"math.mod(math.floor({var} / {place}), 10) == {dgt}" if place > 1 else f"math.mod(math.floor({var}), 10) == {dgt}"
                vis.append({name: f"{show} && {size_ok} && {digit}"})
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.hs_{line}", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 64, "visible_bounds_height": 64, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}
    return geo, vis


# ---------------------------------------------------------------- Molang
N_CLICKS = 20     # ring of click timestamps -> counts up to 20 CPS


def molang():
    init = [
        # Vanilla's player animation controllers read this engine variable; the game leaves it undefined
        # for some UI copies of the player, which floods the content log. Default it once.
        "variable.melee_spear_equipped = variable.melee_spear_equipped ?? 0.0;",
        "variable.hs_fps = 0.0;", "variable.hs_fps_s = 60.0;", "variable.hs_fps_t = 0.0;",
        "variable.hs_prev_at = 0.0;", "variable.hs_cps = 0.0;", "variable.hs_mine = 0.0;"]
    init += [f"variable.hs_c{i} = -10.0;" for i in range(N_CLICKS)]
    pre = [
        # FPS: smoothed 1/frame-time, shown 4x per second
        "variable.hs_mine = variable.hs_mine || variable.is_first_person || variable.is_paperdoll || query.is_in_ui;",
        "variable.hs_dt = math.clamp(query.delta_time, 0.001, 1.0);",
        "variable.hs_fps_s = variable.hs_fps_s + (1.0 / variable.hs_dt - variable.hs_fps_s) * math.min(variable.hs_dt * 4.0, 1.0);",
        "variable.hs_upd = (query.life_time - variable.hs_fps_t) >= 0.25 || query.life_time < variable.hs_fps_t;",
        "variable.hs_fps = variable.hs_upd ? math.clamp(math.round(variable.hs_fps_s), 0, 999) : variable.hs_fps;",
        "variable.hs_fps_t = variable.hs_upd ? query.life_time : variable.hs_fps_t;",
        # CPS: a click = the arm swing starting or restarting (air clicks swing too)
        "variable.hs_click = variable.attack_time > 0 && (variable.hs_prev_at <= 0 || variable.attack_time < variable.hs_prev_at);",
        "variable.hs_prev_at = variable.attack_time;",
    ]
    pre += [f"variable.hs_c{i} = variable.hs_click ? variable.hs_c{i-1} : variable.hs_c{i};" for i in range(N_CLICKS - 1, 0, -1)]
    pre += ["variable.hs_c0 = variable.hs_click ? query.life_time : variable.hs_c0;",
            "variable.hs_cps = " + " + ".join(f"(query.life_time - variable.hs_c{i} < 1.0)" for i in range(N_CLICKS)) + ";"]
    return init, pre


# ---------------------------------------------------------------- strip // comments (vanilla sample files carry some)
def load_jsonc(path):
    t = open(path, encoding="utf-8-sig").read()
    out, i, s = [], 0, False
    while i < len(t):
        c = t[i]
        if s:
            out.append(c)
            if c == "\\":
                out.append(t[i + 1]); i += 2; continue
            if c == '"':
                s = False
        else:
            if c == '"':
                s = True; out.append(c)
            elif t.startswith("//", i):
                while i < len(t) and t[i] != "\n":
                    i += 1
                continue
            else:
                out.append(c)
        i += 1
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", "".join(out)))


def build(rp, vanilla_entity):
    for d in ("entity", "models/entity", "render_controllers", "animations", "textures/entity"):
        os.makedirs(f"{rp}/{d}", exist_ok=True)
    font_png(f"{rp}/textures/entity/hs_font.png")
    rcs, anims, stats = {}, {}, {}
    for line, label, var, maxlen in (("fps", "FPS", "variable.hs_fps", 3), ("cps", "CPS", "variable.hs_cps", 2)):
        g, vis = line_geometry(line, label, var, maxlen)
        json.dump(g, open(f"{rp}/models/entity/hs_{line}.geo.json", "w"), separators=(",", ":"))
        rcs[f"controller.render.hs_{line}"] = {
            "geometry": f"Geometry.hs_{line}", "materials": [{"*": "Material.hs_text"}], "textures": ["Texture.hs_font"],
            "ignore_lighting": True, "filter_lighting": True, "part_visibility": vis}
        size = setting_num(f"hs:{line}_size")
        # move: font pixels -> model units (in this camera space animation X runs the same way as geometry X: checked in game)
        anims[f"animation.hs.{line}_tf"] = {"loop": True, "bones": {f"hs_{line}": {
            "position": [f"{setting_num(f'hs:{line}_x')} * {PX * X_DIR}", f"{setting_num(f'hs:{line}_y')} * {PX}", 0],
            "scale": f"({size} > 0 ? {size} / 100.0 : 1.0)"}}}
        stats[line] = {"bones": len(g["minecraft:geometry"][0]["bones"]), "vis_rules": len(vis)}
    # lock both counters to the camera: the same rotation vanilla's first_person.base_pose gives the body bone
    anims["animation.hs.cam"] = {"loop": True, "bones": {CAM: {
        "rotation": ["query.target_x_rotation", "query.target_y_rotation", 0.0]}}}
    # third person: camera direction relative to the body, and how far the camera is behind (or in front of) the eye.
    yaw = "(math.mod(query.camera_rotation(1) - query.body_y_rotation + 900.0, 360.0) - 180.0)"
    pitch = "query.camera_rotation(0)"
    # camera distance from the feet (query.distance_from_camera read ~0.4 for your own player in game, so use the
    # range query), then solve for the eye-to-camera distance along the view direction
    df = "(query.camera_distance_range_lerp(0.0, 100.0) * 100.0)"
    de = (f"((-{EYE_BLOCKS} * math.sin({pitch}) + math.sqrt(math.max(math.pow({df}, 2.0)"
          f" - math.pow({EYE_BLOCKS} * math.cos({pitch}), 2.0), 0.0))) * {UNITS:.4f} + {TP_EXTRA})")
    anims["animation.hs.cam_tp"] = {"loop": True, "bones": {
        # the first-person frame looks along +z; a third-person player model faces -z, so turn 180 to face the camera's way
        CAM3: {"rotation": [0.0, f"{yaw} + 180.0", 0.0]},
        CAM3P: {"rotation": [pitch, 0.0, 0.0]},
        CAM: {"position": [0.0, EYE_Y - CAM_PIVOT[1], f"-{de}"], "scale": TP_Z / Z}}}
    json.dump({"format_version": "1.8.0", "render_controllers": rcs},
              open(f"{rp}/render_controllers/hs_readout.render_controllers.json", "w"), indent=1)
    json.dump({"format_version": "1.8.0", "animations": anims}, open(f"{rp}/animations/hs_readout.animation.json", "w"), indent=1)

    ent = load_jsonc(vanilla_entity)
    d = ent["minecraft:client_entity"]["description"]
    d["materials"]["hs_text"] = "entity_alphatest"
    d["textures"]["hs_font"] = "textures/entity/hs_font"
    for line in ("fps", "cps"):
        d["geometry"][f"hs_{line}"] = f"geometry.hs_{line}"
        d["animations"][f"hs_{line}_tf"] = f"animation.hs.{line}_tf"
    d["animations"]["hs_cam"] = "animation.hs.cam"
    d["animations"]["hs_cam_tp"] = "animation.hs.cam_tp"
    init, pre = molang()
    d["scripts"]["initialize"] = d["scripts"].get("initialize", []) + init
    d["scripts"]["pre_animation"] = d["scripts"].get("pre_animation", []) + pre
    d["scripts"]["animate"] = d["scripts"].get("animate", []) + [{"hs_cam": FP}, {"hs_cam_tp": TP}, {"hs_fps_tf": f"{FP} || ({TP})"}, {"hs_cps_tf": f"{FP} || ({TP})"}]
    # vanilla render controllers stay exactly as they are; the counters are added for the first-person view only
    d["render_controllers"] = d["render_controllers"] + [{"controller.render.hs_fps": f"{FP} || ({TP})"}, {"controller.render.hs_cps": f"{FP} || ({TP})"}]
    json.dump(ent, open(f"{rp}/entity/player.entity.json", "w"), indent=1)
    return {**stats, "init": len(init), "pre": len(pre)}
