// Test scene: reports in its telemetry the params it was handed, so a test can check that text
// HTML would read as the end of the page's script, and a key "__proto__", reach the scene as
// they were given (GPT's review R18-F2).
import * as THREE from 'three';

export default {
  async setup(ctx) {
    const r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
    r.setSize(ctx.width, ctx.height, false);
    ctx.stage.appendChild(r.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x336699);
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
    cam.position.z = 5;
    const labels = ctx.params.labels || {};
    const seen = { caption: ctx.params.caption, label_keys: Object.keys(labels),
                   proto_own: Object.hasOwn(labels, '__proto__'), proto_value: Object.hasOwn(labels, '__proto__') ? labels.__proto__ : null };
    return {
      render() {
        r.render(scene, cam);
        return { seen };
      },
    };
  },
};
