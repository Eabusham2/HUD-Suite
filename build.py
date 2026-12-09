"""Build HUD Suite (resource pack + optional behavior pack).

    python build.py            -> packs/HUDSuite_RP, packs/HUDSuite_BP, dist/HUDSuite_vX_Y.mcpack/.mcaddon

Also writes dist/HUDSuite_vX_Y_legacy.mcpack for Minecraft 1.21.100 - 1.21.120 (no pack settings there).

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
VER = [3, 5, 0]
VSTR = ".".join(map(str, VER))          # manifest v3 uses SemVer strings
VS = f"v{VER[0]}.{VER[1]}"
TAG = f"v{VER[0]}_{VER[1]}"
MARKER = "hscps:"

# ------------------------------------------------------------------ manifests (format 3: needed for pack settings)
AUTHORS = {"authors": ["HUD Suite"]}
json.dump({"format_version": 3,
  "header": {"name": f"HUD Suite {VS}", "uuid": U("rp-header"), "version": VSTR, "min_engine_version": "1.21.130",
    "description": "FPS + CPS counters on the HUD, chat and captions size and position, Pause > HUD Editor. Gear icon = show, size and move FPS and CPS."},
  "modules": [{"type": "resources", "uuid": U("rp-module"), "version": VSTR}],
  "settings": readout_entity.SETTINGS,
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

# ------------------------------------------------------------------ config (defaults = vanilla)
CONFIG = {"$g_chat_max": ["100%", "50%"], "$g_chat_offset": [0, 0], "$g_chat_text_custom": False, "$g_chat_text": 1.0,
          "$g_cap_size": ["30%", "100%"], "$g_cap_offset": [0, 0],
          "$g_cnt_anchor": "top_right", "$g_cnt_offset": [-6, 44], "$g_cnt_scale": 0.9}
if os.environ.get("HS_CAL"):   # calibration build: chat and captions visibly moved
    CONFIG["$g_chat_offset"], CONFIG["$g_cap_offset"] = [80, 40], [-80, 30]
json.dump(CONFIG, open(f"{RP}/ui/_global_variables.json", "w"), indent=1)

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

hud = {
  "namespace": "hud",
  # Merge-only overrides: everything else about chat/captions stays as vanilla or as UI Utils/Deese set it.
  # vanilla size stays; max_size clamps width + height. chat_panel sits in a stack panel, which ignores offsets, so the
  # messages are moved one level down: the same message list as vanilla, inside a panel that carries the offset.
  "chat_panel": {"max_size": "$g_chat_max", "controls": [{"hs_chat_move": {
      "type": "panel", "size": ["100%", "100%c"], "anchor_from": "top_left", "anchor_to": "top_left", "offset": "$g_chat_offset",
      "controls": [{"stack_panel": {"type": "stack_panel", "anchor_from": "bottom_left", "anchor_to": "bottom_left",
          "factory": {"name": "chat_item_factory", "max_children_size": 50, "control_ids": {"chat_item": "chat_item@hud.chat_grid_item"}}}}]}}]},
  # Chat text: the game's own Chat Settings > Font Size drives $chat_font_scale_factor.
  # Only replace it when the user opts in, so that setting keeps working by default.
  "chat_label": {"variables": [{"requires": "$g_chat_text_custom", "$chat_font_scale_factor": "$g_chat_text"}]},
  "subtitle_container_content": {"size": "$g_cap_size"},
  "subtitle_panel": {"offset": "$g_cap_offset"},   # moves captions from where the game puts them (its own top/bottom setting still works)
  # Hide the vanilla title only while it carries the CPS marker.
  "hud_title_text": {"bindings": [
      {"binding_name": "#hud_title_text_string"},
      {"binding_type": "view", "source_property_name": f"((#hud_title_text_string - '{MARKER}') = #hud_title_text_string)", "target_property_name": "#visible"}]},
  "root_panel": {"modifications": [{"array_name": "controls", "operation": "insert_back",
      "value": [{"hs_layer@hud.hs_layer": {}}]}]},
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
def readout(n, values, w=36):
    return {n + "_ro": {"type": "panel", "size": [w, 10], "controls": [
        {f"{n}_r{i}": {"type": "label", "text": v, "localize": False, "color": [0.75, 1, 0.75], "anchor_from": "left_middle", "anchor_to": "left_middle",
                       "bindings": [vis_tog(f"{n}_{i}")]}} for i, v in enumerate(values)]}}
# The pause screen has no setting behind a slider, so a slider there can't change its value (checked in game).
# Each edge bar is a row of radio buttons instead: click the segment where the edge should be.
# Outer control names (cwb3) differ from the view-binding names (cw_3): a view binding finds the first
# control with that name, so the two must not collide.
def seg_bar(group, n, default, horizontal, size, anchor, labels=None):
    item = [f"{100 // n}%", "100%"] if horizontal else ["100%", f"{100 // n}%"]
    return {f"{group}_bar": {"type": "stack_panel", "orientation": "horizontal" if horizontal else "vertical", "size": size,
        "anchor_from": anchor, "anchor_to": anchor, "layer": 20, "controls": [
        {f"{group}b{i}@common_toggles.light_text_toggle": {"size": item, "$button_text": labels[i] if labels else "",
            "$toggle_name": f"hs_{group}", "$radio_toggle_group": True, "$toggle_group_forced_index": i,
            "$toggle_group_default_selected": default, "$toggle_default_state": i == default,
            "$toggle_view_binding_name": f"{group}_{i}"}} for i in range(n)]}}
def row(cs, h=14): return {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", h], "controls": cs}

CW = [f'"{(i + 1) * 5}%"' for i in range(20)];  CW_DEF = 19     # 5..100 %
CH = [f'"{(i + 1) * 5}%"' for i in range(20)];  CH_DEF = 9      # 5..100 %
CAP = [f'"{(10 - i) * 5}%"' for i in range(10)]; CAP_DEF = 4    # 50..5 % (thumb = box's left edge)
TXT_V = [0.8, 1.0, 1.25, 1.5]; TXT_DEF = 1
# chat preview: box grows right/down from top-left; width bar under it, height bar beside it.
# One panel per height step (only the selected one is visible), and in it one fill per width step.
FILL = {"type": "image", "texture": TEX, "keep_ratio": False, "color": "$fill_color", "alpha": 0.45, "size": "$fill_size",
        "anchor_from": "$fill_anchor", "anchor_to": "$fill_anchor",
        "bindings": [{"binding_type": "view", "source_control_name": "$fill_tog", "source_property_name": "(#toggle_state)", "target_property_name": "#visible"}]}
def fill(name, size, tog, color, anchor="top_left"):
    return {f"{name}@pause.hs_fill": {"$fill_size": size, "$fill_tog": tog, "$fill_color": color, "$fill_anchor": anchor}}
chat_box = {"chat_box": {"type": "panel", "size": ["100%", "100%"], "anchor_from": "top_left", "anchor_to": "top_left", "controls": [
    {f"chh{h}": {"type": "panel", "size": ["100%", f"{(h + 1) * 5}%"], "anchor_from": "top_left", "anchor_to": "top_left",
                 "bindings": [vis_tog(f"ch_{h}")], "controls": [fill(f"f{w}", [f"{(w + 1) * 5}%", "100%"], f"cw_{w}", [0.3, 0.6, 1]) for w in range(20)]}}
    for h in range(20)] + [
    {f"ct{i}": {"type": "label", "text": "<Steve> hello", "localize": False, "color": [1, 1, 1], "font_scale_factor": v, "layer": 4,
                "anchor_from": "top_left", "anchor_to": "top_left", "offset": [3, 2], "bindings": [vis_tog(f"tx_{i}")]}}
    for i, v in enumerate(TXT_V)]}}
# Layout: control panel sits top-right from y=20 to ~y=160; chat preview fills the bottom-left below it.
CTRL_TOP, CHAT_H = 20, "100% - 196px"
CHAT_GEO = {"size": ["50%", CHAT_H], "anchor_from": "bottom_left", "anchor_to": "bottom_left", "offset": [8, -8]}
CAP_GEO = {"size": ["40%", 40], "anchor_from": "bottom_right", "anchor_to": "bottom_right", "offset": [-8, -8]}
chat_grp = {"chat_grp": {"type": "panel", **CHAT_GEO, "controls": [
  {"chat_region": {"type": "panel", "size": ["100% - 18px", "100% - 18px"], "anchor_from": "top_left", "anchor_to": "top_left",
                   "controls": [chat_box, {"reg": {"type": "panel", "size": ["100%", "100%"], "controls": outline([0.4, 0.4, 0.4])}}]}},
  seg_bar("cw", 20, CW_DEF, True, ["100% - 18px", 14], "bottom_left"),
  seg_bar("ch", 20, CH_DEF, False, [14, "100% - 18px"], "top_right")]}}

cap_box = {"cap_box": {"type": "panel", "size": ["100%", "100%"], "anchor_from": "right_middle", "anchor_to": "right_middle", "controls": [
  *[fill(f"f{i}", [f"{(10 - i) * 10}%", "100%"], f"cap_{i}", [1, 0.8, 0.3], "right_middle") for i in range(10)],
  {"reg": {"type": "panel", "size": ["100%", "100%"], "controls": outline([0.4, 0.4, 0.4])}},
  lbl("cl", "Captions", layer=4, anchor_from="right_middle", anchor_to="right_middle", offset=[-4, 0])]}}
cap_grp = {"cap_grp": {"type": "panel", **CAP_GEO, "controls": [
  {"cap_region": {"type": "panel", "size": ["100%", 22], "anchor_from": "top_left", "anchor_to": "top_left", "controls": [cap_box]}},
  seg_bar("cap", 10, CAP_DEF, True, ["100%", 14], "bottom_left")]}}

live_view = {"live_view": {"type": "panel", "size": ["100%", "100%"], "layer": 10, "bindings": [vis_tog("ed_def", False)],
                           "controls": [chat_grp, cap_grp]}}
# Default view mirrors the live geometry exactly, with the default sizes baked in.
def_view = {"def_view": {"type": "panel", "size": ["100%", "100%"], "layer": 10, "bindings": [vis_tog("ed_def", True)], "controls": [
  {"dchat_grp": {"type": "panel", **CHAT_GEO, "controls": [
    {"dregion": {"type": "panel", "size": ["100% - 18px", "100% - 18px"], "anchor_from": "top_left", "anchor_to": "top_left", "controls": [
      {"dchat": {**box([0.3, 0.6, 1]), "size": [f"{(CW_DEF + 1) * 5}%", f"{(CH_DEF + 1) * 5}%"], "anchor_from": "top_left", "anchor_to": "top_left",
                 "controls": outline([0.6, 0.85, 1]) + [lbl("dl", "<Steve> hello  (chat 100% x 50%)", layer=4, anchor_from="top_left", anchor_to="top_left", offset=[3, 2])]}},
      {"reg": {"type": "panel", "size": ["100%", "100%"], "controls": outline([0.4, 0.4, 0.4])}}]}}]}},
  {"dcap_grp": {"type": "panel", **CAP_GEO, "controls": [
    {"dcreg": {"type": "panel", "size": ["100%", 22], "anchor_from": "top_left", "anchor_to": "top_left", "controls": [
      {"dcap": {**box([1, 0.8, 0.3]), "size": [f"{(10 - CAP_DEF) * 10}%", "100%"], "anchor_from": "right_middle", "anchor_to": "right_middle",
                "controls": outline([1, 0.9, 0.5]) + [lbl("dl", "Captions 30%", layer=4, anchor_from="right_middle", anchor_to="right_middle", offset=[-4, 0])]}}]}}]}}]}}

# Chat and captions position: one click bar per axis, a readout of the value, and a small map of the screen
# that shows where each one goes. 10 steps of 20 HUD pixels each.
CX = [20 * i for i in range(10)];        CX_DEF = 4 if (os.environ.get("HS_CAL") or os.environ.get("HS_SHOT")) else 0    # chat: right from the game's spot
CY = [20 * i for i in range(10)];        CY_DEF = 0    # chat: down
KX = [-20 * i for i in range(10)];       KX_DEF = 0    # captions: left from the game's spot
KY = [20 * i - 100 for i in range(10)];  KY_DEF = 5    # captions: up (-) / down (+)
MAP_W, MAP_H, MAP_K = 72, 40, 0.15
def pos_marker(name, gx, gy, xs, ys, color, anchor, base, size):
    return {name: {"type": "panel", "size": ["100%", "100%"], "controls": [
        {f"{name}x{i}": {"type": "panel", "size": ["100%", "100%"], "bindings": [vis_tog(f"{gx}_{i}")], "controls": [
            {f"{name}y{j}": {"type": "panel", "size": ["100%", "100%"], "bindings": [vis_tog(f"{gy}_{j}")], "controls": [
                {"m": {**box(color, 0.9), "size": size, "anchor_from": anchor, "anchor_to": anchor,
                       "offset": [base[0] + x * MAP_K, base[1] + y * MAP_K], "layer": 4}}]}}
            for j, y in enumerate(ys)]}}
        for i, x in enumerate(xs)]}}
pos_map = {"pos_map": {**box([0.15, 0.15, 0.2], 0.9), "size": [MAP_W, MAP_H], "controls": outline([0.5, 0.5, 0.5]) + [
    pos_marker("mchat", "cx", "cy", CX, CY, [0.3, 0.6, 1], "top_left", [2, 6], [18, 8]),
    pos_marker("mcap", "kx", "ky", KX, KY, [1, 0.8, 0.3], "top_right", [-2, 8], [14, 6])]}}
def num_row(name, label, group, values, default):
    return {name: row([lbl("l", label, (0.8, 0.8, 0.8), 34), seg_bar(group, len(values), default, True, [100, 12], "top_left")], 12)}
pos_col = {"pcol": {"type": "stack_panel", "orientation": "vertical", "size": ["100%cm", "100%c"], "controls": [
  lbl("h3", "Chat & captions position", (1, 1, 0.6)),
  {"r_co": row([lbl("l", "g_chat_offset [", (0.8, 0.8, 0.8)), readout("cx", [str(v) for v in CX], 18), lbl("c", ", ", (0.8, 0.8, 0.8)),
                readout("cy", [str(v) for v in CY], 18), lbl("e", "]", (0.8, 0.8, 0.8))])},
  num_row("r_cxb", "right", "cx", CX, CX_DEF), num_row("r_cyb", "down", "cy", CY, CY_DEF),
  {"r_ko": row([lbl("l", "g_cap_offset [", (0.8, 0.8, 0.8)), readout("kx", [str(v) for v in KX], 22), lbl("c", ", ", (0.8, 0.8, 0.8)),
                readout("ky", [str(v) for v in KY], 22), lbl("e", "]", (0.8, 0.8, 0.8))])},
  num_row("r_kxb", "left", "kx", KX, KX_DEF), num_row("r_kyb", "up/dn", "ky", KY, KY_DEF),
  {"gap2": {"type": "panel", "size": [1, 3]}},
  pos_map]}}

left_col = {"lcol": {"type": "stack_panel", "orientation": "vertical", "size": ["100%cm", "100%c"], "controls": [
  lbl("h1", "Chat & captions", (1, 1, 0.6)),
  {"r_cm": row([lbl("l", "g_chat_max [", (0.8, 0.8, 0.8)), readout("cw", CW), lbl("c", ", ", (0.8, 0.8, 0.8)), readout("ch", CH), lbl("e", "]", (0.8, 0.8, 0.8))])},
  {"r_cap": row([lbl("l", "g_cap_size [", (0.8, 0.8, 0.8)), readout("cap", CAP), lbl("e", ', "100%"]', (0.8, 0.8, 0.8))])},
  {"r_txl": row([lbl("l", "g_chat_text ", (0.8, 0.8, 0.8)), readout("tx", [str(v) for v in TXT_V])])},
  {"r_tx": row([seg_bar("tx", 4, TXT_DEF, True, [140, 16], "top_left", [str(v) for v in TXT_V])], 16)},
  lbl("hint2", "needs g_chat_text_custom true", (0.6, 0.75, 0.9)),
  lbl("hint", "Click the bars along the boxes", (0.6, 0.75, 0.9))]}}
panel = {"ctrl": {**box([0.05, 0.05, 0.08], 0.92), "size": ["100%c + 8px", "100%c + 8px"], "anchor_from": "top_right", "anchor_to": "top_right",
  "offset": [-4, CTRL_TOP], "layer": 50, "controls": [
  {"inner": {"type": "stack_panel", "orientation": "vertical", "size": ["100%cm", "100%c"], "anchor_from": "center", "anchor_to": "center", "controls": [
    lbl("title", f"HUD Editor {VS}", (1, 1, 0.6)),
    {"cols": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", "100%cm"], "controls": [
        left_col, {"gap": {"type": "panel", "size": [6, 1]}}, pos_col]}},
    lbl("cnt", "FPS & CPS: Settings > Global Resources > HUD Suite > gear", (0.75, 1, 0.75)),
    {"foot": row([{"def@common_toggles.light_text_toggle": {"size": [60, 16], "$button_text": "Default", "$toggle_name": "ed_def", "$toggle_view_binding_name": "ed_def"}},
                  lbl("save", "  To keep: copy the values into the config file (README)", (0.6, 0.75, 0.9))], 16)}]}}]}}

HIDE_WHEN_EDITING = {"visible": False} if os.environ.get("HS_SHOT") else {"bindings": [vis_tog("ed_open", False)]}
pause = {"namespace": "pause",
  # merge-only: these vanilla panels have no bindings of their own; hide them while the editor is open
  "pause_screen_main_panels": HIDE_WHEN_EDITING,
  "skin_panel": HIDE_WHEN_EDITING,
  "top_right_panel": HIDE_WHEN_EDITING,
  "pause_screen_content": {"modifications": [{"array_name": "controls", "operation": "insert_back",
      "value": [{"hs_editor_root@pause.hs_editor_root": {}}]}]},
  "hs_editor_root": {"type": "panel", "size": ["100%", "100%"], "layer": 200, "controls": [
    {"open_btn@common_toggles.light_text_toggle": {"size": [76, 24], "anchor_from": "top_left", "anchor_to": "top_left", "offset": [10, 40],
       "layer": 60, "$button_text": "HUD Editor", "$toggle_name": "ed_open", "$toggle_view_binding_name": "ed_open",
       **({"$toggle_default_state": True} if os.environ.get("HS_CAL") else {})}},   # calibration builds open it by default
    {"hs_editor@pause.hs_editor": {}}]},
  "hs_fill": FILL,
  "hs_editor": {"type": "panel", "size": ["100%", "100%"], "bindings": [] if (os.environ.get("HS_CAL") or os.environ.get("HS_SHOT")) else [vis_tog("ed_open")], "controls": [
    {"dim": {**box([0, 0, 0], 0.35), "size": ["100%", "100%"]}}, live_view, def_view, panel]}}

for n, o in (("hud_screen", hud), ("pause_screen", pause)):
    json.dump(o, open(f"{RP}/ui/{n}.json", "w"), indent=1)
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
README_TXT = f"""HUD SUITE {VS}
==============
FILES
 - HUDSuite_{TAG}.mcpack         = the resource pack (Minecraft 1.21.130 and newer).
 - HUDSuite_{TAG}.mcaddon        = the same pack + an optional script CPS line (behavior pack, 1.26.0+).
 - HUDSuite_{TAG}_legacy.mcpack  = for Minecraft 1.21.100 - 1.21.120.
