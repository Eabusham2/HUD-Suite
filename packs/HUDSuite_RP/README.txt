HUD SUITE v3.4
==============
FILES
 - HUDSuite_v3_4.mcpack         = everything as ONE resource pack (Minecraft 1.21.130 and newer).
 - HUDSuite_v3_4.mcaddon        = the same pack + an optional script CPS line (behavior pack, 1.26.0+).
 - HUDSuite_v3_4_legacy.mcpack  = for Minecraft 1.21.100 - 1.21.120 (see LEGACY below).
INSTALL
 1. Open the file to import it. Older v3.x is replaced automatically; remove v0.x - v2.x.
 2. Settings > Global Resources: activate "HUD Suite v3.4", put it ABOVE UI Utils / Deese.

FPS + CPS COUNTERS (resource pack only, no behavior pack)
 - Two separate counters at the top right of the screen: FPS on top, CPS under it.
 - Shown in the first-person view (the normal view while playing). Third person (F5) hides them.
 - FPS = 1 / frame time, smoothed, updated 4x per second.
 - CPS = arm swings started in the last second (hits AND air clicks), up to 20.
 - MOVE / RESIZE (each counter on its own, saved by the game):
   Settings > Global Resources > HUD Suite > gear icon:
     Show FPS, FPS size %, FPS move left/right, FPS move down/up,
     Show CPS, CPS size %, CPS move left/right, CPS move down/up.
   Move down/up below 0 moves a counter lower on the screen.
 - Conflicts: another pack that replaces the player model (entity/player.entity.json) will
   override this or be overridden by it - whichever is higher in the list wins.

EDITOR: Pause (ESC) > "HUD Editor" (top-left). Click it again to close.
 - Blue box (chat): click the bar under it = width, the bar beside it = height (lower = taller).
   The edge of the box lines up with the segment you click.
   Chat text buttons = text size.
 - Gold box (captions): click the bar under it = width only (the box's left edge lines up with it).
   Captions are in the game from 1.26.20; on older versions this box has nothing to resize.
 - Default: shows the default layout and values.
 The panel (top-right) shows the exact value for every setting (names shown without the leading $).

CHAT TEXT SIZE
 Easiest: the game's own Chat Settings (gear in the chat screen) > Font Size. It saves by itself.
 This pack leaves that setting alone unless you set "$g_chat_text_custom": true below.
CAPTIONS POSITION
 The game has its own setting for it (Settings > captions position: top right / bottom right).

SAVE CHAT / CAPTIONS SIZES (settings live in a config file, like other resource-pack clients)
 Open %appdata%\Minecraft Bedrock\users\shared\games\com.mojang\resource_packs\<HUD Suite folder>\ui\_global_variables.json
 and set the values the editor shows:
   "$g_chat_max": ["100%", "50%"]    chat width, max height   (default ["100%", "50%"])
   "$g_chat_text_custom": false      true = use $g_chat_text  (default false = game setting)
   "$g_chat_text": 1.0               chat text size           (default 1.0)
   "$g_cap_size": ["30%", "100%"]    captions width           (default ["30%", "100%"])
   "$g_cnt_anchor" / "$g_cnt_offset" / "$g_cnt_scale"  spot/size of the optional script CPS line
 Restart the game (or re-enter the world). To reset, put the defaults back.

OPTIONAL SCRIPT CPS LINE (.mcaddon only)
 World > Edit > Behavior Packs: add "HUD Suite v3.4 - CPS". It adds a third line, "CPS n", counted
 by the game's swing event, sent through a hidden title (real titles still show; clicking during
 one can cut it short). Only appears once the script is running. Servers you don't run won't run it.

LEGACY (1.21.100 - 1.21.120)
 Those versions have no pack settings (gear icon), so the counters use the default spot and size.
 To move/resize them there, edit animations/hs_readout.animation.json in the pack:
 the numbers in "position" (x, y) and "scale" of hs_fps / hs_cps.

WHAT SAVES WHERE
 - Gear icon (pack settings): FPS and CPS show/size/move. The game saves these.
 - Config file: chat size, captions size, optional chat text override.
WHAT NO PACK CAN DO
 - Write files from inside the game (players are still asking Mojang for writable pack configs).
 - Free drag that stays: the game never reports where something was dragged.
COMPAT: UI changes are merge-only (chat max size, captions size, opt-in chat text); stacks with
 UI Utils / Deese.
CREDITS: title "preserved text" idea from LeGend077/json-ui-examples (MIT). Implementation, font
 and models are original.
