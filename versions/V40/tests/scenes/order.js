// Test scene: the background is the first colour of params.look.colors, in the order the scene
// sees its keys, so two orders of the same params draw different pictures unless the studio
// hands the scene one order for one shot key (GPT's review R12-F1).
import * as THREE from 'three';

export default {
  async setup(ctx) {
    const r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
    r.setSize(ctx.width, ctx.height, false);
    ctx.stage.appendChild(r.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(Object.values(ctx.params.look.colors)[0]);
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
    cam.position.z = 5;
    return {
      render() {
        r.render(scene, cam);
        return {};
      },
    };
  },
};
