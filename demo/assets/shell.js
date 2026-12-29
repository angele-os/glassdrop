// Behaviour shared by every page: the pause button (WCAG 2.2.2) and the notes panel.
import { motion } from '../../skills/glassdrop/lib/stage.js';

const KEY = 'glassdrop-paused';
const remember = (value) => { try { sessionStorage.setItem(KEY, value ? '1' : ''); } catch { /* private browsing: the choice lasts for this page only */ } };
const remembered = () => { try { return sessionStorage.getItem(KEY) === '1'; } catch { return false; } };

const pause = document.querySelector('[data-pause]');
if (pause) {
  const show = (paused) => { pause.setAttribute('aria-pressed', String(paused)); document.documentElement.classList.toggle('is-paused', paused); };
  if (remembered()) motion.pause();
  show(motion.paused);
  motion.subscribe((paused) => { show(paused); remember(paused); });
  pause.addEventListener('click', () => motion.toggle());
}

const notes = document.getElementById('notes');
if (notes) {
  document.querySelector('[data-notes]').addEventListener('click', () => notes.showModal());
  notes.addEventListener('click', (e) => { if (e.target === notes || e.target.closest('[data-close]')) notes.close(); });
}

const root = document.documentElement;
const scrolled = () => root.classList.toggle('is-scrolled', window.scrollY > 20);
window.addEventListener('scroll', scrolled, { passive: true });
scrolled();
