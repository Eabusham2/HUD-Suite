"""Build HUD Suite (resource pack + optional behavior pack).

    python build.py            -> packs/HUDSuite_RP, packs/HUDSuite_BP, packs/HUDSuite_<setting> (one pack per chat /
                                  captions setting), dist/HUDSuite_vX_Y.mcpack/.mcaddon, dist/HUDSuite_vX_Y_layouts.mcaddon

Also writes dist/HUDSuite_vX_Y_legacy.mcaddon for Minecraft 1.21.100 - 1.21.120 (no pack settings there).

Needs Python 3 + Pillow. The vanilla player.entity.json files it patches are read from vanilla/,
downloaded once from Mojang/bedrock-samples (pinned below) if they aren't there yet.
"""
import json, os, re, shutil, sys, urllib.request, uuid, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readout_entity
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, "dist")
BUILD = os.path.join(HERE, "packs")   # generated pack source (committed)
SAMPLES = "https://raw.githubusercontent.com/Mojang/bedrock-samples/{}/resource_pack/entity/player.entity.json"
# The pack replaces the player entity file, so it must match what the game ships. Checked against the files inside
# the game itself (1.26.65: vanilla_1.21.130 layer): since 1.21.130 the game sets variable.first_person_item_rotation_factor,
# which the first-person swing reads. bedrock-samples before v1.26.70.3 still had the old name, and copying that
# stopped the arm from swinging. v1.26.70.3 matches the game and adds a few map/photo lines that older versions ignore.
# 1.21.100 - 1.21.120 (legacy pack) use the old name, which the 1.21.120.4 sample has.
VANILLA_COMMIT = "8f675ac1018d3c170a8cc1027421275c7867ad2b"          # v1.26.70.3
VANILLA_LEGACY_COMMIT = "091dbd3ff9cf3c4205eb3c53ba4a673374b08472"   # v1.21.120.4 (= v1.21.100.6)
# the cached copy is named after its commit, so changing a commit above always downloads the new file
VANILLA = os.path.join(HERE, "vanilla", f"player.entity.{VANILLA_COMMIT[:10]}.json")
VANILLA_LEGACY = os.path.join(HERE, "vanilla", f"player.entity.{VANILLA_LEGACY_COMMIT[:10]}.json")
for path, commit in ((VANILLA, VANILLA_COMMIT), (VANILLA_LEGACY, VANILLA_LEGACY_COMMIT)):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print("downloading", SAMPLES.format(commit))
        urllib.request.urlretrieve(SAMPLES.format(commit), path)
RP, BP, RPL = f"{BUILD}/HUDSuite_RP", f"{BUILD}/HUDSuite_BP", f"{BUILD}/HUDSuite_RP_legacy"
shutil.rmtree(BUILD, ignore_errors=True)
for d in (f"{RP}/ui", f"{RP}/textures/ui", f"{BP}/scripts"):
    os.makedirs(d)

# Fixed UUIDs: future versions update this pack in place instead of piling up copies.
NS = uuid.UUID("6f1c2a52-3b0e-4f4e-9d6a-1d2b3c4d5e6f")
U = lambda n: str(uuid.UUID(bytes=uuid.uuid5(NS, n).bytes, version=4))  # deterministic, v4 format
VER = [3, 6, 0]
VSTR = ".".join(map(str, VER))          # manifest v3 uses SemVer strings
VS = f"v{VER[0]}.{VER[1]}"
TAG = f"v{VER[0]}_{VER[1]}"
MARKER = "hscps:"

# ------------------------------------------------------------------ images
Image.new("RGBA", (16, 16), (255, 255, 255, 255)).save(f"{RP}/textures/ui/hs_box.png")
for p, tag in ((RP, "HUD"), (BP, "CPS")):
    if os.path.exists(os.path.join(HERE, "branding", "pack_icon.png")):  # 128x128 render of branding/icon.svg
        shutil.copyfile(os.path.join(HERE, "branding", "pack_icon.png"), f"{p}/pack_icon.png")
        continue
    ic = Image.new("RGB", (128, 128), (30, 34, 48)); d = ImageDraw.Draw(ic)
    d.rectangle([6, 6, 121, 121], outline=(120, 200, 255), width=4)
    d.text((40, 52), tag, fill=(235, 235, 235)); d.text((40, 68), VS, fill=(160, 200, 255))
    ic.save(f"{p}/pack_icon.png")

# ------------------------------------------------------------------ chat + captions settings (defaults = vanilla)
# The HUD layout files can't read pack settings (only Molang can), but they do read the active subpack's files.
# A pack has one subpack slider, so each chat / captions setting is its own small pack (format 2) whose slider steps
# are subpacks holding only ui/_global_variables.json. Each pack sets only its own variables, and the game merges the
# variables of all active packs, so the sliders work independently (checked in 1.26.65). The game starts a pack on its
# last subpack, so "Game default" is the last step of every slider.
# Positions: right / left = % of the way from the game's spot to the side wall;
#            up / down    = % of the way from the game's height to the top (-) or bottom (+) wall.
T_CHAT = 50          # HUD pixels from the top of the screen to the game's chat (with the paper doll showing)
CAP_TOP = 50         # the game's captions offset from the top (subtitle_offset)
CAP_H = 30           # captions max height, % of the screen (the game's own)
X_STEPS = [0, 25, 50, 75, 100]
Y_STEPS = [-100, -75, -50, -25, 0, 25, 50, 75, 100]
def y_label(v): return "0" if v == 0 else (f"up {-v}" if v < 0 else f"down {v}")
def y_button(v): return "0" if v == 0 else f"{v:+d}"

def pct(v): return 0 if v == 0 else f"{round(v, 3):g}%"
def y_parts(v, top):
    """(pixels from the top, % of the room below, inner anchor end) for an up/down step."""
    if v <= 0:
        return (1 + v / 100) * top, 0, "top"
    return (1 - v / 100) * top, v, "bottom"

