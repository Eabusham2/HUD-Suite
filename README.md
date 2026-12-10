<img src="branding/icon.png" alt="HUD Suite icon" width="128" align="right">

# HUD Suite

A Minecraft Bedrock resource pack that adds FPS and CPS counters to the HUD, lets you move and resize chat and captions, and puts a **HUD Editor** on the pause menu. It works alongside UI Utils and Déesse UI.

**Download:** [latest release](https://github.com/Eabusham2/HUD-Suite/releases/latest)

| File | What it is |
|---|---|
| `HUDSuite_v3_6.mcaddon` | Everything: **HUD Suite**, the 7 chat and captions setting packs and the optional CPS behavior pack. Minecraft 1.21.130 and newer. |
| `HUDSuite_v3_6.mcpack` | HUD Suite alone: FPS and CPS counters, HUD Editor. |
| `HUDSuite_v3_6_layouts.mcaddon` | The 7 chat and captions setting packs alone. |
| `HUDSuite_v3_6_legacy.mcaddon` | For Minecraft 1.21.100 – 1.21.120, with the 7 setting packs. |

![FPS and CPS counters at the top right](docs/screenshots/counters.png)

## Features

### FPS and CPS counters

- **FPS** comes from the game's frame time, smoothed and updated 4 times a second.
- **CPS** counts your arm swings in the last second, hits and air clicks alike. Up to about 5 clicks a second it matches your clicks exactly; faster than that the game only restarts the arm swing partway through, so the count stays around 5.
- Both sit at the top right of the screen, FPS above CPS. They are part of the HUD, so they stay in the same place in first person and both third-person views, and hide with the rest of the HUD (F1).
- Each counter can be turned off, resized and moved on its own: **Settings → Global Resources → HUD Suite → gear icon**. The game saves these settings.

![The counters in first person, third person back and third person front](docs/screenshots/counters-all-views.png)

![Gear menu: show, size and move for each counter](docs/screenshots/gear-settings.png)

### Chat and captions

Each chat and captions setting has its own slider: **Settings → Global Resources → *the setting's pack* → gear icon**. The game saves every slider.

| Pack | Steps |
|---|---|
| HUD Suite Chat right | 0, 25, 50, 75, 100 (% of the way from its spot to the right wall) |
| HUD Suite Chat up/down | up 100, 75, 50, 25, 0, down 25, 50, 75, 100 (% of the way to the top or bottom wall) |
| HUD Suite Chat width | 25, 30, 40, 50, 60, 80 (% of the screen; the game's is 40) |
| HUD Suite Chat height | 20, 30, 40, 50, 60, 80 (% of the screen; the game's is 50) |
| HUD Suite Captions left | 0, 25, 50, 75, 100 (% of the way from their spot to the left wall) |
| HUD Suite Captions up/down | up 100, 75, 50, 25, 0, down 25, 50, 75, 100 |
| HUD Suite Captions width | 20, 25, 30, 40, 50 (% of the screen; the game's is 30) |

Up/down 0 is the game's own height. The last step of every slider is **Game default**. A chat moved down sits at the bottom of its area, so new lines appear just above where it ends.

Each setting is a separate small pack because a resource pack's gear menu can't move HUD elements: chat and captions only read the pack's chosen slider step, and a pack has one such slider. The `.mcaddon` imports all of them at once; activate the ones you want.

The chat text size follows the game's **Chat Settings → Font Size**.

![Chat moved right and down, captions moved left and down](docs/screenshots/chat-captions.png)

### HUD Editor

Press **Esc** and click **HUD Editor** (top left). It has every setting on four tabs (**Chat**, **Captions**, **FPS**, **CPS**), as rows of buttons with the same steps as the sliders, and draws where each thing goes: the chat box (blue), the captions box (gold) and the two counters.

The editor is a preview and resets when the menu closes. To keep a change, set the same step on that setting's gear icon. The chat and captions rows start at the steps the setting packs are on; the FPS and CPS rows start at the defaults.

![HUD Editor](docs/screenshots/editor.png)

## Install

1. Open the `.mcaddon` to import it (or the files you want).
2. Go to **Settings → Global Resources** and activate **HUD Suite** and the HUD Suite setting packs you want. Keep them above UI Utils / Déesse UI.
3. *(optional)* Go to **World → Edit → Behavior Packs** and add **HUD Suite - CPS** for the script-counted CPS line. It only runs in worlds where you can add behavior packs.

The gear icons only appear in **Global Resources** from the main menu, not inside a world.

## Config file

```
%appdata%\Minecraft Bedrock\users\shared\games\com.mojang\resource_packs\<HUD Suite folder>\ui\_global_variables.json
```

| Key | Meaning | Default |
|---|---|---|
| `$g_chat_text_custom` | `true` = use `$g_chat_text` instead of the game's font size | `false` |
| `$g_chat_text` | chat text size | `1.0` |
| `$g_cnt_anchor` / `$g_cnt_offset` / `$g_cnt_scale` | spot and size of the optional script CPS line | `"top_right"` / `[-6, 44]` / `0.9` |

Restart the game (or re-enter the world) to apply.

## Minecraft 1.21.100 – 1.21.120

Use `HUDSuite_v3_6_legacy.mcaddon`. Chat and captions use the same setting packs. Those versions have no pack settings, so the counters use the default spot and size. To change them there, edit `animations/hs_readout.animation.json` in the pack: the `position` and `scale` of `hs_fps` and `hs_cps`.

## Build from source

`packs/` holds the generated pack source; `build.py` generates it and the release files.

```
pip install -r requirements.txt   # Pillow (pinned)
python build.py          # -> packs/HUDSuite_RP, packs/HUDSuite_<setting> (7 setting packs), packs/HUDSuite_RP_legacy, packs/HUDSuite_BP, dist/*
```

```
```

`build.py` patches the vanilla `player.entity.json`, downloaded once from [Mojang/bedrock-samples](https://github.com/Mojang/bedrock-samples) into `vanilla/` (v1.26.70.3 for the main pack, v1.21.120.4 for the legacy pack).

| File | Purpose |
|---|---|
| `build.py` | manifests and pack settings, HUD changes, HUD Editor, config defaults, chat and captions setting packs (subpacks), CPS script, checks, packaging |
| `readout_entity.py` | FPS/CPS counters: pixel font, models, render controllers, move/size animations, Molang |
| `tests/` | Molang interpreter and counter tests, CPS script test |
| `.github/workflows/release.yml` | builds, tests and publishes releases |

## Tests

```
python tests/test_readout_settings.py   # where the counters draw; show, size and move for each
python tests/test_readout_fps_cps.py    # FPS 30-240, CPS 1-20, drop to 0, digit rendering
node   tests/cps_script/test.mjs        # behavior pack CPS script against a mock @minecraft/server
python tests/check_packs_in_sync.py     # after build.py: committed packs/ matches the source
```

## Releasing

Releases are automatic. Every push to `main` that changes the pack runs the **Release** workflow, which builds the packs from source and runs the tests. If the version in `build.py` hasn't been released yet, it also publishes a release tagged `v<version>` with the files attached and marks it as the latest.

To ship a new version:

1. Set the new version in `build.py` (`VER = [major, minor, patch]`), then run `python build.py`.
2. Commit and push to `main`, `packs/` included.

A push that keeps the same version only builds and tests. A version older than the latest release is refused.

You can also run it by hand from **Actions → Release → Run workflow**, with three options:

- **notes**: extra text added to the release notes.
- **overwrite**: if that version is already released, replace its files.
- **dry_run**: build and test only. The files go to the run's artifacts instead of a release.

## License

[MIT](LICENSE).

## Credits

- Title "preserved text" pattern from [LeGend077/json-ui-examples](https://github.com/LeGend077/json-ui-examples) (MIT).
- The paper-doll FPS/CPS technique was studied in Modules+ and OpenQuasar. The implementation, font and models here are original.

## Search keywords (ignore)

`hud-suite`, `minecraft`, `minecraft-bedrock`, `resource-pack`, `behavior-pack`, `mcpack`,
`mcaddon`, `hud`, `hud-editor`, `json-ui`, `molang`, `fps-counter`,
`cps-counter`, `chat-resize`, `chat-position`, `caption-resize`, `caption-position`, `text-scaling`, `pause-menu`,
`pack-settings`, `subpacks`, `layouts`, `first-person`, `third-person`, `ui-settings`, `ui-utils`, `deesse-ui`, `global-resources`,
`manual-configuration`, `minecraft-scripting`, `python`, `pillow`, `pixel-font`, `render-controller`, `pack-generator`
