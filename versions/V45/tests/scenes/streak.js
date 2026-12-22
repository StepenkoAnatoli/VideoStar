// One thin bright line, seen through the film camera with a strong streak: the streak must fade smoothly.
import { THREE, filmStage } from '/library/cinema.js';
export default { setup(ctx) {
  const S = filmStage(ctx, { streak: 1.2, bloom: 0 });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(.02, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(12, 12, 12) }));
  S.scene.add(m);
  return { render(t) { S.shot([0, 0, 5], [0, 0, 0], 40); return { camera: S.frame(t, 1, () => {}), bodies: {}, events: [] }; } };
} };
