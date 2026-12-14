// Checks the motion and path maths the scenes rely on. Run: node tests/js_maths.mjs
// Prints "ok" and exits 0, or prints the failed check and exits 1.
import { minJerk, minJerkVel, cruiseThenStop, startThenCruise, keyed } from '../library/motion.js';
import { Path } from '../library/path.js';
import * as THREE from 'three';
import { worldTextBox } from '../library/vs.js';

let failed = 0;
const near = (a, b, tol, what) => {
  if (!(Math.abs(a - b) <= tol)) { console.log(`FAIL ${what}: ${a} vs ${b} (tol ${tol})`); failed++; }
};
const d = (f, t, h = 1e-5) => (f(t + h) - f(t - h)) / (2 * h);

// minimum jerk: 0 -> 1, symmetric, zero speed at both ends, speed is the derivative
near(minJerk(0), 0, 1e-12, 'minJerk(0)');
near(minJerk(1), 1, 1e-12, 'minJerk(1)');
near(minJerk(0.5), 0.5, 1e-12, 'minJerk(0.5)');
near(minJerkVel(0), 0, 1e-12, 'minJerkVel(0)');
near(minJerkVel(1), 0, 1e-12, 'minJerkVel(1)');
for (const u of [0.1, 0.3, 0.7]) near(d(minJerk, u), minJerkVel(u), 1e-6, `minJerk' at ${u}`);

// cruise then stop: speed v before the ramp, continuous through it, zero after; distance exact
const v = 5, a = 0.4, b = 4.3;
const s1 = t => cruiseThenStop(t, v, a, b);
near(d(s1, 0.2), v, 1e-6, 'cruise speed');
near(d(s1, a + 1e-4), v, 1e-3, 'speed continuous into the ramp');
near(d(s1, b - 1e-4), 0, 1e-3, 'speed reaches zero');
near(s1(b), v * a + v * (b - a) / 2, 1e-9, 'stopping distance');
for (const t of [1, 2, 3]) near(d(s1, t), v * (1 - minJerk((t - a) / (b - a))), 1e-5, `ramp speed at ${t}`);

// start then cruise: at rest before go, smooth to v, then cruising
const s2 = t => startThenCruise(t, 6, 11, 5);
near(s2(10), 0, 1e-12, 'rest before go');
near(d(s2, 11 + 1e-4), 0, 1e-3, 'starts from rest');
near(s2(16), 6 * 5 / 2, 1e-9, 'distance at cruise');
near(d(s2, 16 - 1e-4), 6, 1e-3, 'reaches cruise speed');
near(d(s2, 17), 6, 1e-6, 'cruises');

// keyed: one move, then hold
const k = [{ t0: 1, t1: 2, from: [0, 0], to: [10, 4] }];
near(keyed(k, 0.5)[0], 0, 1e-12, 'holds before the move');
near(keyed(k, 3)[0], 10, 1e-12, 'holds after the move');
near(keyed(k, 1.5)[1], 2, 1e-12, 'halfway');

// path: exact arc length, continuous across segments, heading turns by the arc's angle
const p = new Path(0, 100, 0).line(20).arc(30, Math.PI / 2).line(10);
near(p.length, 20 + 30 * Math.PI / 2 + 10, 1e-9, 'path length');
for (const s of [20, 20 + 15 * Math.PI]) {
  const q0 = p.at(s - 1e-7), q1 = p.at(s + 1e-7);
  near(Math.hypot(q1.x - q0.x, q1.z - q0.z), 2e-7, 1e-9, `continuous at ${s.toFixed(2)}`);
}
for (const s of [5, 30, 60, 80]) {
  const h = 1e-4, q0 = p.at(s - h), q1 = p.at(s + h);
  near(Math.hypot(q1.x - q0.x, q1.z - q0.z) / (2 * h), 1, 1e-6, `unit speed at s=${s}`);
}
near(p.at(p.length - 1).yaw, Math.PI / 2, 1e-12, 'heading after a left quarter turn');
near(p.at(5).z, 95, 1e-12, 'yaw 0 points along -z');

// world text: a label in front of the camera is seen; one behind it, or across its plane, is not
globalThis.innerHeight = 1920;
const cam = new THREE.PerspectiveCamera(40, 9 / 16, 0.1, 100);
cam.updateMatrixWorld();
const label = zs => worldTextBox({ id: 'l', text: 'L', camera: cam,
  corners: [[-0.2, -0.05], [0.2, -0.05], [0.2, 0.05], [-0.2, 0.05]].map(([x, y], i) => new THREE.Vector3(x, y, zs[i])) });
const front = label([-2, -2, -2, -2]);
near(front.opacity, 1, 0, 'a label in front is seen');
near(front.x + front.w / 2, 0.5, 1e-9, 'a centred label is centred');
near(+(front.world === true), 1, 0, 'world text is marked as such');
near(label([2, 2, 2, 2]).opacity, 0, 0, 'a label behind the camera is not seen');
near(label([-2, 2, 2, -2]).opacity, 0, 0, 'a label across the camera plane is not seen');

if (failed) { console.log(`${failed} failed`); process.exit(1); }
console.log('ok');
