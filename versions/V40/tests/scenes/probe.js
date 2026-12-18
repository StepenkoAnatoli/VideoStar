// Test scene: a square crosses the frame. params.step_fps quantizes its motion to a lower
// update rate than the render (the "24 fps hands in a 60 fps film" defect).
import * as THREE from 'three';
import { worldTextBox } from '/library/vs.js';

// drawn as the module loads, before setup: the seeded generator must already be in place
const MODULE_RAND = Math.random();

export default {
  async setup(ctx) {
    const r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
    r.setSize(ctx.width, ctx.height, false);
    ctx.stage.appendChild(r.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x101418);
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
    cam.position.z = 5;
    const sq = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.3), new THREE.MeshBasicMaterial({ color: 0xf0c020 }));
    scene.add(sq);
    const label = document.createElement('div');
    label.dataset.vsText = 'label';
    label.textContent = ctx.params.label || 'probe';
    Object.assign(label.style, { position: 'absolute', left: '10%', top: '80%', fontSize: '5rem' });
    ctx.overlay.appendChild(label);
    // A word that cannot wrap, in a box inside the margins: the text runs past the box.
    const url = document.createElement('div');
    url.dataset.vsText = 'url';
    url.textContent = 'example.com/AnAddressTooLongToFitItsBox';
    Object.assign(url.style, { position: 'absolute', left: '10%', width: '50%', top: '10%', fontSize: '5vh' });
    ctx.overlay.appendChild(url);
    // Text inside a full-width block child: measured by the words, not by the child's box.
    const nested = document.createElement('div');
    nested.dataset.vsText = 'nested';
    nested.innerHTML = '<div>hi</div>';
    Object.assign(nested.style, { position: 'absolute', left: '10%', width: '80%', top: '40%', fontSize: '5vh' });
    ctx.overlay.appendChild(nested);
    // A label drawn in 3D: a plane from x -0.2 to 0.2 and y -0.6 to -0.5 in an ortho view of -1..1.
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 0.1), new THREE.MeshBasicMaterial({ color: 0x202020 }));
    plate.position.set(0, -0.55, 0);
    scene.add(plate);
    const step = ctx.params.step_fps || 0;
    return {
      render(t, frame) {
        if (frame === ctx.params.hang_at) for (;;) {}   // a scene stuck on one frame
        const tq = step ? Math.floor(t * step + 1e-9) / step : t;
        sq.position.x = -0.8 + 1.6 * (tq / (ctx.params.duration || 1));
        r.render(scene, cam);
        const corners = [[-0.2, -0.05], [0.2, -0.05], [0.2, 0.05], [-0.2, 0.05]]
          .map(([x, y]) => plate.localToWorld(new THREE.Vector3(x, y, 0)));
        return { bodies: { square: { pos: [sq.position.x, 0, 0] } }, rand: Math.random(), module_rand: MODULE_RAND,
                 world_text: [worldTextBox({ id: 'plate', text: 'PLATE', corners, camera: cam, glyph: 0.5 })] };
      },
    };
  },
};
