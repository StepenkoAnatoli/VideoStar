// c10 opening: a macro on the right nose-wheel tyre, low beside the yellow centreline, as it
// rolls slower and slower and stops. The stop bar behind the lens lights it red.
import * as THREE from 'three';
import { world, stopLevels } from './common.js';

export default {
  async setup(ctx) {
    const w = world(ctx, { queue: 4 });
    const zStop = w.field.holdZ + w.noseGap - w.jet.dims.NOSE_TIP;   // nose gear at the stop
    // A fill for the macro, motivated by the stop bar ahead: low, red, on the bar's bearing.
    const red = new THREE.PointLight(0xff2a1a, 6, 14, 1.5);
    red.position.set(0.1, 0.35, zStop - 6);
    w.st.scene.add(red);
    return {
      render(t) {
        const bodies = w.update(t);
        const lv = stopLevels(t);
        red.intensity = 6 * lv.reduce((a, b) => a + b, 0) / lv.length;
        // Off the taxi beam, low and to the right; the lens pans with the tyre and settles as
        // it stops (one move, then a hold). Aim leads the wheel a little toward the stop bar.
        const wheel = w.jet.gearPoint(0.28, w.jet.dims.R_NOSE, 0);
        w.st.setCamera({ pos: [2.7, 0.3, zStop - 2.2], target: [wheel.x + 0.1, 0.42, wheel.z - 0.35], fov: 24 });
        w.st.render();
        return { camera: w.st.cameraTelemetry(), bodies };
      },
    };
  },
};