INSTALL
 1. Open the file to import it. Older v3.x is replaced automatically.
 2. Settings > Global Resources: activate "HUD Suite {VS}" and put it ABOVE UI Utils / Deese.

FPS + CPS COUNTERS
 - Top right of the screen, FPS above CPS. Part of the HUD: same spot in every camera view.
 - FPS = 1 / frame time, smoothed, updated 4x per second.
 - CPS = arm swings started in the last second (hits and air clicks). The game starts a new swing
   at most about 5 times a second, so faster clicking reads about 5.
 - Show, size and move each counter: Settings > Global Resources > HUD Suite > gear icon.
   The game saves these.

HUD EDITOR: Pause (ESC) > "HUD Editor" (top left). Click it again to close.
 - Blue box (chat): click the bar under it = width, the bar beside it = height.
 - Gold box (captions): click the bar under it = width.
 - Position rows: move chat right / down and captions left / up / down. The small map shows where.
 - Chat text buttons = chat text size.
 - Default: shows the default layout and values.
 The panel shows the value of every setting (names without the leading $).

SAVE CHAT / CAPTIONS SETTINGS
 Open %appdata%\\Minecraft Bedrock\\users\\shared\\games\\com.mojang\\resource_packs\\<HUD Suite folder>\\ui\\_global_variables.json
 and set the values the editor shows:
   "$g_chat_max": ["100%", "50%"]    chat width, max height   (default ["100%", "50%"])
   "$g_chat_offset": [0, 0]          chat position: right, down
   "$g_chat_text_custom": false      true = use $g_chat_text  (default false = game setting)
   "$g_chat_text": 1.0               chat text size           (default 1.0)
   "$g_cap_size": ["30%", "100%"]    captions width           (default ["30%", "100%"])
   "$g_cap_offset": [0, 0]           captions position: left (negative), down
   "$g_cnt_anchor" / "$g_cnt_offset" / "$g_cnt_scale"  spot/size of the optional script CPS line
 Restart the game (or re-enter the world). To reset, put the defaults back.

