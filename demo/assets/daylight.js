import { mount } from '../../skills/glassdrop/recipes/scene-story/scene-story.js';
import { mount as melt } from '../../skills/glassdrop/recipes/image-melt/image-melt.js';
import { createPavilion, sunAt, skyAt } from '../../skills/glassdrop/scenes/pavilion.js';

const root = document.documentElement, dot = document.getElementById('sun-dot'), clock = document.getElementById('clock');
const X = (hour) => ((hour - 5) / 18.5) * 240, Y = (elevation) => 66 - elevation * 0.86;

// the arc of the day, from the same formula that lights the model
document.getElementById('sun-path').setAttribute('d', Array.from({ length: 75 }, (_, k) => {
  const hour = 5 + k * 0.25;
  return `${k ? 'L' : 'M'}${X(hour).toFixed(1)} ${Y(sunAt(hour).elevation).toFixed(1)}`;
}).join(''));

mount(document.getElementById('story'), {
  model: createPavilion(),
  keys: [
    { hour: 7.0, open: 0, yaw: 0.92, pitch: 0.17, distance: 38, target: [0, 1.6, 0], shift: -0.2, rise: 0.3 },
    { hour: 9.67, open: 0, yaw: 0.42, pitch: 0.3, distance: 38, target: [-1, 1.2, 0.5], shift: 0.2, rise: 0.3 },
    { hour: 13.0, open: 1, yaw: 0.16, pitch: 0.88, distance: 49, target: [-1, 3, -1], shift: -0.18, rise: 0.28 },
    { hour: 19.5, open: 0, yaw: -0.74, pitch: 0.2, distance: 35, target: [-1.4, 1.4, 0.4], shift: 0.2, rise: 0.3 },
    { hour: 22.33, open: 0, yaw: -0.24, pitch: 0.085, distance: 30, target: [-1.4, 1.7, 2], shift: -0.24, rise: 0.3 }
  ],
  onState({ hour }) {
    const { elevation } = sunAt(hour), sky = skyAt(elevation), minutes = Math.round((hour * 60) / 5 + 0.05) * 5;
    root.style.setProperty('--sky', sky.sky);
    root.style.setProperty('--haze', sky.horizon);
    root.style.setProperty('--disc', elevation < -1 ? '#dfe7ff' : '#ffd27a');
    root.classList.toggle('is-night', elevation < 0.5);
    dot.setAttribute('cx', X(hour).toFixed(1));
    dot.setAttribute('cy', Y(elevation).toFixed(1));
    clock.textContent = `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, '0')}`;
  }
});

const pictures = document.getElementById('twice'), turn = document.getElementById('turn'), view = melt(pictures);
turn.addEventListener('click', () => view.next());
pictures.addEventListener('click', (e) => { const r = pictures.getBoundingClientRect(); view.next([(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]); });
pictures.addEventListener('gd:picture', (e) => { turn.textContent = e.detail.index ? 'See it by day' : 'See it at night'; });

// the bar is light at night: turn it dark again over the white section
new IntersectionObserver((entries) => entries.forEach((e) => root.classList.toggle('is-paper', e.isIntersecting)), { rootMargin: '0px 0px -94% 0px' }).observe(document.querySelector('.twice'));
