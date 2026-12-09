<img src="branding/icon.png" alt="HUD Suite icon" width="128" align="right">

# HUD Suite

A Minecraft Bedrock resource pack that lets you resize chat and captions, shows an FPS and CPS counter, and adds a **HUD Editor** button to the pause menu. It works alongside UI Utils and Déesse UI.

**Download:** [latest release](https://github.com/Eabusham2/HUD-Suite/releases/latest)

| File | What it is |
|---|---|
| `HUDSuite_v3_4.mcpack` | Everything in **one resource pack**: chat/captions resize, HUD Editor, FPS + CPS. Minecraft 1.21.130 and newer. |
| `HUDSuite_v3_4.mcaddon` | The same pack plus an optional behavior pack that adds a second, script-counted CPS line (1.26.0 and newer). |
| `HUDSuite_v3_4_legacy.mcpack` | For Minecraft 1.21.100 – 1.21.120 (no gear-menu settings on those versions, see [Legacy](#legacy-121100--121120)). |

![FPS and CPS counters at the top right](docs/screenshots/counters.png)

---

## Features

Each feature below is written the way it was asked for, followed by how the pack does it.

### "A GUI that lets me resize chat diagonally, vertically or horizontally, from the top right, top or right"
Pause → **HUD Editor** shows a fullscreen preview of your chat box. Click a spot on the bar under the box to set its width and on the bar beside it to set its height (5% steps). Change both and the box grows diagonally from its corner.

Bedrock pins the chat at its top-left corner. To resize it without moving it, the right edge sets the width, the bottom edge sets the height, and the bottom-right corner moves when you change both.

### "Make chat not move, only resize"
Chat stays where the game puts it. The pack only changes its maximum width and height (`$g_chat_max`); its position is never touched.

### "Corner resize of the chat box and right side width resize and height, EXACTLY like resizing an image or text box in Google Slides, but only from the right side for width"
The chat preview grows from its top-left corner, like pulling a corner handle in Google Slides. Width is changed from the right side only, and height from the bottom.

### "If there's no drag way, have a slider that's parallel with the edge and the select point lines up"
Bedrock's UI can't report where a drag ended, so each edge has a bar that runs along it. The highlighted step on the bar lines up with the box's edge; click another step and the edge moves there.

### "Captions resize like chat. Captions are bottom right; captions only change width"
The gold box in the editor is the captions preview, anchored bottom-right like in game. Its bar changes **width only** (10% steps) and lines up with the box's left edge (`$g_cap_size`).

### "Make the resize generate a preview, make the preview box fullscreen, outline the chat and captions"
The editor fills the whole screen and hides the pause menu while it's open. Chat (blue) and captions (gold) are drawn at their real screen positions with outlines, and they update as soon as you click a bar.

![HUD Editor](docs/screenshots/editor.png)

### "Add an FPS counter and a CPS counter, top right, FPS above CPS"
- **FPS**: worked out from the game's frame time, smoothed and updated 4 times a second.
- **CPS**: arm swings started in the last second, counting hits and air clicks, up to 20.

Both sit at the top right of the screen, FPS on top and CPS under it. They work with the resource pack alone and need no behavior pack. The `.mcaddon` adds an optional extra CPS line that the game's script engine counts.

### "The counters should be static UI elements, always in that area, in all 3 camera views"
The counters are locked to the camera, so they stay in the same top-right spot when you look around, walk, sprint or swing, and they don't trail behind or float. They show in first person, third person back and third person front (F5), in the same place and at the same size in all three. Only you see them: the paper doll, inventory, pause menu and other players' screens show a normal player.

![The counters in the same spot in first person, third person back and third person front](docs/screenshots/counters-all-views.png)

### "Hand and leg movement should always work"
The pack keeps the game's own arm and leg animations. Older builds copied an outdated vanilla player file, so on new game versions your first-person arm didn't swing when you hit or clicked. The pack is now built from the current vanilla file (and from the matching older file for the legacy pack), so the arm swings, the legs walk and the item in your hand moves the way the game does it.

### "Each counter individually movable and resizable, and editable to be lower"
FPS and CPS are two separate counters. Each has its own **Show**, **size**, **move left / right** and **move down / up** slider in the pack's settings: **Settings → Global Resources → HUD Suite → gear icon**. Moving a slider moves only that counter, the game saves it, and you see the change as soon as you go back in game. Move down / up below 0 puts a counter lower on the screen. Size grows a counter from its top-right corner, so it stays in the corner.

![Gear menu: move and resize FPS and CPS](docs/screenshots/gear-settings.png)

Bedrock never tells a pack where the mouse let go, so the counters move with sliders rather than by dragging them (see [Known limits](#known-limits)).

### "A default button"
**Default** in the editor shows the default layout and the default value of every setting.

### "Scale text size as an option, with a button to toggle scaling the chat text"
- **Chat text:** the editor's text-size buttons preview the size (`$g_chat_text`). The on/off switch is `$g_chat_text_custom` in the config file. `true` makes chat use that size, and `false` (the default) keeps the game's own Chat Settings → Font Size.
- **FPS/CPS text:** the **FPS size** and **CPS size** sliders in the gear menu (50–300, 100 = normal).

### "Put the HUD button on the pause menu, as its own menu like Déesse UI, with the coordinate values shown"
Press **Esc** and the **HUD Editor** button is at the top left. It opens a separate full-screen editor. The panel at the top right shows the exact value of every setting so you can copy it.

### "Save the values in the pack config button when loading in"
The FPS/CPS settings live in the pack's own settings menu. Open **Settings → Global Resources → HUD Suite → gear icon**. The game saves these for you, separately for FPS and for CPS:

- Show
- Size
- Move left / right
- Move down / up

### "Persistence via a JSON file, or dump it into a log and read the log"
Chat size and captions size are saved in `ui/_global_variables.json` inside the pack (see [Saving](#saving)). The game only lets the player model read the gear menu settings, and the menus and HUD layout can't read them, so these sizes have to go in the file. Packs can't write files or logs, so you copy the editor's values into it once.

### "Add a v# to the name"
The pack shows as **HUD Suite v3.4** in Global Resources. New versions keep the same pack ID, so they replace the old one instead of piling up copies.

### "Compatible with UI Utils and Déesse UI, latest GDK version, one resource pack"
- Every UI change is a small merge rather than a whole-file replacement: chat max size, captions size and an opt-in chat text size. That lets it stack with UI Utils and Déesse UI.
- Works on Minecraft 1.21.100 up to the current release (tested on 1.26.65). The main pack needs 1.21.130+ for the gear-menu settings; the legacy pack covers 1.21.100 – 1.21.120. The behavior pack uses `@minecraft/server` 2.5.0. The config path under [Saving](#saving) is the one used by the current Windows (GDK) version.
- Everything except the optional script CPS line is in a single `.mcpack`.

---

## Install

1. Open the `.mcpack` (or `.mcaddon`) to import it.
2. Go to **Settings → Global Resources**, activate **HUD Suite v3.4**, and put it **above** UI Utils / Déesse UI.
3. *(.mcaddon only, optional)* Go to **World → Edit → Behavior Packs** and add **HUD Suite v3.4 - CPS** for the script-counted CPS line.

## Using it

| What | Where |
|---|---|
| Resize chat / captions, preview chat text size, Default | **Esc → HUD Editor** |
| FPS and CPS: show, size, move left/right, move down/up, each on its own (saved automatically) | **Settings → Global Resources → HUD Suite → gear** |
| Keep chat/captions sizes | Config file (below) |

## Saving

Copy the values shown in the editor into:

```
%appdata%\Minecraft Bedrock\users\shared\games\com.mojang\resource_packs\<HUD Suite folder>\ui\_global_variables.json
```

| Key | Meaning | Default |
|---|---|---|
| `$g_chat_max` | chat width, max height | `["100%", "50%"]` |
| `$g_chat_text_custom` | `true` = use `$g_chat_text` instead of the game's font size | `false` |
| `$g_chat_text` | chat text size | `1.0` |
| `$g_cap_size` | captions width | `["30%", "100%"]` |
| `$g_cnt_anchor` / `$g_cnt_offset` / `$g_cnt_scale` | spot and size of the optional script CPS line | `"top_right"` / `[-6, 44]` / `0.9` |

Restart the game (or re-enter the world) to apply. To reset, put the defaults back.

## Legacy (1.21.100 – 1.21.120)

Use `HUDSuite_v3_4_legacy.mcpack`. Chat/captions resize and the HUD Editor are the same, and the counters show at the top right. Those versions have no pack settings (the gear icon), so the counters use the default spot and size. To move or resize them there, edit `animations/hs_readout.animation.json` in the pack: the `position` (x, y) and `scale` numbers of `hs_fps` and `hs_cps`. Captions only exist in the game from 1.26.20, so on older versions the captions box in the editor has nothing to resize.

## Known limits

- **No free drag that saves.** Bedrock's UI never reports where something was dragged, so the counters move with sliders and the chat/captions edges use click bars.
- **Screen shape.** The counters are placed for 16:9 / 16:10 screens. On a 4:3 screen (iPad) use the FPS/CPS **move left** sliders to bring them fully on screen.
- **Packs can't write files.** Nothing in-game can save to the config file, so editor values are copied by hand. The gear menu settings are the one thing the game saves for you.
- **CPS ceiling.** CPS is counted from arm swings, the same signal other CPS/keystroke packs use. If your game ignores a click while the previous swing is still in its first half, very fast clicking reads about 6 CPS.
- **Not a real HUD element.** The game gives the HUD no FPS or CPS value, so the counters are drawn by the player model and pinned to the camera. They show once the game has drawn your player in first person, the inventory or the paper doll (right away in normal play). A pack that also replaces `player.entity.json` will conflict, and whichever pack is higher in the list wins.
- **Chat and captions sizes can't be in the gear menu.** The game only lets the player model read the gear-menu settings. The chat box and captions are HUD layout, which can't read them, so their sizes are set in the HUD Editor and kept in the config file (see [Saving](#saving)).
- **Script CPS line** only runs in worlds where you can add behavior packs, not on servers you don't run.

## Build from source

`packs/` holds the generated pack source; `build.py` generates it and the release files.

```
pip install -r requirements.txt   # Pillow (pinned)
python build.py          # -> packs/HUDSuite_RP, packs/HUDSuite_RP_legacy, packs/HUDSuite_BP, dist/*.mcpack, dist/*.mcaddon
```

`build.py` patches the vanilla `player.entity.json`. It downloads it once from [Mojang/bedrock-samples](https://github.com/Mojang/bedrock-samples) into `vanilla/`: v1.26.70.3 for the main pack (1.21.130 and newer use its first-person swing variable) and v1.21.120.4 for the legacy pack.

| File | Purpose |
|---|---|
| `build.py` | manifests and pack settings, HUD overrides, pause-menu HUD Editor, config defaults, CPS script, checks, packaging |
| `readout_entity.py` | FPS/CPS counters: pixel font, one camera-pinned model per counter (first and third person), render controllers, move/size animations, Molang |
| `tests/` | Molang interpreter + readout tests, CPS script test |
| `.github/workflows/release.yml` | on every push to main: builds from source and tests; publishes a release when the version is new (see [Releasing](#releasing)) |

## Tests

```
python tests/test_readout_settings.py   # where counters draw (all 3 views, only you); FPS/CPS each: show, size, move; arm swing kept
python tests/test_readout_fps_cps.py    # FPS 30-240, CPS 1-20, drop to 0, digit rendering
node   tests/cps_script/test.mjs        # behavior pack CPS script against a mock @minecraft/server
python tests/check_packs_in_sync.py     # after build.py: committed packs/ matches the source
```

## Releasing

Releases are automatic. Every push to `main` that changes the pack runs the **Release** workflow, which builds the `.mcpack`, `.mcaddon` and legacy `.mcpack` from source and runs the tests. If the version in `build.py` hasn't been released yet, it also publishes a release tagged `v<version>` with the files attached and marks it as the latest.

To ship a new version:

1. Set the new version in `build.py` (`VER = [major, minor, patch]`), then run `python build.py`.
2. Commit and push to `main`, `packs/` included.

A push that keeps the same version only builds and tests. A version older than the latest release is refused.

**CurseForge (optional):** add the repo secret `CURSEFORGE_TOKEN` (from CurseForge → API Tokens) and the repo variable `CURSEFORGE_ID` (the project ID). Each new release is then uploaded to CurseForge too: the `.mcpack` as the main file, the `.mcaddon` and legacy `.mcpack` as additional files. The repo variable `CF_GAME_VERSIONS` (comma-separated CurseForge version names) picks the game versions to tag; without it the newest one is used.

You can also run it by hand from **Actions → Release → Run workflow**, with three options:

- **notes**: extra text added to the release notes.
- **overwrite**: if that version is already released, replace its files.
- **dry_run**: build and test only. The files go to the run's artifacts instead of a release.

## License

[MIT](LICENSE).

## Credits

- Title "preserved text" pattern from [LeGend077/json-ui-examples](https://github.com/LeGend077/json-ui-examples) (MIT).
- The idea of drawing a counter with the first-person model was studied in other Bedrock FPS packs. The implementation, font and models here are original.

## Search keywords (ignore)

`hud-suite`, `minecraft`, `minecraft-bedrock`, `resource-pack`, `behavior-pack`, `mcpack`,
`mcaddon`, `hud`, `hud-editor`, `json-ui`, `molang`, `fps-counter`,
`cps-counter`, `chat-resize`, `caption-resize`, `text-scaling`, `pause-menu`, `first-person`, `third-person`, `ui-settings`, `ui-utils`, `deesse-ui`, `global-resources`, `manual-configuration`,
`minecraft-scripting`, `python`, `pillow`, `pixel-font`, `render-controller`, `pack-generator`