OPTIONAL SCRIPT CPS LINE (.mcaddon only)
 World > Edit > Behavior Packs: add "HUD Suite {VS} - CPS". It adds a line, "CPS n", counted by the
 game's swing event and sent through a hidden title.

LEGACY (1.21.100 - 1.21.120)
 Those versions have no pack settings, so the counters use the default spot and size. To change them,
 edit animations/hs_readout.animation.json in the pack: "position" and "scale" of hs_fps / hs_cps.

CREDITS: title "preserved text" idea from LeGend077/json-ui-examples (MIT).
"""
open(f"{RP}/README.txt", "w").write(README_TXT)



# ------------------------------------------------------------------ validation
def all_text(p): return open(p).read()
for f in os.listdir(f"{RP}/ui"):
    json.load(open(f"{RP}/ui/{f}"))
pt = all_text(f"{RP}/ui/pause_screen.json")
declared = set(re.findall(r'"\$toggle_view_binding_name": "([^"]+)"', pt))
used = {u for u in re.findall(r'"source_control_name": "([^"]+)"', pt) if not u.startswith("$")} | set(re.findall(r'"\$fill_tog": "([^"]+)"', pt))
assert used <= declared, ("undeclared sources", used - declared)
assert declared - used <= {"ed_open", "ed_def"}, ("unused controls", declared - used)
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
for v in CONFIG:
    assert v in ht, ("config var unused", v)
for v in set(re.findall(r'"(\$g_[a-z_]+)"', ht)):
    assert v in CONFIG, ("hud var missing from config", v)
# chat_label must not hard-replace the engine's font scale
assert '"font_scale_factor": "$g_chat_text"' not in ht
# editor layout: control panel must not be centered over the previews
assert '"anchor_from": "top_right"' in json.dumps(pause["hs_editor"]["controls"][3]["ctrl"])
imgs = len(re.findall(r'"type": "image"', pt)); kr = len(re.findall(r'"keep_ratio": false', pt))
assert imgs == kr, ("editor images must not keep the texture ratio", imgs, kr)
bad=[t for t in re.findall(r'"text": "([^"]*)"', pt+ht) if t.startswith("$")]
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
names = [x["name"] for x in m3["settings"] if "name" in x]
ent_txt = open(f"{RP}/entity/player.entity.json").read()
rd_txt = open(f"{RP}/render_controllers/hs_readout.render_controllers.json").read() + open(f"{RP}/animations/hs_readout.animation.json").read()
assert all(f"'{n}'" in rd_txt for n in names), "every pack setting must be read by the readout"
assert "pack_setting" not in ent_txt, "entity scripts must not read pack settings (the game rejects it there)"
print("checks OK:", sorted(declared))

os.makedirs(OUTDIR, exist_ok=True)
def add_tree(z, base, prefix):
    for root, _, files in os.walk(base):
        for fn in sorted(files):
            full = os.path.join(root, fn)
            z.write(full, os.path.join(prefix, os.path.relpath(full, base)) if prefix else os.path.relpath(full, base))
addon = f"{OUTDIR}/HUDSuite_{TAG}.mcaddon"
with zipfile.ZipFile(addon, "w", zipfile.ZIP_DEFLATED) as z:
    add_tree(z, RP, "HUDSuite_RP"); add_tree(z, BP, "HUDSuite_BP")
mcpack = f"{OUTDIR}/HUDSuite_{TAG}.mcpack"          # resource pack only: manifest at the zip root
with zipfile.ZipFile(mcpack, "w", zipfile.ZIP_DEFLATED) as z:
    add_tree(z, RP, "")

# ------------------------------------------------------------------ legacy pack: Minecraft 1.21.100 - 1.21.120
# Same UI and counters; those versions have no pack settings (manifest v3), so the counters use the defaults.
shutil.copytree(RP, RPL)
for d in ("entity", "models", "render_controllers", "animations", "textures/entity"):
    shutil.rmtree(f"{RPL}/{d}")
readout_entity.LEGACY = True
LEGACY_STATS = readout_entity.build(RPL, VANILLA_LEGACY)
readout_entity.LEGACY = False
VARR = list(VER)
json.dump({"format_version": 2,
  "header": {"name": f"HUD Suite {VS} (1.21.100-1.21.120)", "uuid": U("rp-legacy-header"), "version": VARR, "min_engine_version": [1, 21, 100],
    "description": "For Minecraft 1.21.100 - 1.21.120. FPS + CPS counters on the HUD, chat and captions size and position, Pause > HUD Editor."},
  "modules": [{"type": "resources", "uuid": U("rp-legacy-module"), "version": VARR}],
  "metadata": AUTHORS},
  open(f"{RPL}/manifest.json", "w"), indent=2)
lt = open(f"{RPL}/render_controllers/hs_readout.render_controllers.json").read() + open(f"{RPL}/animations/hs_readout.animation.json").read()
assert "pack_setting" not in lt + open(f"{RPL}/entity/player.entity.json").read(), "legacy pack must not read pack settings"
assert "melee_spear" not in json.dumps(json.load(open(f"{RPL}/entity/player.entity.json"))["minecraft:client_entity"]["description"]["animations"])
legacy = f"{OUTDIR}/HUDSuite_{TAG}_legacy.mcpack"
with zipfile.ZipFile(legacy, "w", zipfile.ZIP_DEFLATED) as z:
    add_tree(z, RPL, "")
for f in (addon, mcpack, legacy):
    print("wrote", f, os.path.getsize(f))
