"""Shared loader for the readout tests: reads the SHIPPED pack and runs its Molang through molang_sim."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from molang_sim import Env, P, tokenize, parse_only

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "packs", "HUDSuite_RP")
man = json.load(open(f"{ROOT}/manifest.json"))
ent = json.load(open(f"{ROOT}/entity/player.entity.json"))["minecraft:client_entity"]["description"]
RCS = json.load(open(f"{ROOT}/render_controllers/hs_readout.render_controllers.json"))["render_controllers"]
ANIM = json.load(open(f"{ROOT}/animations/hs_readout.animation.json"))["animations"]
GEO = {line: json.load(open(f"{ROOT}/models/entity/hs_{line}.geo.json"))["minecraft:geometry"][0] for line in ("fps", "cps")}
DEFAULTS = {x["name"]: x["default"] for x in man.get("settings", []) if "name" in x}
ORDER = list("0123456789FPSC")
MINE_INIT = [s for s in ent["scripts"]["initialize"] if "hs_" in s]
MINE_PRE = [s for s in ent["scripts"]["pre_animation"] if "hs_" in s]
CONDS = [list(r.items())[0] for r in ent["render_controllers"]]

ok = True
def check(c, msg):
    global ok
    print(("PASS " if c else "FAIL ") + msg); ok &= bool(c)
def done():
    sys.exit(0 if ok else 1)

def make_env(first_person=1, paper=0, ui=0, settings=None, local=1):
    # local: your own player (has been in first person this session); other players never are
    st = dict(DEFAULTS, **(settings or {}))
    q = {"query.life_time": 0.0, "query.delta_time": 1 / 60, "query.is_in_ui": ui, "query.is_spectator": 0, "query.is_local_player": local, "query.distance_from_camera": 0.4 if local else 6.0,
         "query.get_pack_setting": lambda n: 0.0 if isinstance(st.get(n), bool) else float(st.get(n, 0)),
         "query.is_pack_setting_enabled": lambda n: float(bool(st.get(n, False)))}
    e = Env(q)
    e.vars.update({"variable.is_paperdoll": paper, "variable.is_first_person": first_person,
                   "variable.map_face_icon": 0, "variable.attack_time": 0})
    for s in MINE_INIT: e.run(s)
    if local: e.vars["variable.hs_mine"] = 1   # your player was drawn in first person / the inventory earlier
    for s in MINE_PRE: e.run(s)
    return e

def ev(e, x):
    return x if isinstance(x, (int, float)) else e.ev(P(tokenize(x)).expr())

def shown_rcs(e):
    return [k for k, c in CONDS if ev(e, c)]

def visible(e, line):
    geo = GEO[line]
    vis = {b["name"]: True for b in geo["bones"]}
    for r in RCS[f"controller.render.hs_{line}"]["part_visibility"]:
        (b, c), = r.items()
        for t in (list(vis) if b == "*" else [b]):
            vis[t] = c if isinstance(c, bool) else bool(ev(e, c))
    return [b for b in geo["bones"] if vis[b["name"]] and b.get("cubes")]

def text(e, line, fps=144, cps=12):
    """What the line reads, left to right on screen, with gaps as spaces (+x = screen right)."""
    e.vars["variable.hs_fps"], e.vars["variable.hs_cps"] = fps, cps
    glyphs = sorted((b["cubes"][1]["origin"][0], ORDER[b["cubes"][1]["uv"]["north"]["uv"][0] // 6]) for b in visible(e, line))
    if not glyphs: return ""
    out, x0, step = "", glyphs[0][0], None
    adv = min(b - a for (a, _), (b, _) in zip(glyphs, glyphs[1:])) if len(glyphs) > 1 else 1
    for x, ch in glyphs:
        out += " " * (round((x - x0) / adv) - len(out)) + ch
    return out

def transform(e, line):
    bone = ANIM[f"animation.hs.{line}_tf"]["bones"][f"hs_{line}"]
    return [ev(e, v) for v in bone["position"]], ev(e, bone["scale"])