# key: (pack name, values, default value, button text, step name, variables for a value)
SLIDERS = {
  "cx": ("Chat right", X_STEPS, 0, lambda v: f"{v}", lambda v: f"{v}%",
         lambda v: {"$g_chat_x_off": [pct(v), 0]}),
  "cy": ("Chat up/down", Y_STEPS, 0, y_button, y_label,
         lambda v: dict(zip(("$g_chat_y_px", "$g_chat_y_off", "$g_chat_box_anchor"),
                            (lambda px, f, e: ([0, px], [0, pct(f)], f"{e}_left"))(*y_parts(v, T_CHAT))))),
  "cw": ("Chat width", [25, 30, 40, 50, 60, 80], 40, lambda v: f"{v}%", lambda v: f"{v}% of the screen", None),
  "ch": ("Chat height", [20, 30, 40, 50, 60, 80], 50, lambda v: f"{v}%", lambda v: f"{v}% of the screen", None),
  "kx": ("Captions left", X_STEPS, 0, lambda v: f"{v}", lambda v: f"{v}%",
         lambda v: {"$g_cap_x_off": [pct(-v), 0]}),
  "ky": ("Captions up/down", Y_STEPS, 0, y_button, y_label,
         lambda v: dict(zip(("$g_cap_y_px", "$g_cap_y_off", "$g_cap_box_anchor"),
                            (lambda px, f, e: ([0, px], [0, pct(f)], f"{e}_right"))(*y_parts(v, CAP_TOP))))),
  "kw": ("Captions width", [20, 25, 30, 40, 50], 30, lambda v: f"{v}%", lambda v: f"{v}% of the screen", None),
}
CHAT_W, CHAT_H, CAP_W = SLIDERS["cw"][1], SLIDERS["ch"][1], SLIDERS["kw"][1]

def slider_vars(key, i):
    """Every variable one step of one slider sets: its layout values, the HUD Editor's starting button, its name."""
    name, vals, _, _, step, fn = SLIDERS[key]
    d = fn(vals[i]) if fn else {f"$g_{key}_off_{j}": j != i for j in range(len(vals))}   # sizes: one-hot "ignored" flags
    d[f"$hs_d_{key}"] = i
    d.update({f"$hs_d_{key}_{j}": j == i for j in range(len(vals))})
    d[f"$hs_n_{key}"] = f"{name}: {step(vals[i])}"
    return d
def default_index(key): return SLIDERS[key][1].index(SLIDERS[key][2])

CONFIG = {"$g_chat_text_custom": False, "$g_chat_text": 1.0,
          "$g_cnt_anchor": "top_right", "$g_cnt_offset": [-6, 44], "$g_cnt_scale": 0.9}
json.dump(CONFIG, open(f"{RP}/ui/_global_variables.json", "w"), indent=1)
# The setting packs' defaults live on the HUD and editor controls as "$var|default", not in HUD Suite's own
# _global_variables.json: in a world, HUD Suite's file would win over the setting packs' (checked in 1.26.65).
SLIDER_DEFAULTS = {}
for k in SLIDERS:
    SLIDER_DEFAULTS.update(slider_vars(k, default_index(k)))
def var_defaults(prefixes):
    return {f"{k}|default": v for k, v in SLIDER_DEFAULTS.items() if k.startswith(prefixes)}

# One pack per slider: (folder, step name, variables)
SLIDER_PACKS = {}
for k, (name, vals, dflt, _, step, _) in SLIDERS.items():
    steps = [(f"s{i}", f"{name}: {step(v)}", slider_vars(k, i)) for i, v in enumerate(vals)]
    steps.append(("default", f"{name}: Game default", slider_vars(k, default_index(k))))
    SLIDER_PACKS[k] = steps

def write_slider_pack(base, key):
    for folder, _, cfg in SLIDER_PACKS[key]:
        os.makedirs(f"{base}/subpacks/{folder}/ui")
        json.dump(cfg, open(f"{base}/subpacks/{folder}/ui/_global_variables.json", "w"), indent=1)

# ------------------------------------------------------------------ manifests (format 3: needed for pack settings)
AUTHORS = {"authors": ["HUD Suite"]}
GEAR_LABEL = {"type": "label", "text": "Chat and captions: each setting is a small pack with its own gear (HUD Suite Chat right, Chat up/down, Chat width, Chat height, Captions left, Captions up/down, Captions width). Pause > HUD Editor previews them all."}
json.dump({"format_version": 3,
  "header": {"name": f"HUD Suite {VS}", "uuid": U("rp-header"), "version": VSTR, "min_engine_version": "1.21.130",
    "description": "FPS + CPS counters on the HUD, chat and captions position and size, Pause > HUD Editor. Gear icon = FPS and CPS settings."},
  "modules": [{"type": "resources", "uuid": U("rp-module"), "version": VSTR}],
  "settings": readout_entity.SETTINGS + [GEAR_LABEL],
  "metadata": AUTHORS},
  open(f"{RP}/manifest.json", "w"), indent=2)
json.dump({"format_version": 3,
  "header": {"name": f"HUD Suite {VS} - CPS", "uuid": U("bp-header"), "version": VSTR, "min_engine_version": "1.26.0",
    "description": "Optional: a second, script-counted CPS line for HUD Suite. Add to the world."},
  "modules": [{"type": "script", "language": "javascript", "uuid": U("bp-script"), "version": VSTR, "entry": "scripts/main.js"}],
  "dependencies": [{"module_name": "@minecraft/server", "version": "2.5.0"},
                   {"uuid": U("rp-header"), "version": VSTR}],
  "metadata": AUTHORS},
  open(f"{BP}/manifest.json", "w"), indent=2)

# ------------------------------------------------------------------ real HUD
def cps_data(name):
    # Keeps the last CPS value after the title expires (pattern from LeGend077/json-ui-examples, MIT).
    return {name: {"type": "panel", "size": [0, 0], "$update_string": MARKER,
        "property_bag": {"#preserved_text": ""},
        "bindings": [
          {"binding_name": "#hud_title_text_string"},
          {"binding_name": "#hud_title_text_string", "binding_name_override": "#preserved_text",
           "binding_condition": "visibility_changed"},
          {"binding_type": "view", "target_property_name": "#visible",
           "source_property_name": "(not (#hud_title_text_string = #preserved_text) and not ((#hud_title_text_string - $update_string) = #hud_title_text_string))"}]}}

def cps_label(name, have_data):
    # Both labels read ONE data control that lives under an always-visible parent (as in the MIT example),
    # so it keeps updating no matter which label is showing.
    from_data = {"binding_type": "view", "source_control_name": "hs_cps_data",
                 "source_property_name": "#preserved_text", "target_property_name": "#pt"}
    has = f"(not ((#pt - '{MARKER}') = #pt))"
    b = [from_data, {"binding_type": "view", "target_property_name": "#visible",
                     "source_property_name": has if have_data else f"(not {has})"}]
    if have_data:
        b.append({"binding_type": "view", "source_property_name": f"(#pt - '{MARKER}')", "target_property_name": "#text"})
    return {name: {"type": "label", "text": "#text" if have_data else "-", "localize": False, "shadow": True,
        "color": [0.6, 0.9, 1], "font_scale_factor": "$g_cnt_scale", "bindings": b}}

