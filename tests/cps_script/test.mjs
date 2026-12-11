// Runs packs/HUDSuite_BP/scripts/main.js against a mock of @minecraft/server.   node tests/cps_script/test.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const here = fileURLToPath(new URL('.', import.meta.url));
const src = readFileSync(here + '../../packs/HUDSuite_BP/scripts/main.js', 'utf8').replace('"@minecraft/server"', '"./mock_server.mjs"');
writeFileSync(here + 'main.under_test.mjs', src);
const mc = await import('./main.under_test.mjs').then(() => import('./mock_server.mjs'));
const p = mc.players[0];
const tick = () => { mc.system.currentTick++; mc.interval.fn(); };
const ticks = (n) => { for (let i = 0; i < n; i++) tick(); };
const last = () => mc.anims.at(-1)?.a;
const val = () => +last().split('_').pop();
const swing = (src = 'Attack') => mc.fire('swing', { player: p, swingSource: src });
const hitMob = () => mc.fire('hitEntity', { damagingEntity: p, hitEntity: mc.mob });
const hitBlock = () => mc.fire('hitBlock', { damagingEntity: p });
let ok = true; const expect = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); ok &&= c; };

expect(mc.interval.ticks === 1, 'runs every tick');
tick(); expect(last() === 'animation.hs.ext_cps_0', 'sends 0 first');
expect(mc.anims.at(-1).o?.players?.[0] === p, 'only to that player (passed as the Player)');
expect(mc.anims.at(-1).o?.controller === 'controller.animation.hs_ext_cps', 'on its own animation controller');
expect(mc.anims.at(-1).o?.stopExpression === 'variable.hs_ext = 0.0; return 0.0;', 'stop expression sets the count');
const n0 = mc.anims.length; ticks(5); expect(mc.anims.length === n0, 'idle: nothing resent');
// 12 air clicks a second: a swing every ~1.67 ticks -> alternate 1 and 2 ticks
for (let i = 0; i < 12; i++) { swing(); ticks(i % 3 === 0 ? 1 : 2); }
expect(val() === 12 || val() === 11, `12 air swings in 1s -> ${val()}`);
ticks(25); expect(val() === 0, 'drops to 0 after a second without clicks');
// 10 hits a second on a mob: each hit also swings the arm in the same tick -> counted once
for (let i = 0; i < 20; i++) { swing(); hitMob(); ticks(2); }
expect(val() === 10, `10 hits/s (hit + swing same tick) -> ${val()}`);
ticks(25);
// hits only (the arm swing did not restart): still counted
for (let i = 0; i < 20; i++) { hitMob(); if (i % 2 === 0) swing(); ticks(2); }
expect(val() === 10, `10 hits/s, arm swinging only every other hit -> ${val()}`);
ticks(25);
// 16 block clicks a second
for (let i = 0; i < 32; i++) { hitBlock(); ticks(i % 4 === 3 ? 2 : 1); }
expect(val() >= 15 && val() <= 17, `16 block clicks/s -> ${val()}`);
ticks(25);
// two clicks in the same tick count twice
hitMob(); hitMob(); swing(); tick(); expect(val() === 2, `2 hits in one tick -> ${val()}`);
ticks(25);
swing('Build'); swing('Interact'); swing('Mine'); swing('DropItem'); tick(); expect(val() === 0, 'right-click/place/mine/drop swings ignored');
swing('None'); tick(); expect(val() === 1, 'source None (air) counted');
ticks(25);
mc.fire('hitEntity', { damagingEntity: mc.mob, hitEntity: p }); tick(); expect(val() === 0, 'a mob hitting you is not your click');
mc.fire('spawn', { player: p }); tick(); expect(last() === 'animation.hs.ext_cps_0' && mc.anims.length >= 2, 'resends after respawn');
for (let i = 0; i < 80; i++) { hitMob(); hitMob(); tick(); } expect(val() === 40, `capped at 40 -> ${val()}`);
mc.fire('leave', { playerId: 'p1' }); expect(true, 'leave handler ran');
process.exit(ok ? 0 : 1);
