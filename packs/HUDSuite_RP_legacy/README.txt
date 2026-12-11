HUD SUITE v3.7
==============
FILES
 - HUDSuite_v3_7.mcaddon          = everything: HUD Suite, the 8 chat and caption setting packs
                                     and the optional CPS behavior pack (Minecraft 1.21.130 and newer).
 - HUDSuite_v3_7.mcpack           = HUD Suite alone.
 - HUDSuite_v3_7_layouts.mcaddon  = the 8 chat and caption setting packs alone.
 - HUDSuite_v3_7_legacy.mcaddon   = for Minecraft 1.21.100 - 1.21.120, with the 8 setting packs.
INSTALL
 1. Open the file to import it. Older v3.x is replaced automatically.
 2. Settings > Global Resources: activate HUD Suite and the setting packs you want
    (CHAT RIGHT, CHAT UP/DOWN, CHAT WIDTH, CHAT HEIGHT, CAPTION LEFT, CAPTION UP/DOWN, CAPTION WIDTH, CAPTION HEIGHT).
    Keep them ABOVE UI Utils / Deese.
 3. Optional, for CPS past 5-6 a second: World > Edit > Behavior Packs > add "HUD Suite v3.7 - CPS".
 The gear icons only show in Global Resources from the main menu, not inside a world.

SETTINGS (gear icons, saved by the game)
 HUD Suite > gear: FPS and CPS counters.
 - Top right of the screen, FPS above CPS. Part of the HUD: same spot in every camera view.
 - Show, size (50 - 300 %) and move left / down, for each counter.
 - FPS = 1 / frame time, smoothed, updated 4x per second.
 - CPS = your clicks in the last second (hits and air clicks).
   Resource pack alone: counted from your arm swing, exact up to about 5 a second (the game restarts the
   swing only partway through faster than that). With the optional CPS behavior pack in the world, every
   hit on a mob or player and every click on a block counts, so it goes past that.
   Clicks in the air still count by the arm swing.
 Each chat and caption setting is its own small pack with one slider, named for what it does
 (a pack has only one slider the HUD can read). The last step of every slider is "Game default".
   - CHAT RIGHT: 0, 25, 50, 75, 100 (game's: 0)
   - CHAT UP/DOWN: -100, -75, -50, -25, 0, +25, +50, +75, +100 (game's: 0)
   - CHAT WIDTH: 25%, 30%, 40%, 50%, 60%, 80% (game's: 40%)
   - CHAT HEIGHT: 20%, 30%, 40%, 50%, 60%, 80% (game's: 50%)
   - CAPTION LEFT: 0, 25, 50, 75, 100 (game's: 0)
   - CAPTION UP/DOWN: -100, -75, -50, -25, 0, +25, +50, +75, +100 (game's: 0)
   - CAPTION WIDTH: 20%, 25%, 30%, 40%, 50% (game's: 30%)
   - CAPTION HEIGHT: 15%, 20%, 30%, 40%, 50%, 60% (game's: 30%)
 Right / left = % of the way from the game's spot to the side wall.
 Up / down = % of the way from the game's height to the top (-) or bottom (+) wall. 0 = the game's height.

HUD EDITOR: Pause (ESC) > "HUD Editor" (top left). Click it again to close.
 Tabs: Chat, Captions, FPS, CPS. Every setting is there, with the same steps as its slider.
 The boxes show where each thing goes. It is a preview: it resets when the menu closes.
 To keep a change, set the same step on that setting's gear. Chat and caption rows start at the
 steps the packs are on; FPS and CPS rows start at the defaults.

CHAT TEXT SIZE
 The game's Chat Settings > Font Size works as usual. To force a size, open
 %appdata%\Minecraft Bedrock\users\shared\games\com.mojang\resource_packs\<HUD Suite folder>\ui\_global_variables.json
 and set "$g_chat_text_custom": true and "$g_chat_text": 1.0 (text size). Restart the game.

LEGACY (1.21.100 - 1.21.120)
 Chat and captions work the same way (the setting packs). Those versions have no pack settings,
 so the counters use the default spot and size. To change them, edit
 animations/hs_readout.animation.json in the pack: "position" and "scale" of hs_fps / hs_cps.