# FPS + CPS: a live view of your own player (see readout_entity.py for the layout). It only draws inside
# hud_content (in a panel added to root_panel it draws nothing: checked in game).
COUNTERS = {"type": "custom", "renderer": "live_player_renderer", "size": [readout_entity.CTRL, readout_entity.CTRL], "layer": 30,
            "anchor_from": "top_right", "anchor_to": "top_right", "offset": readout_entity.CTRL_OFFSET}
if os.environ.get("HS_CAL2"):   # calibration: same layout around the middle of the screen
    COUNTERS = {**COUNTERS, "anchor_from": "center", "anchor_to": "center"}

CHAT_LIST = {"stack_panel": {"type": "stack_panel", "anchor_from": "bottom_left", "anchor_to": "bottom_left",
    "factory": {"name": "chat_item_factory", "max_children_size": 50, "control_ids": {"chat_item": "chat_item@hud.chat_grid_item"}}}}
CAP_LIST = {"stack_panel": {"type": "stack_panel", "anchor_from": "$g_cap_box_anchor", "anchor_to": "$g_cap_box_anchor",
    "factory": {"name": "subtitle_item_factory", "max_children_size": 50, "control_ids": {"subtitle_item": "subtitle_item@hud.subtitle_grid_item"}}}}
KEEP_VANILLA = bool(os.environ.get("HS_KEEPV"))   # test builds: leave the game's own chat and captions in place too
DBG_BOX = ([{"hs_dbg_box": {"type": "image", "texture": "textures/ui/hs_box", "color": [1, 0, 1], "alpha": 0.25, "keep_ratio": False,
                            "size": ["100%", "100%"], "layer": -1}}] if os.environ.get("HS_DBG") else [])   # test builds: show the regions

def tl(o, a="top_left"): return {**o, "anchor_from": a, "anchor_to": a}
def chat_tree():
    # width variant (one kept, the others "ignored") = the room left of the chat; the chat's slot sits x % into it.
    # Inside: pushed down by the up/down pixels, then a height variant = the room above the chat, with the chat region
    # y % into it. Every step only sets its own variables, and the % of a parent does the multiplying.
    cols = []
    for i, w in enumerate(CHAT_W):
        rooms = [{f"hs_ch{j}": tl({"type": "panel", "size": ["100%", pct(100 - h)], "ignored": f"$g_ch_off_{j}", "controls": [
                    {"hs_chat_region": tl({"type": "panel", "size": ["100%", pct(h / (100 - h) * 100)], "offset": "$g_chat_y_off", "controls": DBG_BOX + [
                        {"hs_chat_box": {"type": "panel", "size": ["100%", "100%c"], "max_size": ["100%", "100%"], "clips_children": True,
                            "anchor_from": "$g_chat_box_anchor", "anchor_to": "$g_chat_box_anchor", "controls": [CHAT_LIST]}}]})}]})}
                 for j, h in enumerate(CHAT_H)]
        cols.append({f"hs_cw{i}": tl({"type": "panel", "size": [pct(100 - w), "100%"], "ignored": f"$g_cw_off_{i}", "controls": [
            {"hs_chat_slot": tl({"type": "panel", "size": [pct(w / (100 - w) * 100), "100%"], "offset": "$g_chat_x_off", "controls": [
                {"hs_chat_down": tl({"type": "panel", "size": ["100%", "100%"], "offset": "$g_chat_y_px", "controls": rooms})}]})}]})})
    return cols
def cap_tree():
    # Mirror of the chat: the room is right of the captions, so the slot moves left (negative x %).
    cols = []
    for i, w in enumerate(CAP_W):
        box = {"hs_cap_box": {"type": "panel", "size": ["100%", "100%c"], "max_size": ["100%", "100%"], "clips_children": True,
                              "anchor_from": "$g_cap_box_anchor", "anchor_to": "$g_cap_box_anchor", "controls": [CAP_LIST]}}
        region = {"hs_cap_region": tl({"type": "panel", "size": ["100%", pct(CAP_H / (100 - CAP_H) * 100)], "offset": "$g_cap_y_off",
                                       "controls": DBG_BOX + [box]}, "top_right")}
        room = {"hs_cap_room": tl({"type": "panel", "size": ["100%", pct(100 - CAP_H)], "controls": [region]}, "top_right")}
        down = {"hs_cap_down": tl({"type": "panel", "size": ["100%", "100%"], "offset": "$g_cap_y_px", "controls": [room]}, "top_right")}
        slot = {"hs_cap_slot": tl({"type": "panel", "size": [pct(w / (100 - w) * 100), "100%"], "offset": "$g_cap_x_off",
                                   "controls": [down]}, "top_right")}
        cols.append({f"hs_kw{i}": tl({"type": "panel", "size": [pct(100 - w), "100%"], "ignored": f"$g_kw_off_{i}",
                                      "controls": [slot]}, "top_right")})
    return cols

hud = {
  "namespace": "hud",
  # Chat and captions are drawn in two full-screen panels added to root_panel, built from the slider packs' variables.
  # The game's own chat and captions lists are emptied so nothing shows twice. Everything else about them (message
  # look, fade, Chat Settings > Font Size) stays as vanilla or as UI Utils / Deese set it.
  **({"hs_dbg_names": {"type": "stack_panel", "orientation": "vertical", "size": [300, 90], "anchor_from": "bottom_left", "anchor_to": "bottom_left", **var_defaults("$hs_n_"),
        "offset": [4, -40], "layer": 400, "controls": [{f"d{k}": {"type": "label", "text": f"$hs_n_{k}", "localize": False, "color": [1, 1, 0],
        "shadow": True}} for k in SLIDERS]}} if os.environ.get("HS_DBG") else {}),
  "hs_chat_layer": {"type": "panel", "size": ["100%", "100%"], **var_defaults(("$g_chat", "$g_cw", "$g_ch")),
      "bindings": [{"binding_name": "#editor_chat_visible", "binding_name_override": "#visible", "binding_condition": "always"}],
      "controls": chat_tree()},
  "hs_cap_layer": {"type": "panel", "size": ["100%", "100%"], **var_defaults(("$g_cap", "$g_kw")), "controls": cap_tree()},
  **({} if KEEP_VANILLA else {
      "chat_panel": {"controls": []},
      "subtitle_panel": {"controls": []}}),
  # Chat text: the game's own Chat Settings > Font Size drives $chat_font_scale_factor.
  # Only replace it when the user opts in, so that setting keeps working by default.
  "chat_label": {"variables": [{"requires": "$g_chat_text_custom", "$chat_font_scale_factor": "$g_chat_text"}]},
  # Hide the vanilla title only while it carries the CPS marker.
  "hud_title_text": {"bindings": [
      {"binding_name": "#hud_title_text_string"},
      {"binding_type": "view", "source_property_name": f"((#hud_title_text_string - '{MARKER}') = #hud_title_text_string)", "target_property_name": "#visible"}]},
  "root_panel": {"modifications": [{"array_name": "controls", "operation": "insert_back",
      "value": [{"hs_chat_layer@hud.hs_chat_layer": {}}, {"hs_cap_layer@hud.hs_cap_layer": {}}, {"hs_layer@hud.hs_layer": {}}]
               + ([{"hs_dbg_names@hud.hs_dbg_names": {}}] if os.environ.get("HS_DBG") else [])}]},
  # FPS + CPS: a live view of your own player (readout_entity.py) placed so the counters, which hang far below the
  # model's feet, land at the top right of the screen and the body lands off screen.
  "hud_content": {"modifications": [{"array_name": "controls", "operation": "insert_back",
      "value": [{"hs_counters@hud.hs_counters": {}}]}]},
  "hs_counters": {"type": "panel", "size": ["100%", "100%"], "layer": 30, "controls": [{"hs_counters_view": COUNTERS}]},
  "hs_layer": {"type": "panel", "size": ["100%", "100%"], "layer": 100, "controls": [
    cps_data("hs_cps_data"),   # always-visible parent, as in the MIT example

    # optional behavior-pack CPS line: only appears once the script has sent a value
    {"hs_counter": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", "100%cm"],
      "anchor_from": "$g_cnt_anchor", "anchor_to": "$g_cnt_anchor", "offset": "$g_cnt_offset",
      "bindings": [{"binding_type": "view", "source_control_name": "hs_cps_data", "source_property_name": "#preserved_text", "target_property_name": "#pt"},
                   {"binding_type": "view", "source_property_name": f"(not ((#pt - '{MARKER}') = #pt))", "target_property_name": "#visible"}],
      "controls": [
        {"hs_cps_lbl": {"type": "label", "text": "CPS ", "localize": False, "shadow": True, "color": [0.6, 0.9, 1], "font_scale_factor": "$g_cnt_scale"}},
        cps_label("hs_cps_val", True)]}}]}}

