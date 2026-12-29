// Small WebGL2 helpers. Every recipe that uses them also works without WebGL2: getContext() returns null
// and the page keeps its plain HTML content. Same thing when the browser has no graphics card to work with
// (virtual machine, remote desktop, blocked driver): a still page is better than three pictures a second.
export const FULLSCREEN_VERTEX = `#version 300 es
void main() {
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

const BY_PROCESSOR = /swiftshader|llvmpipe|softpipe|software|basic render/i;
let card = null;

/** false when the browser would draw with the processor; asked once per page */
function hasGraphicsCard() {
  if (globalThis.GLASSDROP_SOFTWARE) return true;          // tests and captures accept slow drawing
  if (card === null) {
    const gl = document.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: true });
    let name = gl ? gl.getParameter(gl.RENDERER) : 'software';
    if (name === 'WebKit WebGL') {                         // Chrome and Safari give the real name through an extension
      const info = gl.getExtension('WEBGL_debug_renderer_info');
      if (info) name = gl.getParameter(info.UNMASKED_RENDERER_WEBGL);
    }
    card = !BY_PROCESSOR.test(name);
    if (gl) gl.getExtension('WEBGL_lose_context')?.loseContext();
  }
  return card;
}

export function getContext(canvas, attributes = {}) {
  if (!hasGraphicsCard()) return null;
  return canvas.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true, ...attributes });
}

export function createProgram(gl, vertexSource, fragmentSource) {
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertexSource], [gl.FRAGMENT_SHADER, fragmentSource]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) {
      throw new Error(`Shader compile error: ${gl.getShaderInfoLog(shader)}`);
    }
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS) && !gl.isContextLost()) {
    throw new Error(`Program link error: ${gl.getProgramInfoLog(program)}`);
  }
  const locations = new Map();
  const locate = (name) => {
    if (!locations.has(name)) locations.set(name, gl.getUniformLocation(program, name));
    return locations.get(name);
  };
  const api = {
    program,
    use() { gl.useProgram(program); return api; },
    /** floats and vectors (2, 3, 4), or a 3x3 / 4x4 matrix */
    set(name, value) {
      const at = locate(name);
      if (at === null) return api;
      if (typeof value === 'number') gl.uniform1f(at, value);
      else if (value.length === 2) gl.uniform2fv(at, value);
      else if (value.length === 3) gl.uniform3fv(at, value);
      else if (value.length === 4) gl.uniform4fv(at, value);
      else if (value.length === 9) gl.uniformMatrix3fv(at, false, value);
      else gl.uniformMatrix4fv(at, false, value);
      return api;
    },
    int(name, value) { const at = locate(name); if (at !== null) gl.uniform1i(at, value); return api; },
    /** an array of vectors of the given size (1 to 4) */
    array(name, size, data) { const at = locate(name); if (at !== null) gl[`uniform${size}fv`](at, data); return api; },
    attribute(name) { return gl.getAttribLocation(program, name); },
    delete() { gl.deleteProgram(program); }
  };
  return api;
}

export function fullscreenTriangle(gl) {
  const vao = gl.createVertexArray();
  return {
    draw() { gl.bindVertexArray(vao); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null); },
    delete() { gl.deleteVertexArray(vao); }
  };
}

export function createTexture(gl) {
  const texture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, texture);
  for (const [key, value] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
    [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, key, value);
  return {
    /** mipmaps: for pictures shown smaller than their real size */
    upload(source, { mipmaps = false } = {}) {
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source);
      if (mipmaps) {
        gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      }
    },
    bind(unit = 0) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, texture); },
    delete() { gl.deleteTexture(texture); }
  };
}

/** run onRestored() after the browser gives the context back; returns a remover */
export function watchContextLoss(canvas, { onLost, onRestored } = {}) {
  const lost = (event) => { event.preventDefault(); if (onLost) onLost(); };
  const restored = () => { if (onRestored) onRestored(); };
  canvas.addEventListener('webglcontextlost', lost);
  canvas.addEventListener('webglcontextrestored', restored);
  return () => {
    canvas.removeEventListener('webglcontextlost', lost);
    canvas.removeEventListener('webglcontextrestored', restored);
  };
}

/** value noise and fbm in GLSL (integer hash, no sine-based precision issues) */
export const NOISE_GLSL = `
float gdHash(ivec2 p) {
  uint h = uint(p.x) * 374761393u + uint(p.y) * 668265263u;
  h = (h ^ (h >> 13u)) * 1274126177u;
  return float(h ^ (h >> 16u)) * (1.0 / 4294967295.0);
}
float gdNoise(vec2 p) {
  ivec2 i = ivec2(floor(p));
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  float a = gdHash(i), b = gdHash(i + ivec2(1, 0)), c = gdHash(i + ivec2(0, 1)), d = gdHash(i + ivec2(1, 1));
  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
float gdFbm(vec2 p) {
  float v = 0.0, a = 0.5;
  mat2 turn = mat2(0.80, 0.60, -0.60, 0.80);
  for (int i = 0; i < 5; i++) { v += a * gdNoise(p); p = turn * p * 2.03; a *= 0.5; }
  return v;
}
`;
