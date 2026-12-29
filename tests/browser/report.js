// Device report: every recipe runs for two seconds on the device that opens the page, and the result is written as text.
// Nothing is sent anywhere: the person copies the text if they want to share it.
//   python3 scripts/serve.py --report --open          on this computer
//   python3 scripts/serve.py --report --phone         on a phone of the same network
const wait = (ms) => new Promise((done) => { setTimeout(done, ms); });
const make = (tag, text, parent) => { const e = document.createElement(tag); e.textContent = text; parent.append(e); return e; };
const seconds = Number(new URLSearchParams(location.search).get('seconds')) || 2;

function graphics() {
  const gl = document.createElement('canvas').getContext('webgl2');
  if (!gl) return 'WebGL2 is missing';
  const info = gl.getExtension('WEBGL_debug_renderer_info'), name = gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  return name;
}

async function measure(section) {
  const name = section.dataset.fixture, problems = [], times = [];
  const note = (e) => problems.push(e.message || String(e.reason));
  window.addEventListener('error', note);
  window.addEventListener('unhandledrejection', note);
  try {
    if ((await window.start(name)).supported === false) problems.push('still version, no graphics card was found');
    section.scrollIntoView({ block: 'center' });
    await wait(200 * Math.min(2, seconds));                  // shaders are compiled, pictures arrive
    let last = 0, going = true;
    const tick = (t) => { if (last) times.push(t - last); last = t; if (going) window.requestAnimationFrame(tick); };
    window.requestAnimationFrame(tick);
    await wait(seconds * 1000);
    going = false;
    if (!window.stop(name).clean) problems.push('destroy() did not restore the page');
  } catch (error) { problems.push(error.message); }
  window.removeEventListener('error', note);
  window.removeEventListener('unhandledrejection', note);
  times.sort((a, b) => a - b);
  const total = times.reduce((a, b) => a + b, 0);
  return { name, rate: total ? Math.round((1000 * times.length) / total) : 0, slow: times.length ? times[Math.floor(times.length * 0.95)] : 0, problems };
}

const yes = (value) => (value ? 'yes' : 'no');
const main = document.querySelector('main'), box = document.createElement('header'), fixtures = [...document.querySelectorAll('[data-fixture]')];
document.documentElement.classList.add('is-report');
main.before(box);
make('h1', 'Glassdrop device report', box);
make('p', `Every recipe runs for ${seconds} seconds on this device. Keep the page in front, do not touch it. Nothing is sent: copy the text below if you want to share it.`, box);
const begin = make('button', 'Start', box), state = make('p', '', box), result = make('pre', '', box), copy = make('button', 'Copy the report', box);
begin.type = copy.type = 'button';
state.setAttribute('role', 'status');
copy.hidden = result.hidden = true;

begin.addEventListener('click', async () => {
  begin.hidden = true;
  const rows = [];
  for (const [k, section] of fixtures.entries()) {
    state.textContent = `${k + 1} of ${fixtures.length}: ${section.dataset.fixture}`;
    rows.push(await measure(section));
  }
  const width = Math.max(...rows.map((r) => r.name.length)) + 2, bad = rows.filter((r) => r.problems.length);
  result.textContent = [
    `Browser   ${navigator.userAgent}`,
    `Screen    ${window.innerWidth} x ${window.innerHeight}, pixel ratio ${window.devicePixelRatio}, touch ${yes(navigator.maxTouchPoints > 0)}`,
    `Graphics  ${graphics()}`,
    `View Transitions ${yes(document.startViewTransition)}, between pages ${yes('onpagereveal' in window)}, scroll-driven CSS ${yes(CSS.supports('animation-timeline: view()'))}, reduced motion ${yes(matchMedia('(prefers-reduced-motion: reduce)').matches)}`,
    '',
    `${'recipe'.padEnd(width)}pictures/s  slowest 5%`,
    ...rows.map((r) => `${r.name.padEnd(width)}${String(r.rate).padStart(10)}${`${r.slow.toFixed(0)} ms`.padStart(12)}${r.problems.length ? `  PROBLEM: ${r.problems.join(' / ')}` : ''}`),
    '',
    `${rows.length - bad.length} of ${rows.length} recipes without a problem, slowest: ${Math.min(...rows.map((r) => r.rate))} pictures/s`
  ].join('\n');
  result.hidden = copy.hidden = false;
  state.textContent = 'Done.';
  box.scrollIntoView();
});
copy.addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(result.textContent); copy.textContent = 'Copied'; } catch {        // no clipboard without https: select it instead
    window.getSelection().selectAllChildren(result);
    copy.textContent = 'Selected: copy it';
  }
});