# ------------------------------------------------------------------ editor (pause screen)
# Every setting, on four tabs (Chat, Captions, FPS, CPS), as rows of buttons with the same steps as the gear sliders.
# The boxes on screen preview where each thing goes. Nothing on the pause screen can save a value or reach the HUD, so the
# editor is a preview that resets when the menu closes; the gears keep a setting. Chat and captions start at the steps the
# slider packs are on. The pause screen can't read the FPS / CPS gear values, so those rows start at the defaults.
KEEP_SLIDER = 'To keep it: main menu > Settings > Global Resources > "HUD Suite" + the row name > gear.'
CNT_WHERE = "To keep it: main menu > Settings > Global Resources > HUD Suite > gear."
CNT_WHERE_LEGACY = "These game versions use the default FPS and CPS spot and size."
PREVIEW_NOTE = "Preview only: it resets when this menu closes."
TEX = "textures/ui/hs_box"
def vis_tog(n, on=True): return {"binding_type": "view", "source_control_name": n, "source_property_name": "(#toggle_state)" if on else "(not #toggle_state)", "target_property_name": "#visible"}
# keep_ratio: images default to keeping the texture's 1:1 ratio, which would turn every box into a square
def box(c, a=0.45): return {"type": "image", "texture": TEX, "color": c, "alpha": a, "keep_ratio": False}
def lbl(n, t, c=(1, 1, 1), w=None, **kw):
    o = {"type": "label", "text": t, "color": list(c), "localize": False, **kw}
    if w: o["size"] = [w, "default"]
    return {n: o}
def outline(c):
    e = lambda n, a, s: {n: {"type": "image", "texture": TEX, "color": c, "keep_ratio": False, "size": s, "anchor_from": a, "anchor_to": a, "layer": 3}}
    return [e("ot", "top_middle", ["100%", 1]), e("ob", "bottom_middle", ["100%", 1]), e("ol", "left_middle", [1, "100%"]), e("or", "right_middle", [1, "100%"])]
