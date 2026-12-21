// c06 opening: from the left seat. The camera rides on the aircraft, so braking pitches the
// view; the stop bar comes closer over the glareshield and stops 22 degrees below the eye.
import { world } from './common.js';
import { cockpit } from './cockpit.js';

export default {
  async setup(ctx) {
    const w = world(ctx);
    const deck = cockpit(w.st, { fov: 58, aspect: ctx.width / ctx.height, below: 21, above: 19 });
    const d = w.jet.dims;
    return {
      render(t) {
        const bodies = w.update(t);
        deck.update(t);
        const eye = w.jet.worldPoint(-0.55, d.AXIS_Y + 0.9, d.NOSE_TIP + 2.6);
        const look = w.jet.worldPoint(-0.2, d.AXIS_Y + 0.9 - 30 * Math.tan(0.105), d.NOSE_TIP + 2.6 - 30);
        w.st.setCamera({ pos: eye.toArray(), target: look.toArray(), fov: 58 });
        w.st.render();
        return { camera: w.st.cameraTelemetry(), bodies, annunciators: deck.state(t) };
      },
    };
  },
};
