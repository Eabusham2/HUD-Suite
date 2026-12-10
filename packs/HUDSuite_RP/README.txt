HUD SUITE v3.6
==============
FILES
 - HUDSuite_v3_6.mcaddon          = everything: HUD Suite, the 7 chat and captions setting packs
                                     and the optional script CPS line (Minecraft 1.21.130 and newer).
 - HUDSuite_v3_6.mcpack           = HUD Suite alone.
 - HUDSuite_v3_6_layouts.mcaddon  = the 7 chat and captions setting packs alone.
 - HUDSuite_v3_6_legacy.mcaddon   = for Minecraft 1.21.100 - 1.21.120, with the 7 setting packs.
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
   - HUD Suite Chat right: 0, 25, 50, 75, 100 (game's: 0)
   - HUD Suite Chat up/down: -100, -75, -50, -25, 0, +25, +50, +75, +100 (game's: 0)
   - HUD Suite Chat width: 25%, 30%, 40%, 50%, 60%, 80% (game's: 40%)
   - HUD Suite Chat height: 20%, 30%, 40%, 50%, 60%, 80% (game's: 50%)
   - HUD Suite Captions left: 0, 25, 50, 75, 100 (game's: 0)
   - HUD Suite Captions up/down: -100, -75, -50, -25, 0, +25, +50, +75, +100 (game's: 0)
   - HUD Suite Captions width: 20%, 25%, 30%, 40%, 50% (game's: 30%)
 Right / left = % of the way from the game's spot to the side wall.
 Up / down = % of the way from the game's height to the top (-) or bottom (+) wall. 0 = the game's height.

HUD EDITOR: Pause (ESC) > "HUD Editor" (top left). Click it again to close.
 Tabs: Chat, Captions, FPS, CPS. Every setting is there, with the same steps as its slider.
 The boxes show where each thing goes. The editor is a preview: it resets when the menu closes.
 To keep a change, set the same step on that setting's gear. Chat and captions rows start at the
 steps the packs are on; FPS and CPS rows start at the defaults.

CHAT TEXT SIZE
 The game's Chat Settings > Font Size works as usual. To force a size, open
 %appdata%\Minecraft Bedrock\users\shared\games\com.mojang\resource_packs\<HUD Suite folder>\ui\_global_variables.json
 and set "$g_chat_text_custom": true and "$g_chat_text": 1.0 (text size). Restart the game.

OPTIONAL SCRIPT CPS LINE (.mcaddon only)
 World > Edit > Behavior Packs: add "HUD Suite v3.6 - CPS". It adds a line, "CPS n", counted by the
 game's swing event and sent through a hidden title. Only in worlds where you can add behavior packs.
 Its spot and size: "$g_cnt_anchor", "$g_cnt_offset", "$g_cnt_scale" in the same file.

LEGACY (1.21.100 - 1.21.120)
 Chat and captions work the same way (the setting packs). Those versions have no pack settings,
 so the counters use the default spot and size. To change them, edit
 animations/hs_readout.animation.json in the pack: "position" and "scale" of hs_fps / hs_cps.

CREDITS: title "preserved text" idea from LeGend077/json-ui-examples (MIT).
