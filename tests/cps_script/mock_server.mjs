const subs = {};
const sig = n => ({ subscribe: (cb) => { (subs[n] ||= []).push(cb); return cb; } });
export const EntitySwingSource = { Attack:'Attack', Build:'Build', DropItem:'DropItem', Event:'Event', Interact:'Interact', Mine:'Mine', None:'None', ThrowItem:'ThrowItem' };
export const anims = [];       // playAnimation calls: { a, o }
export const bars = [];        // action bar text (debug builds only)
const p = { id: 'p1', name: 'Steve', typeId: 'minecraft:player',
  // as in the game (@minecraft/server 2.x): options.players must be Player objects, or the call throws
  playAnimation: (a, o) => {
    if (o?.players && !o.players.every(x => x && typeof x === 'object' && x.typeId === 'minecraft:player'))
      throw new TypeError('Native type conversion failed.');
    anims.push({ a, o });
  },
  onScreenDisplay: { setActionBar: (t) => bars.push(t) } };
export const players = [p];
export const mob = { id: 'm1', typeId: 'minecraft:zombie' };
export const world = { afterEvents: {
  playerSwingStart: sig('swing'), entityHitEntity: sig('hitEntity'), entityHitBlock: sig('hitBlock'),
  playerSpawn: sig('spawn'), playerLeave: sig('leave') }, getAllPlayers: () => players };
export let interval = null;
export const system = { currentTick: 0, runInterval: (fn, ticks) => { interval = { fn, ticks }; return 1; } };
export const fire = (n, ev) => (subs[n] || []).forEach(cb => cb(ev));