def row(cs, h=14): return {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", h], "controls": cs}
def pnl(name, size, controls=(), binding=None, **kw):
    o = {"type": "panel", "size": size, **kw}
    if controls: o["controls"] = list(controls)
    if binding: o["bindings"] = [binding]
    return {name: o}
def stack(name, orient, controls, size=("100%", "100%"), **kw):
    return {name: {"type": "stack_panel", "orientation": orient, "size": list(size), "controls": controls, **kw}}

# The pause screen has no setting behind a slider, so a slider there can't change its value (checked in game).
# Each setting is a row of radio buttons. Outer control names (cxb3) differ from the view-binding names (cx_3):
# a view binding finds the first control with that name, so the two must not collide.
def button_row(group, label, labels, w, default=None):
    # default None: start where the slider pack is ($hs_d_<group>); a number: start on that button
    sel = f"$hs_d_{group}" if default is None else default
    return {f"r_{group}": row([lbl("l", label, (0.8, 0.8, 0.8), 96),
        {f"{group}_bar": {"type": "stack_panel", "orientation": "horizontal", "size": [w * len(labels), 16], "controls": [
            {f"{group}b{i}@common_toggles.light_text_toggle": {"size": [w, 16], "$button_text": t,
                "$toggle_name": f"hs_{group}", "$radio_toggle_group": True, "$toggle_group_forced_index": i,
                "$toggle_group_default_selected": sel,
                "$toggle_default_state": f"$hs_d_{group}_{i}" if default is None else (i == default),
                "$toggle_view_binding_name": f"{group}_{i}"}} for i, t in enumerate(labels)]}}], 16)}

def preview_box(name, size, color, text, anchor, binding=None):
    o = {**box(color, 0.3), "size": size, "layer": 4, "controls": outline([min(1, c + 0.3) for c in color]) + [
        lbl("t", text, layer=5, anchor_from=anchor, anchor_to=anchor, offset=[3 if "left" in anchor else -3, 2], shadow=True)]}
    if binding: o["bindings"] = [binding]
    return {name: o}

# Previews use the same layout as the HUD, with every step present and only the chosen one visible: a stack panel
# leaves out hidden children (the game's own chat column does the same with its paddings).
def y_spacers(key, top, room_pct):
    # pixels from the top, then % of the room below (only for down steps)
    out = []
    for b, v in enumerate(Y_STEPS):
        px, f, _ = y_parts(v, top)
        out.append(pnl(f"sy{b}", ["100%", px], binding=vis_tog(f"{key}_{b}")))
        if f:
            out.append(pnl(f"sf{b}", ["100%", pct(f / 100 * room_pct)], binding=vis_tog(f"{key}_{b}")))
    return out
def chat_preview():
    cols = []
    for i, w in enumerate(CHAT_W):
        heights = [pnl(f"ph{j}", ["100%", "100%"], [stack("vs", "vertical", y_spacers("cy", T_CHAT, 100 - h) + [
                        preview_box("box", ["100%", pct(h)], [0.3, 0.6, 1], "<Steve> chat", "top_left")])], vis_tog(f"ch_{j}"))
                   for j, h in enumerate(CHAT_H)]
        cols.append(pnl(f"pw{i}", [pct(100 - w), "100%"], [stack("hs", "horizontal",
            [pnl(f"sx{a}", [pct(x), "100%"], binding=vis_tog(f"cx_{a}")) for a, x in enumerate(X_STEPS)] +
            [pnl("col", [pct(w / (100 - w) * 100), "100%"], heights)])], vis_tog(f"cw_{i}"), anchor_from="top_left", anchor_to="top_left"))
    return {"chat_prev": {"type": "panel", "size": ["100%", "100%"], "layer": 70, "controls": cols}}
def cap_preview():
    cols = []
    for i, w in enumerate(CAP_W):
        col = pnl("col", [pct(w / (100 - w) * 100), "100%"], [stack("vs", "vertical", y_spacers("ky", CAP_TOP, 100 - CAP_H) + [
                  preview_box("box", ["100%", pct(CAP_H)], [1, 0.8, 0.3], "Captions", "top_right")])])
        cols.append(pnl(f"pk{i}", [pct(100 - w), "100%"], [stack("hs", "horizontal",
            [pnl(f"sx{a}", [pct(100 - x), "100%"], binding=vis_tog(f"kx_{a}")) for a, x in enumerate(X_STEPS)] + [col])],
            vis_tog(f"kw_{i}"), anchor_from="top_left", anchor_to="top_left"))
    return {"cap_prev": {"type": "panel", "size": ["100%", "100%"], "layer": 70, "controls": cols}}

# FPS / CPS: the same steps as the gear sliders (readout_entity.SETTINGS)
def _rng(name):
    x = next(o for o in readout_entity.SETTINGS if o.get("name") == name)
    return list(range(x["min"], x["max"] + 1, x["step"])), x["default"]
CNT_SIZES, CNT_XS, CNT_YS = _rng("hs:fps_size")[0], _rng("hs:fps_x")[0], _rng("hs:fps_y")[0]
GLYPHS_W, GLYPHS_H = readout_entity.SLOTS * readout_entity.ADV - 1, readout_entity.GH + 1   # one line, font pixels
def counter_preview(line, p, text, color):
    # top-right corner of the line = 4 px from the screen's corner, + the move values; size grows it from that corner
    first = 4 + (10 if line == "cps" else 0)
    sizes = [preview_box(f"z{k}", [round(GLYPHS_W * z / 100), round(GLYPHS_H * z / 100)], color, text, "top_right", vis_tog(f"{p}s_{k}"))
             for k, z in enumerate(CNT_SIZES)]
    xs = [pnl(f"x{j}", [x, 1], binding=vis_tog(f"{p}l_{j}")) for j, x in enumerate(CNT_XS)]
    hrow = {"hs": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", "100%cm"], "anchor_from": "top_right",
                   "anchor_to": "top_right", "controls": sizes + xs + [pnl("mr", [4, 1])]}}
    ys = [pnl(f"y{j}", ["100%", y], binding=vis_tog(f"{p}d_{j}")) for j, y in enumerate(CNT_YS)]
    return {f"{line}_prev": {"type": "panel", "size": ["100%", "100%"], "layer": 72, "bindings": [vis_tog(f"{p}v_1")], "controls": [
        stack("vs", "vertical", [pnl("m", ["100%", first])] + ys + [pnl("rowp", ["100%", 30], [hrow])])]}}

def default_btn(name):
    vals, d = _rng(name)
    return vals.index(d)
def counter_rows(line, p, title):
    return [button_row(f"{p}v", f"Show {title}", ["off", "on"], 40, 1),
            button_row(f"{p}s", f"{title} size", [f"{v}%" for v in CNT_SIZES], 40, default_btn(f"hs:{line}_size")),
            button_row(f"{p}l", f"{title} move left", [str(v) for v in CNT_XS], 34, default_btn(f"hs:{line}_x")),
            button_row(f"{p}d", f"{title} move down", [str(v) for v in CNT_YS], 34, default_btn(f"hs:{line}_y"))]
def slider_row(key, w):
    name, vals, _, button, _, _ = SLIDERS[key]
    return button_row(key, name, [button(v) for v in vals], w)

TABS = [("Chat", [slider_row("cx", 40), slider_row("cy", 34), slider_row("cw", 40), slider_row("ch", 40)], KEEP_SLIDER),
        ("Captions", [slider_row("kx", 40), slider_row("ky", 34), slider_row("kw", 40)], KEEP_SLIDER),
        ("FPS", counter_rows("fps", "f", "FPS"), CNT_WHERE),
        ("CPS", counter_rows("cps", "p", "CPS"), CNT_WHERE)]
tab_area = {"tab_area": {"type": "panel", "size": [420, 4 * 16 + 24], "controls": [
    {f"tab{t}": {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%"], "bindings": [vis_tog(f"tab_{t}")],
                 "controls": rows + [{"g": {"type": "panel", "size": [1, 4 + 16 * (4 - len(rows))]}},
                                     lbl("n1", PREVIEW_NOTE, (0.6, 0.75, 0.9)), lbl("n2", keep, (0.75, 1, 0.75))]}}
    for t, (_, rows, keep) in enumerate(TABS)]}}

panel = {"ctrl": {**box([0.05, 0.05, 0.08], 0.92), "size": ["100%c + 8px", "100%c + 8px"], "anchor_from": "center", "anchor_to": "center",
  "layer": 50, "controls": [
  {"inner": {"type": "stack_panel", "orientation": "vertical", "size": ["100%cm", "100%c"], "anchor_from": "center", "anchor_to": "center", "controls": [
    lbl("title", f"HUD Editor {VS}", (1, 1, 0.6)),
    {"gap0": {"type": "panel", "size": [1, 3]}},
    {"tabs": row([{f"tabb{t}@common_toggles.light_text_toggle": {"size": [70, 16], "$button_text": n, "$toggle_name": "hs_tab",
                   "$radio_toggle_group": True, "$toggle_group_forced_index": t, "$toggle_group_default_selected": 0,
                   "$toggle_default_state": t == 0, "$toggle_view_binding_name": f"tab_{t}"}} for t, (n, _, _) in enumerate(TABS)], 16)},
    {"gap1": {"type": "panel", "size": [1, 4]}},
    tab_area]}}]}}
