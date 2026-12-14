// Ground paths made of straight lines and circular arcs, parameterised by exact distance.
// Heading (yaw) is the rotation about +y; yaw 0 points along -z (the camera's forward).
export class Path {
  constructor(x, z, yaw) {
    this.start = { x, z, yaw };
    this.segs = [];
    this.length = 0;
  }

  _end() {
    if (!this.segs.length) return this.start;
    const s = this.segs[this.segs.length - 1];
    return s.at(s.len);
  }

  line(len) {
    const { x, z, yaw } = this._end();
    const dx = -Math.sin(yaw), dz = -Math.cos(yaw);
    this.segs.push({ s0: this.length, len, at: d => ({ x: x + dx * d, z: z + dz * d, yaw, curvature: 0 }) });
    this.length += len;
    return this;
  }

  // Turn by `angle` radians (positive turns left) on a circle of `radius` metres.
  arc(radius, angle) {
    const { x, z, yaw } = this._end();
    const sgn = Math.sign(angle);
    // Centre lies to the left (positive angle) or right of the heading.
    const lx = -Math.cos(yaw), lz = Math.sin(yaw); // left unit vector for heading yaw
    const cx = x + lx * radius * sgn, cz = z + lz * radius * sgn;
    const len = Math.abs(angle) * radius;
    this.segs.push({
      s0: this.length, len,
      at: d => {
        const y = yaw + sgn * d / radius;
        const llx = -Math.cos(y), llz = Math.sin(y);
        return { x: cx - llx * radius * sgn, z: cz - llz * radius * sgn, yaw: y, curvature: sgn / radius };
      },
    });
    this.length += len;
    return this;
  }

  // Pose at distance s (clamped to the path; beyond the end it continues straight).
  at(s) {
    if (s <= 0 || !this.segs.length) {
      const { x, z, yaw } = this.start; // before the start (or with no segments): straight along the start heading
      return { x: x - Math.sin(yaw) * s, z: z - Math.cos(yaw) * s, yaw, curvature: 0 };
    }
    for (const seg of this.segs) {
      if (s <= seg.s0 + seg.len) return seg.at(s - seg.s0);
    }
    const last = this.segs[this.segs.length - 1];
    const e = last.at(last.len);
    const over = s - this.length;
    return { x: e.x - Math.sin(e.yaw) * over, z: e.z - Math.cos(e.yaw) * over, yaw: e.yaw, curvature: 0 };
  }
}
