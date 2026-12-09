HUD SUITE v3.5
==============
FILES
 - HUDSuite_v3_5.mcpack         = the resource pack (Minecraft 1.21.130 and newer).
 - HUDSuite_v3_5.mcaddon        = the same pack + an optional script CPS line (behavior pack, 1.26.0+).
 - HUDSuite_v3_5_legacy.mcpack  = for Minecraft 1.21.100 - 1.21.120.
INSTALL
 1. Open the file to import it. Older v3.x is replaced automatically.
 2. Settings > Global Resources: activate "HUD Suite v3.5" and put it ABOVE UI Utils / Deese.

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
 Open %appdata%\Minecraft Bedrock\users\shared\games\com.mojang\resource_packs\<HUD Suite folder>\ui\_global_variables.json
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
 World > Edit > Behavior Packs: add "HUD Suite v3.5 - CPS". It adds a line, "CPS n", counted by the
 game's swing event and sent through a hidden title.

LEGACY (1.21.100 - 1.21.120)
 Those versions have no pack settings, so the counters use the default spot and size. To change them,
 edit animations/hs_readout.animation.json in the pack: "position" and "scale" of hs_fps / hs_cps.

CREDITS: title "preserved text" idea from LeGend077/json-ui-examples (MIT).
