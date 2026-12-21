// The film: one continuous shot from the left seat, looking out over the glareshield, on
// the story clock (params.t0 is the shot's start in the film). The approach and stop, the
// five checks, clearance and the roll toward the runway all happen in this one frame.
import * as THREE from 'three';
import { world, barHandoff, captions, eventsAt, T_STOP1, NOSE_GAP } from './common.js';
import { cockpit } from './cockpit.js';

export const FOV = 70;
const BAR_Y = 0.55;   // where the stop bar sits on screen once stopped (0 top, 1 bottom)
// The glareshield's lip, as an angle below the view axis: 14° puts it at 68% of the height and
// the plates on it above 78%, out of the band vertical players cover with their own captions.
const SHIELD_BELOW = 14;
// Eye and aim in the aircraft's frame (origin under the nose gear, nose toward -z). The
// aim is fixed to the aircraft and, once stopped, puts the stop bar's centre on the
// vertical centre line at BAR_Y.
function eyeAim(jet) {
  const d = jet.dims, eyeY = d.AXIS_Y + 0.9, dist = NOSE_GAP + 2.6 - 0.7;   // eye to bar, stopped
  const down = Math.atan((eyeY - 0.07) / dist) - Math.atan((2 * BAR_Y - 1) * Math.tan(THREE.MathUtils.degToRad(FOV / 2)));
  const eye = jet.worldPoint(-0.55, eyeY, d.NOSE_TIP + 2.6);
  const look = jet.worldPoint(-0.55 + 0.55 * 30 / dist, eyeY - 30 * Math.tan(down), d.NOSE_TIP + 2.6 - 30);
  return [eye, look];
}

export default {
  async setup(ctx) {
    const t0 = ctx.params.t0 ?? 0;
    const w = world(ctx);
    const aspect = ctx.width / ctx.height;
    // Where each stop-bar light sits on screen once stopped: the annunciators go under them.
    w.update(T_STOP1 + 0.6);
    const [e, l] = eyeAim(w.jet);
    const probe = new THREE.PerspectiveCamera(FOV, aspect, 0.25, 4000);
    probe.position.copy(e); probe.lookAt(l); probe.updateMatrixWorld();
    const align = [0, 1, 2, 3, 4].map(i => {
      const p = w.field.stopLight(i).getWorldPosition(new THREE.Vector3()).project(probe);
      return 0.5 + 0.5 * p.x;
    });
    const deck = cockpit(w.st, { fov: FOV, aspect, align, below: SHIELD_BELOW });
    for (const p of w.jet.group.userData.panes) p.visible = false;   // the camera is behind them
    const text = captions(ctx, [
      // the second line replaces the first with no gap
      { id: 'before', text: 'Before a coding agent uses a model,', t0: 0.3, t1: 3.55 },
      { id: 'five', text: 'Holdshort runs five checks, in order.', t0: 3.55, t1: 7.3 },
      { id: 'motto', text: 'Check first. Then choose.', t0: 9.0, t1: 12.2 },
      // the end card: the name, what it does and where to find it, held for the last 2.6 s
      { id: 'name', text: 'Holdshort', t0: 12.4, t1: 15.4, style: { top: '10%', fontSize: '6rem', fontWeight: '700' } },
      { id: 'tagline', text: 'Clear model choices for coding tasks.', t0: 12.4, t1: 15.4, style: { top: '18.5%', fontSize: '2.4rem' } },
      { id: 'repo', text: 'github.com/StepenkoAnatoli/Holdshort', t0: 12.4, t1: 15.4, style: { top: '23.5%', fontSize: '2.1rem', fontWeight: '600', color: '#9fe8b4' } },
    ].map(c => ({ ...c, style: { top: '12.5%', fontSize: '3.3rem', color: '#f3eee4', textAlign: 'left', lineHeight: '1.15', ...(c.style || {}) } })));
    return {
      render(t) {
        const T = t0 + t;
        const bodies = w.update(T);
        deck.update(T);
        text(T);
        const [eye, look] = eyeAim(w.jet);
        w.st.setCamera({ pos: eye.toArray(), target: look.toArray(), fov: FOV });
        w.st.render();
        return { camera: w.st.cameraTelemetry(), bodies, annunciators: deck.state(T), world_text: deck.text(),
                 events: eventsAt(T, ctx.fps), handoff: barHandoff(w.st, w.field), story_t: +T.toFixed(6) };
      },
    };
  },
};
