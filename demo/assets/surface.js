import { mount, PRESETS } from '../../skills/glassdrop/recipes/shader-surface/shader-surface.js';
import { mount as segments } from '../../skills/glassdrop/recipes/segmented-control/segmented-control.js';

const ROOMS = {
  caustics: { name: 'Pool', colors: ['#04131f', '#0b4152', '#9aecff'], text: 'The bright net on the floor of a pool is sunlight, bent by the waves above it and piled up along the folds.' },
  ink: { name: 'Ink', colors: ['#190a24', '#a3264f', '#ffb27a'], text: 'Ink let go in still water. The pattern is one noise function, folded over itself twice.' },
  aurora: { name: 'North', colors: ['#05080f', '#1fd6a2', '#8a5cff'], text: 'Curtains of light a hundred kilometres up. The green is oxygen, the violet edge is nitrogen.' }
};
const $ = (id) => document.getElementById(id), wall = document.querySelector('.wall'), code = $('code'), read = $('read');
const picture = mount($('picture'), { preset: 'caustics', colors: ROOMS.caustics.colors, resolution: 0.7 });

function enter(room) {
  const { name, text, colors } = ROOMS[room];
  picture.setPreset(room, colors);
  wall.dataset.room = room;
  $('name').textContent = name;
  $('text').textContent = text;
  code.textContent = PRESETS[room].trim();
  code.scrollTop = 0;
}
code.textContent = PRESETS.caustics.trim();
segments($('rooms'));
$('rooms').addEventListener('gd:choice', (e) => enter(e.detail.value));
read.addEventListener('click', () => {
  code.hidden = !code.hidden;
  read.setAttribute('aria-expanded', String(!code.hidden));
  if (!code.hidden) code.focus();
});
