"""HUD Suite: FPS + CPS counters on the HUD (resource pack only, no behavior pack).

How it works
  * ui/hud_screen.json (see build.py) adds a live_player_renderer control to the HUD: a flat, screen-space view of
    your own player that the game draws every frame. The counters are extra bones of the player model, placed far
    below the feet so the body lands off screen and the text lands where the HUD control puts it. They are part of
    the HUD, so they stay in one spot in every camera view and never follow the camera.
  * They only draw in that renderer (query.is_in_ui and not the paper doll). The world, the HUD paper doll and other
    players never show them. The inventory preview uses the same renderer, but there the text is far off screen.
  * FPS = 1 / frame time (smoothed); CPS = arm swings started in the last second (hits and air clicks).
  * FPS and CPS are two separate models, each with its own position and size from the pack settings.
  * Pack settings are read only in render controllers and animations. In entity scripts the game
    rejects them ("pack settings query functions can only be used within an entity-specific context").
All geometry, font pixels, Molang and render controllers below are original.
"""
import json, os, re
from PIL import Image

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
MOVE_X, MOVE_Y = 420, 240   # how far the move sliders reach, in HUD pixels (at 100 % size)
# Slider steps match the HUD Editor's buttons, so every value can be previewed there and set here.
SETTINGS = [
    {"type": "label", "text": "FPS and CPS counters (top right of the screen)."},
    {"type": "toggle", "text": "Show FPS", "name": "hs:show_fps", "default": True},
    {"type": "slider", "text": "FPS size (100 = normal)", "name": "hs:fps_size", "min": 50, "max": 300, "step": 50, "default": 100},
    {"type": "slider", "text": "FPS move left", "name": "hs:fps_x", "min": 0, "max": MOVE_X, "step": 60, "default": 0},
    {"type": "slider", "text": "FPS move down", "name": "hs:fps_y", "min": 0, "max": MOVE_Y, "step": 40, "default": 0},
    {"type": "toggle", "text": "Show CPS", "name": "hs:show_cps", "default": True},
    {"type": "slider", "text": "CPS size (100 = normal)", "name": "hs:cps_size", "min": 50, "max": 300, "step": 50, "default": 100},
    {"type": "slider", "text": "CPS move left", "name": "hs:cps_x", "min": 0, "max": MOVE_X, "step": 60, "default": 0},
    {"type": "slider", "text": "CPS move down", "name": "hs:cps_y", "min": 0, "max": MOVE_Y, "step": 40, "default": 0},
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


# ---------------------------------------------------------------- geometry (drawn by a HUD renderer, see build.py)
# The HUD screen (ui/hud_screen.json) has a live_player_renderer control: a flat, screen-space view of your own player.
# In it the model is drawn at U HUD pixels per model unit, centred across the control, with the top of the 32-unit
# model at the control's top edge (measured in game). The control is tiny (CTRL HUD pixels) and sits just past the
# right edge of the screen, so the body is a speck off screen. The counters are extra bones placed far to the left
# of the body, which puts them at the top right of the screen. In any other view of the player (inventory, paper
# doll, menus) the same bones land far off screen. Nothing here follows the camera, so it can't wobble or trail.
CTRL = 1.0                    # HUD control size, HUD pixels
U = 0.9375 * CTRL / 16        # HUD pixels per model unit in that renderer (measured: 0.9375 = the player's model scale)
PX = 1.0 / U                  # model units per font pixel: 1 font pixel = 1 HUD pixel, like vanilla text
CTRL_OFFSET = [40.0, 0.0]     # control offset from the screen's top-right corner, HUD pixels (40 = off screen)
MARGIN = [4.0, 4.0]           # gap between the counters and the screen's top-right corner, HUD pixels
X_DIR = 1                     # +x is screen right in that renderer (checked in game)
# screen x of model x = right + CTRL_OFFSET[0] - CTRL/2 + x*U;  screen y of model y = top + CTRL_OFFSET[1] + (32 - y)*U
XR = -(CTRL_OFFSET[0] - CTRL / 2 + MARGIN[0]) / U   # right edge of both lines, model units
YT = 32.0 - (MARGIN[1] - CTRL_OFFSET[1]) / U        # top edge of the FPS line, model units
ADV = 6                       # glyph advance, font pixels
SLOTS = 7                     # "FPS 144" / "CPS  12": label (0-2), gap (3), number right-aligned (4-6)
TOP = {"fps": 0.0, "cps": -10.0 * PX}          # top edge of each line relative to YT (CPS one line under FPS)
Z = 0.0
HUD = "query.is_in_ui"        # any UI view of the player; only the HUD control puts the counters on screen


def glyph_bone(name, ch, slot, line, parent):
    col = ORDER.index(ch)
    # slot 0 is the leftmost glyph
    left = XR - (SLOTS * ADV - 1 - slot * ADV) * PX              # screen-left edge of this glyph (line ends at XR)
    gw, gh = GW * PX, GH * PX
    if X_DIR == 1:
        x = left
    else:                     # mirrored axis: screen-left edge is the larger x
        x = -(left + gw)
    y = YT + TOP[line] - gh
    sh = PX * X_DIR           # shadow: 1 px screen-right / down, slightly further away
    return {"name": name, "parent": parent, "pivot": [0, 0, 0], "cubes": [
        {"origin": [x + sh, y - PX, Z + 0.1], "size": [gw, gh, 0], "uv": {"north": {"uv": [col * CELL_W, CELL_H], "uv_size": [GW, GH]}}},
        {"origin": [x, y, Z], "size": [gw, gh, 0], "uv": {"north": {"uv": [col * CELL_W, 0], "uv_size": [GW, GH]}}}]}


def line_geometry(line, label, var, maxlen):
    """One counter = one model. Returns (geometry, part_visibility rules)."""
    root = f"hs_{line}"
    # pivot at the line's top-right corner: "size" grows the text towards the screen centre
    bones = [{"name": HOLD, "pivot": [0.0, 0.0, 0.0]},
             {"name": root, "parent": HOLD, "pivot": [XR, YT + TOP[line], Z]}]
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
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}
    return geo, vis


