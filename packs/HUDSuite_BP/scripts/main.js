// HUD Suite v3.7 - CPS counter.
// Counts your clicks over the last second and shows them on the HUD Suite CPS counter.
// A click = a hit on a mob or player, a click on a block, or an arm swing in the air.
// Events in the same game tick are counted once (a hit also swings the arm).
import { world, system, EntitySwingSource } from "@minecraft/server";

const WINDOW_TICKS = 20;   // 1 second
const MAX = 40;
const DEBUG = false;
const COUNTED = new Set([EntitySwingSource.Attack, EntitySwingSource.None]);
const ANIM = "animation.hs.ext_cps_";
const CONTROLLER = "controller.animation.hs_ext_cps";

const state = new Map();   // player id -> { sw, hit, ring: [[tick, clicks]], shown, swT, hitT }
const st = (p) => {
  let s = state.get(p.id);
  if (!s) state.set(p.id, (s = { sw: 0, hit: 0, ring: [], shown: -1, swT: 0, hitT: 0 }));
  return s;
};
const isPlayer = (e) => e && e.typeId === "minecraft:player";

world.afterEvents.playerSwingStart.subscribe(({ player, swingSource }) => {
  if (COUNTED.has(swingSource)) { st(player).sw++; st(player).swT++; }
});
world.afterEvents.entityHitEntity.subscribe(({ damagingEntity }) => {
  if (isPlayer(damagingEntity)) { st(damagingEntity).hit++; st(damagingEntity).hitT++; }
});
world.afterEvents.entityHitBlock.subscribe(({ damagingEntity }) => {
  if (isPlayer(damagingEntity)) { st(damagingEntity).hit++; st(damagingEntity).hitT++; }
});

system.runInterval(() => {
  const t = system.currentTick;
  for (const player of world.getAllPlayers()) {
    const s = st(player);
    const c = Math.max(s.sw, s.hit);
    s.sw = 0; s.hit = 0;
    if (c) s.ring.push([t, c]);
    while (s.ring.length && t - s.ring[0][0] >= WINDOW_TICKS) s.ring.shift();
    const cps = Math.min(MAX, s.ring.reduce((n, x) => n + x[1], 0));
    if (DEBUG && t % 20 === 0) {
      try { player.onScreenDisplay.setActionBar(`swings ${s.swT} hits ${s.hitT} cps ${cps} sent ${s.shown} ${s.err || ""}`); } catch {}
      s.swT = 0; s.hitT = 0;
    }
    if (cps === s.shown) continue;   // only send changes
    try {
      // its own controller, so it never cuts off another pack's animation; the stop expression sets the count too
      player.playAnimation(ANIM + cps, { controller: CONTROLLER, stopExpression: `variable.hs_ext = ${cps}.0; return 0.0;`, players: [player] });
      s.shown = cps; s.err = "";
    } catch (e) { s.err = String(e).slice(0, 60); /* player not ready yet: try again next tick */ }
  }
}, 1);

world.afterEvents.playerSpawn.subscribe(({ player }) => { st(player).shown = -1; });   // resend after join/respawn
world.afterEvents.playerLeave.subscribe(({ playerId }) => state.delete(playerId));