chat_prev, cap_prev = chat_preview(), cap_preview()
fps_prev = counter_preview("fps", "f", "FPS", [0.4, 0.9, 1])
cps_prev = counter_preview("cps", "p", "CPS", [0.6, 1, 0.6])

HIDE_WHEN_EDITING = {"visible": False} if os.environ.get("HS_SHOT") else {"bindings": [vis_tog("ed_open", False)]}
pause = {"namespace": "pause",
  # merge-only: these vanilla panels have no bindings of their own; hide them while the editor is open
  "pause_screen_main_panels": HIDE_WHEN_EDITING,
  "skin_panel": HIDE_WHEN_EDITING,
  "top_right_panel": HIDE_WHEN_EDITING,
  "pause_screen_content": {"modifications": [{"array_name": "controls", "operation": "insert_back",
      "value": [{"hs_editor_root@pause.hs_editor_root": {}}]}]},
  "hs_editor_root": {"type": "panel", "size": ["100%", "100%"], "layer": 200, **var_defaults("$hs_d_"), "controls": [
    {"open_btn@common_toggles.light_text_toggle": {"size": [76, 24], "anchor_from": "top_left", "anchor_to": "top_left", "offset": [10, 40],
       "layer": 60, "$button_text": "HUD Editor", "$toggle_name": "ed_open", "$toggle_view_binding_name": "ed_open",
       **({"$toggle_default_state": True} if os.environ.get("HS_CAL") else {})}},   # calibration builds open it by default
    {"hs_editor@pause.hs_editor": {}}]},
  "hs_editor": {"type": "panel", "size": ["100%", "100%"], "bindings": [] if (os.environ.get("HS_CAL") or os.environ.get("HS_SHOT")) else [vis_tog("ed_open")], "controls": [
    {"dim": {**box([0, 0, 0], 0.35), "size": ["100%", "100%"]}}, panel, chat_prev, cap_prev, fps_prev, cps_prev]}}

if os.environ.get("HS_DBG"):   # test builds: the main menu lists the step each setting pack is on
    json.dump({"namespace": "start", "start_screen_content": {"modifications": [{"array_name": "controls", "operation": "insert_back", "value": [
        {"hs_dbg": {"type": "stack_panel", "orientation": "vertical", "size": [400, 90], "anchor_from": "top_left", "anchor_to": "top_left",
                    "offset": [4, 4], "layer": 500, "controls": [
            {f"d{k}": {"type": "label", "text": f"$hs_n_{k}", "localize": False, "color": [1, 1, 0], "shadow": True}} for k in SLIDERS]}}]
          + ([{"hs_ed_test@pause.hs_editor": {"layer": 300}}] if os.environ.get("HS_EDTEST") else [])}]}},   # editor on the main menu
        open(f"{RP}/ui/start_screen.json", "w"))
for n, o in (("hud_screen", hud), ("pause_screen", pause)):
    json.dump(o, open(f"{RP}/ui/{n}.json", "w"), indent=None if n == "pause_screen" else 1, separators=(",", ":") if n == "pause_screen" else None)
ENT_STATS = readout_entity.build(RP, VANILLA)
print("readout entity:", ENT_STATS)

# ------------------------------------------------------------------ CPS script
open(f"{BP}/scripts/main.js", "w").write(f"""// HUD Suite {VS} - CPS counter.
// Counts arm swings that start a click (Attack = hits and air clicks) over the last second,
// and hands the number to the resource pack through a hidden title ("{MARKER}<n>").
import {{ world, system, EntitySwingSource }} from "@minecraft/server";

// ---- settings ----
const WINDOW_MS = 1000;
// Add EntitySwingSource.Mine to also count swings while breaking blocks
// (holding the button on a block then counts as repeated clicks).
const COUNTED = new Set([EntitySwingSource.Attack, EntitySwingSource.None]);
const MARKER = "{MARKER}";
// ------------------

const swings = new Map();   // player id -> swing timestamps (ms)
const shown = new Map();    // player id -> last value sent

world.afterEvents.playerSwingStart.subscribe(({{ player, swingSource }}) => {{
  if (!COUNTED.has(swingSource)) return;
  let list = swings.get(player.id);
  if (!list) swings.set(player.id, (list = []));
  list.push(Date.now());
}});

system.runInterval(() => {{
  const now = Date.now();
  for (const player of world.getAllPlayers()) {{
    const list = swings.get(player.id);
    while (list && list.length && now - list[0] > WINDOW_MS) list.shift();
    const cps = list ? list.length : 0;
    if (shown.get(player.id) === cps) continue;   // only send changes: real titles stay untouched while idle
    shown.set(player.id, cps);
    try {{
      player.onScreenDisplay.setTitle(MARKER + cps, {{ fadeInDuration: 0, stayDuration: 10, fadeOutDuration: 0 }});
    }} catch {{ /* player not ready yet */ }}
  }}
}}, 2);

world.afterEvents.playerSpawn.subscribe(({{ player }}) => shown.delete(player.id));   // resend after join/respawn
world.afterEvents.playerLeave.subscribe(({{ playerId }}) => {{ swings.delete(playerId); shown.delete(playerId); }});
""")

# ------------------------------------------------------------------ README
SLIDER_LIST = "\n".join(f"   - HUD Suite {SLIDERS[k][0]}: " + ", ".join(SLIDERS[k][3](v) for v in SLIDERS[k][1])
                        + f" (game's: {SLIDERS[k][3](SLIDERS[k][2])})" for k in SLIDERS)
