// c01 opening: low and head-on from the runway side of the holding position. The five red
// stop-bar lights run across the frame; the jet rolls up behind them and stops.
import { world } from './common.js';

export default {
  async setup(ctx) {
    const w = world(ctx);
    return {
      render(t) {
        const bodies = w.update(t);
        w.st.setCamera({ pos: [1.2, 1.1, -24], target: [0, 3.0, 12], fov: 50 });
        w.st.render();
        return { camera: w.st.cameraTelemetry(), bodies };
      },
    };
  },
};