# ---------------------------------------------------------------- Molang
N_CLICKS = 20     # ring of click timestamps -> counts up to 20 CPS
EXT_MAX = 40      # the optional behavior pack sends its count as animation.hs.ext_cps_<0..EXT_MAX>
HOLD = "hs_hold"  # parent of both counters: undoes the few whole-model turns the HUD renderer applies


def molang():
    init = [
        # Vanilla's player animation controllers read this engine variable; the game leaves it undefined
        # for some UI copies of the player, which floods the content log. Default it once.
        "variable.melee_spear_equipped = variable.melee_spear_equipped ?? 0.0;",
        "variable.hs_fps = 0.0;", "variable.hs_fps_s = 60.0;", "variable.hs_fps_t = 0.0;",
        "variable.hs_prev_at = 0.0;", "variable.hs_cps = 0.0;", "variable.hs_cps_sw = 0.0;", "variable.hs_ext = 0.0;"]
    init += [f"variable.hs_c{i} = -10.0;" for i in range(N_CLICKS)]
    pre = [
        # The game keeps one set of these variables for your player, but draws your player in several places
        # (in the world: first-person arm or body; in the UI: the HUD copy that shows the counters, paper dolls).
        # Each place sees its own clock and swing value, so each counter reads from one kind of draw only.
        "variable.hs_w = !query.is_in_ui;",
        # FPS: smoothed 1 / frame time, shown 4x per second, from the world draws (one per frame, whatever UI copies
        # are on screen). A frame time over 0.25 s (a pause) or under 2 ms (a second draw in the same frame) is skipped.
        "variable.hs_dt = query.delta_time;",
        "variable.hs_fk = variable.hs_w && variable.hs_dt >= 0.002 && variable.hs_dt <= 0.25;",
        "variable.hs_fps_s = variable.hs_fk ? variable.hs_fps_s + (1.0 / variable.hs_dt - variable.hs_fps_s) * math.min(variable.hs_dt * 4.0, 1.0) : variable.hs_fps_s;",
        "variable.hs_fps_t = variable.hs_fk ? variable.hs_fps_t + variable.hs_dt : variable.hs_fps_t;",
        "variable.hs_upd = variable.hs_fps_t >= 0.25;",
        "variable.hs_fps = variable.hs_upd ? math.clamp(math.round(variable.hs_fps_s), 0, 999) : variable.hs_fps;",
        "variable.hs_fps_t = variable.hs_upd ? 0.0 : variable.hs_fps_t;",
        # CPS: a click = your arm swing starting or restarting (air clicks swing too), read from the world draws.
        "variable.hs_click = variable.hs_w && variable.attack_time > 0 && (variable.hs_prev_at <= 0 || variable.attack_time < variable.hs_prev_at);",
        "variable.hs_prev_at = variable.hs_w ? variable.attack_time : variable.hs_prev_at;",
    ]
    pre += [f"variable.hs_c{i} = variable.hs_click ? variable.hs_c{i-1} : variable.hs_c{i};" for i in range(N_CLICKS - 1, 0, -1)]
    pre += ["variable.hs_c0 = variable.hs_click ? query.life_time : variable.hs_c0;",
            # counted on the same (world) clock the clicks were stamped with; the UI draws just show the result
            "variable.hs_cps_sw = variable.hs_w ? " + " + ".join(f"(query.life_time - variable.hs_c{i} < 1.0)" for i in range(N_CLICKS)) + " : variable.hs_cps_sw;",
            # with the optional behavior pack, its count (every hit and block click) is used when it is higher
            "variable.hs_cps = math.max(variable.hs_cps_sw, variable.hs_ext);"]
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
        # move: HUD pixels -> model units; left and down
        anims[f"animation.hs.{line}_tf"] = {"loop": True, "bones": {f"hs_{line}": {
            "position": [f"-{setting_num(f'hs:{line}_x')} * {PX * X_DIR}", f"-{setting_num(f'hs:{line}_y')} * {PX}", 0],
            "scale": f"({size} > 0 ? {size} / 100.0 : 1.0)"}}}
        stats[line] = {"bones": len(g["minecraft:geometry"][0]["bones"]), "vis_rules": len(vis)}
    # The HUD renderer shows the player standing and facing you, but turns the whole model while gliding or riding
    # and lowers it while swimming. Undo that for the counters so they stay put.
    anims["animation.hs.hold"] = {"loop": True, "bones": {HOLD: {
        "position": [0.0, "query.is_swimming ? -11.0 : 0.0", 0.0],
        "rotation": ["query.is_gliding ? -query.body_x_rotation - 90.0 : 0.0",
                     "(query.is_gliding ? -query.body_y_rotation : 0.0) + (query.is_riding ? query.target_y_rotation : 0.0)", 0.0]}}}
    # set by the optional behavior pack (Entity.playAnimation): each one sets the count it was sent
    for n in range(EXT_MAX + 1):
        anims[f"animation.hs.ext_cps_{n}"] = {"animation_length": 0.05, "timeline": {"0.0": f"variable.hs_ext = {n}.0;"}}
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
    d["animations"]["hs_hold"] = "animation.hs.hold"
    init, pre = molang()
    d["scripts"]["initialize"] = d["scripts"].get("initialize", []) + init
    d["scripts"]["pre_animation"] = d["scripts"].get("pre_animation", []) + pre
    d["scripts"]["animate"] = d["scripts"].get("animate", []) + [{"hs_hold": HUD}, {"hs_fps_tf": HUD}, {"hs_cps_tf": HUD}]
    # vanilla render controllers stay exactly as they are; the counters are added for the HUD renderer only
    d["render_controllers"] = d["render_controllers"] + [{"controller.render.hs_fps": HUD}, {"controller.render.hs_cps": HUD}]
    json.dump(ent, open(f"{rp}/entity/player.entity.json", "w"), indent=1)
    return {**stats, "init": len(init), "pre": len(pre)}
