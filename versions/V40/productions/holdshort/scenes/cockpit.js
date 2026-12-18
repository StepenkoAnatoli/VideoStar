// A minimal flight deck seen from the left seat: the glareshield along the bottom of the
// frame, with five annunciators standing on it, one per check. It hangs from the camera, so
// it is framed the same way at any field of view: its lip is given as an angle below the
// view axis. Nothing frames the top: the sky runs to the edge behind the captions.
// `align` gives each annunciator's screen x (0..1): the scene passes where each stop-bar
// light sits once the aircraft has stopped, so every label ends up under its own light.
import * as THREE from 'three';
import { textTexture } from '/library/stage.js';
import { worldTextBox } from '/library/vs.js';
import { CHECKS, CHECK_T } from './common.js';

// Plain words short enough for five plates across, one per Holdshort check: permissions and
// privacy (access), capabilities (the README's summary says "tools"), verification, budget and
// economics (cost).
const LABELS = ['ACCESS', 'TOOLS', 'VERIFY', 'BUDGET', 'COST'];
const TEX = { w: 348, h: 158, font: 88 };   // the plate texture; the font is 88/158 of its height

export function cockpit(stage, { fov, aspect, below = 20, depth = 0.5, align = null } = {}) {
  const cam = stage.camera;
  stage.scene.add(cam);
  const rig = new THREE.Group();
  cam.add(rig);
  const panel = new THREE.MeshStandardMaterial({ color: 0x2b2f36, roughness: 0.7, metalness: 0.1 });
  // The glareshield top slopes down toward the pilot from its far lip and runs below the
  // frame, so nothing behind it can show.
  const y0 = -depth * Math.tan(THREE.MathUtils.degToRad(below)), z0 = -depth, y1 = y0 - 0.3, z1 = -depth + 0.36;
  const len = Math.hypot(y0 - y1, z1 - z0);
  const shield = new THREE.Mesh(new THREE.PlaneGeometry(2.4, len), panel);
  shield.position.set(0, (y0 + y1) / 2, (z0 + z1) / 2);
  shield.rotation.x = Math.atan2(-(z1 - z0), y0 - y1);
  rig.add(shield);
  // Annunciators stand upright on the slope, 4 cm in from the lip, facing the pilot: upright
  // plates keep their letters square at the frame edges instead of leaning in perspective.
  const lz = z0 + 0.04, foot = y0 + (lz - z0) / (z1 - z0) * (y1 - y0);
  const half = Math.tan(THREE.MathUtils.degToRad(fov) / 2) * aspect * -lz;
  const w = 0.32 * half, h = w * TEX.h / TEX.w;   // each plate 16% of the frame width
  const lights = LABELS.map((label, i) => {
    // red while the check is pending, like its stop-bar light (amber read as the taxiway paint)
    const mats = ['#ff5040', '#38e06a'].map(c => new THREE.MeshBasicMaterial({
      map: textTexture([label], { w: TEX.w, h: TEX.h, bg: '#121418', fg: c, font: `700 ${TEX.font}px "Space Grotesk"` }), toneMapped: false }));
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mats[0]);
    const x = align ? (align[i] * 2 - 1) * half : (i - 2) * 0.36 * half;
    m.position.set(x, foot + h / 2, lz);
    rig.add(m);
    return { m, mats, label, t: CHECK_T[i], check: CHECKS[i] };
  });
  return {
    update(t) { for (const l of lights) l.m.material = l.mats[t >= l.t ? 1 : 0]; },
    // telemetry for the annunciators: which checks show green
    state(t) { return lights.map(l => ({ check: l.check, green: t >= l.t })); },
    // the plates' words in screen space, for the safe-area and type-size checks
    text() {
      return lights.map((l, i) => {
        const p = l.m.geometry.parameters, corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]]
          .map(([x, y]) => l.m.localToWorld(new THREE.Vector3(x * p.width / 2, y * p.height / 2, 0)));
        return worldTextBox({ id: `plate_${i + 1}`, text: l.label, corners, camera: cam, glyph: TEX.font / TEX.h });
      });
    },
  };
}
