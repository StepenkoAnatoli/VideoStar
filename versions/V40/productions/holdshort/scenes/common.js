// Holdshort: shared world and story timing. Every shot reads the same clock, so a cut
// never changes where the aircraft is or which lights are on.
import * as THREE from 'three';
import { createStage, screenOf } from '/library/stage.js';
import { createAirfield } from '/library/airfield.js';
import { createAircraft } from '/library/aircraft.js';
import { cruiseThenStop, startThenCruise } from '/library/motion.js';

// The hero approaches at 4 m/s and brakes over 3.3 s (peak about 2.3 m/s², under the 2.5
// limit for a heavy body), stopping with its nose `noseGap` metres short of the holding position.
export const V0 = 4.0, T_STOP0 = 0.1, T_STOP1 = 3.4;
export const CHECKS = ['Permissions', 'Capabilities', 'Verification', 'Budget', 'Economics'];
export const CHECK_T = [3.9, 4.6, 5.3, 6.0, 6.7];       // each stop-bar light goes out
export const T_CLEAR = 7.4;                               // all five green for 0.7 s, then the lead-on lights
export const LEAD_ON_SPEED = 45;                          // m/s: the green runs out over about 2 s
export const T_GO = 8.6, V1 = 6.0, T_ACC = 5.0;           // rolls again: 2.25 m/s² peak
export const T_TAXI_ON = T_GO - 0.25;                     // taxi light back on just before rolling
// The nose stops 11 m short of the holding position: close enough that the bar reads large,
// far enough that all five lights fit across the pilot's view above the glareshield.
export const NOSE_GAP = 11;

export function stopS(field, jet, noseGap = NOSE_GAP) { return field.sHold + jet.dims.NOSE_TIP - noseGap; }

export function heroS(field, jet, noseGap = NOSE_GAP) {
  const s1 = stopS(field, jet, noseGap);
  const s0 = s1 - V0 * T_STOP0 - V0 * (T_STOP1 - T_STOP0) / 2;
  return t => s0 + cruiseThenStop(t, V0, T_STOP0, T_STOP1) + startThenCruise(t, V1, T_GO, T_ACC);
}

export function stopLevels(t) {
  return CHECK_T.map(tc => 1 - THREE.MathUtils.clamp((t - tc) / 0.12, 0, 1));
}

export function world(ctx, { queue = 0, exposure = 1.1, bloom, noseGap = NOSE_GAP } = {}) {
  const st = createStage(ctx, { exposure, ...(bloom ? { bloom } : {}) });
  const field = createAirfield(st.scene, { wet: 0.7, frameHeight: ctx.height });
  field.useEnvironment(st.renderer);
  const jet = createAircraft({ beaconPhase: 0.3 });
  st.scene.add(jet.group);
  const sHero = heroS(field, jet, noseGap);
  // Queued aircraft wait behind the hero, 55 m apart, and stay held.
  const others = [];
  for (let i = 0; i < queue; i++) {
    const a = createAircraft({ beaconPhase: 0.17 * (i + 1), dynamicLights: false });
    st.scene.add(a.group);
    const gap = 55 * (i + 1);
    others.push({ id: `queue${i + 1}`, a, s: t => Math.min(sHero(t), stopS(field, jet, noseGap)) - gap });
  }
  return {
    st, field, jet, others, sHero, noseGap,
    // advance the whole world to story time t; returns telemetry bodies
    update(t) {
      field.setStop(stopLevels(t));
      field.setLeadOn(T_CLEAR, t, LEAD_ON_SPEED);
      const noseZ = jet.worldPoint(0, jet.dims.AXIS_Y, jet.dims.NOSE_TIP).z;
      // Taxi light on while moving; the crew switch it off once stopped at the bar (so it
      // does not dazzle traffic on the runway) and on again just before rolling.
      const taxiLight = 1 - THREE.MathUtils.clamp((t - (T_STOP1 + 0.6)) / 0.08, 0, 1) + THREE.MathUtils.clamp((t - T_TAXI_ON) / 0.08, 0, 1);
      jet.update(field.taxiPath, sHero, t, { taxiLight, strobes: noseZ < field.holdZ, n1: t > T_GO ? 0.3 : 0.22 });
      const bodies = { jet: jet.telemetry() };
      for (const o of others) { o.a.update(field.taxiPath, o.s, t, { taxiLight: 0.6 }); bodies[o.id] = o.a.telemetry(); }
      return bodies;
    },
  };
}

// Overlay text helper: one calm line, no outline, set whole.
export function caption(ctx, id, text, style = {}) {
  const el = document.createElement('div');
  el.dataset.vsText = id;
  el.textContent = text;
  Object.assign(el.style, { position: 'absolute', left: '8%', right: '8%', letterSpacing: '0.02em', opacity: '0', ...style });
  ctx.overlay.appendChild(el);
  return el;
}

// Story events, each reported on the frame whose interval [T, T + 1/fps) holds it, with
// dt the offset inside that frame. sound: true asks the A/V check to find it in the mix.
export const EVENTS = [
  ...CHECK_T.map((t, i) => ({ id: `check_${i + 1}`, label: CHECKS[i], t, sound: true })),
  { id: 'clear', t: T_CLEAR, sound: true },
  { id: 'taxi_light', t: T_TAXI_ON, sound: false },
  { id: 'go', t: T_GO, sound: false },
];
export function eventsAt(T, fps) {
  return EVENTS.filter(e => e.t >= T - 1e-9 && e.t < T + 1 / fps - 1e-9)
    .map(e => ({ id: e.id, sound: e.sound, dt: +(e.t - T).toFixed(6), ...(e.label ? { label: e.label } : {}) }));
}

// The connecting shape across cuts: the centre of the stop bar, where it sits on screen.
export function barHandoff(st, field) {
  return { id: 'stop-bar', xy: screenOf(st, new THREE.Vector3(0, 0.07, field.stopZ)) };
}

// Captions on the story clock: set whole, faded in and out, never typed or outlined.
export function captions(ctx, list) {
  const els = list.map(c => ({ ...c, el: caption(ctx, c.id, c.text, c.style) }));
  return T => {
    for (const c of els) {
      const a = Math.min(THREE.MathUtils.clamp((T - c.t0) / 0.35, 0, 1), THREE.MathUtils.clamp((c.t1 - T) / 0.35, 0, 1));
      c.el.style.opacity = a.toFixed(3);
    }
  };
}
