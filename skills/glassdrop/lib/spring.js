// Damped springs (unit mass) integrated in fixed sub-steps: stable at any frame rate, interruptible at
// any moment, and the velocity carries over when the target changes. Values that feel right:
//   UI buttons 380/17 · cards and carousels 95/18.5 · a lens following the pointer 60/13 · camera 46/12
const MAX_STEP = 1 / 120;

export class Spring {
  constructor(value = 0, { stiffness = 170, damping = 26, precision = 0.001 } = {}) {
    this.value = value;
    this.target = value;
    this.velocity = 0;
    this.stiffness = stiffness;
    this.damping = damping;
    this.precision = precision;
  }
  set(target, { velocity, immediate = false } = {}) {
    this.target = target;
    if (velocity !== undefined) this.velocity = velocity;
    if (immediate) { this.value = target; this.velocity = 0; }
    return this;
  }
  get resting() { return this.value === this.target && this.velocity === 0; }
  /** advance by dt seconds; returns true while still moving */
  step(dt) {
    if (this.resting) return false;
    let remaining = Math.min(dt, 0.1);
    while (remaining > 1e-6) {
      const h = Math.min(MAX_STEP, remaining);
      this.velocity += (-this.stiffness * (this.value - this.target) - this.damping * this.velocity) * h;
      this.value += this.velocity * h;
      remaining -= h;
    }
    if (Math.abs(this.value - this.target) < this.precision && Math.abs(this.velocity) < this.precision * 10) {
      this.value = this.target;
      this.velocity = 0;
      return false;
    }
    return true;
  }
}

/** call callback(dt) on animation frames for as long as it returns true */
export function createTicker(callback) {
  let frame = 0, last = 0;
  function tick(time) {
    frame = 0;
    const dt = last ? Math.min((time - last) / 1000, 1 / 20) : 1 / 60;
    last = time;
    if (callback(dt)) frame = window.requestAnimationFrame(tick);
    else last = 0;
  }
  return {
    wake() { if (!frame) frame = window.requestAnimationFrame(tick); },
    stop() { if (frame) window.cancelAnimationFrame(frame); frame = 0; last = 0; }
  };
}
