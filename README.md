<img src="branding/icon.png" alt="HUD Suite icon" width="128" align="right">

# HUD Suite

A Minecraft Bedrock resource pack that adds FPS and CPS counters to the HUD, lets you move and resize chat and captions, and puts a **HUD Editor** on the pause menu. It works alongside UI Utils and Déesse UI.

**Download:** [latest release](https://github.com/Eabusham2/HUD-Suite/releases/latest)

| File | What it is |
|---|---|
| `HUDSuite_v3_5.mcpack` | The resource pack: counters, chat and captions layout, HUD Editor. Minecraft 1.21.130 and newer. |
| `HUDSuite_v3_5.mcaddon` | The same pack plus an optional behavior pack with a script-counted CPS line (1.26.0 and newer). |
| `HUDSuite_v3_5_legacy.mcpack` | For Minecraft 1.21.100 – 1.21.120. |

![FPS and CPS counters at the top right](docs/screenshots/counters.png)

## Features

### FPS and CPS counters

- **FPS** comes from the game's frame time, smoothed and updated 4 times a second.
- **CPS** counts your arm swings in the last second, hits and air clicks alike. The game starts a new swing at most about 5 times a second, so faster clicking reads about 5.
- Both sit at the top right of the screen, FPS above CPS. They are part of the HUD, so they stay in the same place in first person and both third-person views, and hide with the rest of the HUD (F1).
- Each counter can be turned off, resized and moved on its own: **Settings → Global Resources → HUD Suite → gear icon**. The game saves these settings.

![The counters in first person, third person back and third person front](docs/screenshots/counters-all-views.png)

![Gear menu: show, size and move for each counter](docs/screenshots/gear-settings.png)

### Chat

- Width and height: from 5% to 100% of the normal chat area.
- Position: move the chat right and down from where the game puts it.
- Text size (optional): use your own size instead of the game's Chat Settings → Font Size.

### Captions

- Width: from 5% to 50% of the screen.
- Position: move the captions left and up or down from where the game puts them. The game's own top right / bottom right setting still works.

### HUD Editor

Press **Esc** and click **HUD Editor** (top left). It shows a full-screen preview:

- the chat box (blue) and captions box (gold) at their real size, with a click bar along each edge to set width and height,
- click bars for chat and captions position, with a small map of the screen showing where each one goes,
- buttons to preview chat text size,
- **Default**, which shows the default layout,
- the value of every setting, ready to copy into the config file.

![HUD Editor](docs/screenshots/editor.png)

## Install

1. Open the `.mcpack` (or `.mcaddon`) to import it.
2. Go to **Settings → Global Resources**, activate **HUD Suite**, and put it **above** UI Utils / Déesse UI.
3. *(.mcaddon only, optional)* Go to **World → Edit → Behavior Packs** and add **HUD Suite - CPS** for the script-counted CPS line.

## Saving chat and captions settings

Counter settings are saved by the game. Chat and captions settings live in the pack's config file. Set them in the HUD Editor, then copy the values it shows into:

```
%appdata%\Minecraft Bedrock\users\shared\games\com.mojang\resource_packs\<HUD Suite folder>\ui\_global_variables.json
```

| Key | Meaning | Default |
|---|---|---|
| `$g_chat_max` | chat width, max height | `["100%", "50%"]` |
| `$g_chat_offset` | chat position: right, down | `[0, 0]` |
| `$g_chat_text_custom` | `true` = use `$g_chat_text` instead of the game's font size | `false` |
| `$g_chat_text` | chat text size | `1.0` |
| `$g_cap_size` | captions width | `["30%", "100%"]` |
| `$g_cap_offset` | captions position: left (negative), down | `[0, 0]` |
| `$g_cnt_anchor` / `$g_cnt_offset` / `$g_cnt_scale` | spot and size of the optional script CPS line | `"top_right"` / `[-6, 44]` / `0.9` |

Restart the game (or re-enter the world) to apply. To reset, put the defaults back.

## Minecraft 1.21.100 – 1.21.120

Use `HUDSuite_v3_5_legacy.mcpack`. Everything works the same, except that those versions have no pack settings, so the counters use the default spot and size. To change them there, edit `animations/hs_readout.animation.json` in the pack: the `position` and `scale` of `hs_fps` and `hs_cps`.

## Build from source

`packs/` holds the generated pack source; `build.py` generates it and the release files.

```
pip install -r requirements.txt   # Pillow (pinned)
python build.py          # -> packs/HUDSuite_RP, packs/HUDSuite_RP_legacy, packs/HUDSuite_BP, dist/*.mcpack, dist/*.mcaddon
```

`build.py` patches the vanilla `player.entity.json`, downloaded once from [Mojang/bedrock-samples](https://github.com/Mojang/bedrock-samples) into `vanilla/` (v1.26.70.3 for the main pack, v1.21.120.4 for the legacy pack).

| File | Purpose |
|---|---|
| `build.py` | manifests and pack settings, HUD changes, HUD Editor, config defaults, CPS script, checks, packaging |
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

Every push to `main` builds the packs and runs the tests. When the version in `build.py` (`VER = [major, minor, patch]`) hasn't been released yet, it also publishes a GitHub release tagged `v<version>` with the files attached. To ship a new version, bump `VER`, run `python build.py` and push to `main`.

## License

[MIT](LICENSE).

## Credits

- Title "preserved text" pattern from [LeGend077/json-ui-examples](https://github.com/LeGend077/json-ui-examples) (MIT).