README_TXT = f"""HUD SUITE {VS}
==============
FILES
 - HUDSuite_{TAG}.mcaddon          = everything: HUD Suite, the 7 chat and captions setting packs
                                     and the optional script CPS line (Minecraft 1.21.130 and newer).
 - HUDSuite_{TAG}.mcpack           = HUD Suite alone.
 - HUDSuite_{TAG}_layouts.mcaddon  = the 7 chat and captions setting packs alone.
 - HUDSuite_{TAG}_legacy.mcaddon   = for Minecraft 1.21.100 - 1.21.120, with the 7 setting packs.
INSTALL
 1. Open the file to import it. Older v3.x is replaced automatically.
 2. Settings > Global Resources: activate HUD Suite and the HUD Suite setting packs you want
    (Chat right, Chat up/down, Chat width, Chat height, Captions left, Captions up/down, Captions width).
    Keep them ABOVE UI Utils / Deese.
 The gear icons only show in Global Resources from the main menu, not inside a world.

SETTINGS (gear icons, saved by the game)
 HUD Suite > gear: FPS and CPS counters.
 - Top right of the screen, FPS above CPS. Part of the HUD: same spot in every camera view.
 - Show, size (50 - 300 %) and move left / down, for each counter.
 - FPS = 1 / frame time, smoothed, updated 4x per second.
 - CPS = your arm swings started in the last second (hits and air clicks). Exact up to about
   5 clicks a second; faster than that the game restarts the swing only partway through, so it stays around 5.
 Each chat and captions setting is its own small pack with one slider (a pack has only one
 slider the HUD can read). The last step of every slider is "Game default".
{SLIDER_LIST}
 Right / left = % of the way from the game's spot to the side wall.
 Up / down = % of the way from the game's height to the top (-) or bottom (+) wall. 0 = the game's height.

HUD EDITOR: Pause (ESC) > "HUD Editor" (top left). Click it again to close.
 Tabs: Chat, Captions, FPS, CPS. Every setting is there, with the same steps as its slider.
 The boxes show where each thing goes. The editor is a preview: it resets when the menu closes.
 To keep a change, set the same step on that setting's gear. Chat and captions rows start at the
 steps the packs are on; FPS and CPS rows start at the defaults.

CHAT TEXT SIZE
 The game's Chat Settings > Font Size works as usual. To force a size, open
 %appdata%\\Minecraft Bedrock\\users\\shared\\games\\com.mojang\\resource_packs\\<HUD Suite folder>\\ui\\_global_variables.json
 and set "$g_chat_text_custom": true and "$g_chat_text": 1.0 (text size). Restart the game.

OPTIONAL SCRIPT CPS LINE (.mcaddon only)
 World > Edit > Behavior Packs: add "HUD Suite {VS} - CPS". It adds a line, "CPS n", counted by the
 game's swing event and sent through a hidden title. Only in worlds where you can add behavior packs.
 Its spot and size: "$g_cnt_anchor", "$g_cnt_offset", "$g_cnt_scale" in the same file.

LEGACY (1.21.100 - 1.21.120)
 Chat and captions work the same way (the setting packs). Those versions have no pack settings,
 so the counters use the default spot and size. To change them, edit
 animations/hs_readout.animation.json in the pack: "position" and "scale" of hs_fps / hs_cps.

CREDITS: title "preserved text" idea from LeGend077/json-ui-examples (MIT).
"""
open(f"{RP}/README.txt", "w").write(README_TXT)



# ------------------------------------------------------------------ validation
def all_text(p): return open(p).read()
for f in os.listdir(f"{RP}/ui"):
    json.load(open(f"{RP}/ui/{f}"))
assert json.load(open(f"{RP}/ui/pause_screen.json")) == json.loads(json.dumps(pause))
pt = json.dumps(pause)   # the file is written compact; the checks below read the default ": " spacing
declared = set(re.findall(r'"\$toggle_view_binding_name": "([^"]+)"', pt))
used = {u for u in re.findall(r'"source_control_name": "([^"]+)"', pt) if not u.startswith("$")} | set(re.findall(r'"\$fill_tog": "([^"]+)"', pt))
assert used <= declared, ("undeclared sources", used - declared)
assert declared - used <= {"ed_open", "fv_0", "pv_0"}, ("unused controls", declared - used)
assert "common.slider" not in pt, "no sliders on the pause screen (they can't change value there)"
outer = set(re.findall(r'"([a-z_0-9]+)@common_toggles', pt))
assert not (outer & declared), ("toggle control names collide with view-binding names", outer & declared)
ht = all_text(f"{RP}/ui/hud_screen.json")
hud_src = set(re.findall(r'"source_control_name": "([^"]+)"', ht))
hud_names = set(re.findall(r'"(hs_cps_[a-z_]+)": \{', ht))
assert hud_src == {"hs_cps_data"} and hud_src <= hud_names, ("hud sources", hud_src, hud_names)
assert "hs_cps_none" not in ht
assert ht.count('"hs_cps_data": {') == 1, "data control must exist exactly once"
# every config variable must be used by the HUD, and every $g_ variable the HUD uses must be in the config
ALL_VARS = {**CONFIG, **SLIDER_DEFAULTS}
for v in ALL_VARS:
    if not v.startswith("$hs_n_"):   # step names: shown by the gear dialog, not the UI
        assert v in (ht if v.startswith("$g_") else pt), ("config var unused", v)
for v in set(re.findall(r'"(\$g_[a-z_0-9]+)"', ht)):
    assert v in ALL_VARS, ("hud var without a value", v)
    assert v in CONFIG or f'"{v}|default"' in ht, ("hud var without a default", v)
assert not set(CONFIG) & set(SLIDER_DEFAULTS), "HUD Suite's own config must not set a setting pack's variable"
# chat_label must not hard-replace the engine's font scale
assert '"font_scale_factor": "$g_chat_text"' not in ht
# editor: the preview boxes draw above the control panel, so a box behind the panel still shows
assert [list(c)[0] for c in pause["hs_editor"]["controls"]] == ["dim", "ctrl", "chat_prev", "cap_prev", "fps_prev", "cps_prev"]
assert pause["hs_editor"]["controls"][2]["chat_prev"]["layer"] > pause["hs_editor"]["controls"][1]["ctrl"]["layer"]
# every layout has its gear slider step label, and every button default exists in the config
for g, (_, vals, *_r) in SLIDERS.items():
    for j in range(len(vals)):
        assert f'"$hs_d_{g}_{j}|default"' in pt and f'"$hs_d_{g}_{j}"' in pt, (g, j)
        assert f'"source_control_name": "{g}_{j}"' in pt, ("every step has a preview", g, j)
imgs = len(re.findall(r'"type": "image"', pt)); kr = len(re.findall(r'"keep_ratio": false', pt))
assert imgs == kr, ("editor images must not keep the texture ratio", imgs, kr)
bad=[t for t in re.findall(r'"text": "([^"]*)"', pt+ht) if t.startswith("$") and not (os.environ.get("HS_DBG") and t.startswith("$hs_n_"))]
assert not bad, ("label text starting with $", bad)
nolocal=len(re.findall(r'"type": "label"', pt+ht)); loc=len(re.findall(r'"localize": false', pt+ht))
assert loc==nolocal, ("labels missing localize:false", nolocal, loc)
def no_var_in_arrays(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, list) and any(isinstance(x, str) and x.startswith("$") for x in v) and k != "controls":
                raise AssertionError(("variable inside array", k, v))
            no_var_in_arrays(v)
    elif isinstance(o, list):
        for v in o: no_var_in_arrays(v)
