import { mount } from '../../skills/glassdrop/recipes/liquid-lens/liquid-lens.js';
import { mount as segments } from '../../skills/glassdrop/recipes/segmented-control/segmented-control.js';

// refractive index n and Abbe number V (the smaller V is, the more the colours spread)
const GLASSES = {
  water: { n: 1.333, V: 56, text: 'Water, index 1.33. The first lens anyone ever looked through.' },
  crown: { n: 1.517, V: 64, text: 'Crown glass, index 1.52. Window panes and most spectacles.' },
  flint: { n: 1.62, V: 36, text: 'Flint glass, index 1.62. Heavier, and it splits colours twice as much.' },
  diamond: { n: 2.417, V: 55, text: 'Diamond, index 2.42. It bends light so hard that most of it cannot leave.' }
};
const optics = ({ n, V }) => ({ magnification: 1 + (n - 1) * 0.72, bend: 0.3 + (n - 1) * 0.62, dispersion: ((n - 1) / V) * 5.4 });

const chart = document.getElementById('chart'), group = document.getElementById('glasses'), facts = document.getElementById('facts');
const lens = mount(chart, { target: '.chart__rows', ...optics(GLASSES.crown), rest: [0.5, 0.36], satellites: 3 });

segments(group);
group.addEventListener('gd:choice', (e) => {
  const glass = GLASSES[e.detail.value];
  facts.textContent = glass.text;
  if (lens.supported) lens.set(optics(glass));
});

// keyboard: the chart takes the focus and the arrows carry the drop
let at = null;
chart.addEventListener('keydown', (e) => {
  const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
  if (!step || !lens.supported) return;
  e.preventDefault();
  at = at || [chart.clientWidth / 2, chart.clientHeight * 0.36];
  at = at.map((v, k) => Math.max(0, Math.min(k ? chart.clientHeight : chart.clientWidth, v + step[k] * 34)));
  lens.moveTo(...at);
});
// no WebGL2: the chart stays readable, and the choice of glass would change nothing
if (!lens.supported) document.querySelector('.made').hidden = facts.hidden = true;