no_var_in_arrays(hud); no_var_in_arrays(pause)
assert not [k for o in (hud, pause) for k in o if "/" in k], "path keys are not schema-valid"
m3 = json.load(open(f"{RP}/manifest.json"))
assert m3["format_version"] == 3 and m3["metadata"]["authors"] and isinstance(m3["header"]["version"], str)
set_names = [x["name"] for x in m3["settings"] if "name" in x]
ent_txt = open(f"{RP}/entity/player.entity.json").read()
rd_txt = open(f"{RP}/render_controllers/hs_readout.render_controllers.json").read() + open(f"{RP}/animations/hs_readout.animation.json").read()
assert all(f"'{n}'" in rd_txt for n in set_names), "every pack setting must be read by the readout"
assert "pack_setting" not in ent_txt, "entity scripts must not read pack settings (the game rejects it there)"
print("checks OK:", sorted(declared))

# ------------------------------------------------------------------ setting packs (format 2: one subpack slider each)
PACK_DIRS = {k: f"{BUILD}/HUDSuite_{SLIDERS[k][0].replace(' ', '_').replace('/', '_')}" for k in SLIDERS}
for k, base in PACK_DIRS.items():
    name, vals, dflt, *_ = SLIDERS[k]
    os.makedirs(base)
    shutil.copyfile(f"{RP}/pack_icon.png", f"{base}/pack_icon.png")
    write_slider_pack(base, k)
    subs = [{"folder_name": f, "name": n, "memory_tier": 0} for f, n, _ in SLIDER_PACKS[k]]
    json.dump({"format_version": 2,
      "header": {"name": f"HUD Suite {name} {VS}", "uuid": U(f"rp-{k}-header"), "version": list(VER), "min_engine_version": [1, 21, 100],
        "description": f"{name} for HUD Suite. Gear icon = pick the step. Put it above HUD Suite."},
      "modules": [{"type": "resources", "uuid": U(f"rp-{k}-module"), "version": list(VER)}],
      "subpacks": subs,
      "metadata": AUTHORS},
      open(f"{base}/manifest.json", "w"), indent=2)
    m = json.load(open(f"{base}/manifest.json"))
    assert m["format_version"] == 2, "a chosen subpack only applies in a format 2 pack"
    own = set(slider_vars(k, 0))
    for folder, step, cfg in SLIDER_PACKS[k]:
        sub = json.load(open(f"{base}/subpacks/{folder}/ui/_global_variables.json"))
        assert set(sub) == own, (k, folder)   # only its own variables, so the packs don't undo each other
        assert max(len("Resolution: " + step) for step in [step]) <= 66, ("step names must fit the gear dialog", step)
    assert SLIDER_PACKS[k][-1][0] == "default" and SLIDER_PACKS[k][-1][2] == slider_vars(k, default_index(k)), "the game starts on the last step"
    assert all(SLIDER_DEFAULTS[v] == x for v, x in slider_vars(k, default_index(k)).items()), "no pack = the game defaults"
owners = [set(slider_vars(k, 0)) for k in SLIDERS]
assert sum(len(o) for o in owners) == len(set().union(*owners)), "two setting packs set the same variable"
assert set().union(*owners) == set(SLIDER_DEFAULTS)
assert "subpacks" not in json.load(open(f"{RP}/manifest.json")), "a format 3 pack ignores the chosen subpack"
print("setting packs:", {SLIDERS[k][0]: len(SLIDER_PACKS[k]) for k in SLIDERS})

os.makedirs(OUTDIR, exist_ok=True)
def add_tree(z, base, prefix):
    for root, _, files in os.walk(base):
        for fn in sorted(files):
            full = os.path.join(root, fn)
            z.write(full, os.path.join(prefix, os.path.relpath(full, base)) if prefix else os.path.relpath(full, base))
addon = f"{OUTDIR}/HUDSuite_{TAG}.mcaddon"
with zipfile.ZipFile(addon, "w", zipfile.ZIP_DEFLATED) as z:
    add_tree(z, RP, "HUDSuite_RP"); add_tree(z, BP, "HUDSuite_BP")
    for d in PACK_DIRS.values(): add_tree(z, d, os.path.basename(d))
layouts_pack = f"{OUTDIR}/HUDSuite_{TAG}_layouts.mcaddon"
with zipfile.ZipFile(layouts_pack, "w", zipfile.ZIP_DEFLATED) as z:
    for d in PACK_DIRS.values(): add_tree(z, d, os.path.basename(d))
mcpack = f"{OUTDIR}/HUDSuite_{TAG}.mcpack"          # resource pack only: manifest at the zip root
with zipfile.ZipFile(mcpack, "w", zipfile.ZIP_DEFLATED) as z:
    add_tree(z, RP, "")

# ------------------------------------------------------------------ legacy pack: Minecraft 1.21.100 - 1.21.120
# Same UI and counters; those versions have no pack settings (manifest v3), so the counters use the defaults.
# Chat and captions come from the same setting packs.
shutil.copytree(RP, RPL)
for d in ("entity", "models", "render_controllers", "animations", "textures/entity"):
    shutil.rmtree(f"{RPL}/{d}")
lp = f"{RPL}/ui/pause_screen.json"
lpt = open(lp).read()
assert lpt.count(CNT_WHERE) == 2
open(lp, "w").write(lpt.replace(CNT_WHERE, CNT_WHERE_LEGACY))
readout_entity.LEGACY = True
LEGACY_STATS = readout_entity.build(RPL, VANILLA_LEGACY)
readout_entity.LEGACY = False
VARR = list(VER)
json.dump({"format_version": 2,
  "header": {"name": f"HUD Suite {VS} (1.21.100-1.21.120)", "uuid": U("rp-legacy-header"), "version": VARR, "min_engine_version": [1, 21, 100],
    "description": "For Minecraft 1.21.100 - 1.21.120. FPS + CPS counters on the HUD, chat and captions position and size, Pause > HUD Editor."},
  "modules": [{"type": "resources", "uuid": U("rp-legacy-module"), "version": VARR}],
  "metadata": AUTHORS},
  open(f"{RPL}/manifest.json", "w"), indent=2)
lt = open(f"{RPL}/render_controllers/hs_readout.render_controllers.json").read() + open(f"{RPL}/animations/hs_readout.animation.json").read()
assert "pack_setting" not in lt + open(f"{RPL}/entity/player.entity.json").read(), "legacy pack must not read pack settings"
assert "melee_spear" not in json.dumps(json.load(open(f"{RPL}/entity/player.entity.json"))["minecraft:client_entity"]["description"]["animations"])
assert "subpacks" not in json.load(open(f"{RPL}/manifest.json"))
legacy = f"{OUTDIR}/HUDSuite_{TAG}_legacy.mcaddon"
with zipfile.ZipFile(legacy, "w", zipfile.ZIP_DEFLATED) as z:
    add_tree(z, RPL, "HUDSuite_RP_legacy")
    for d in PACK_DIRS.values(): add_tree(z, d, os.path.basename(d))
for f in (addon, mcpack, layouts_pack, legacy):
    print("wrote", f, os.path.getsize(f))
