// Compiled, never run: the public types accept what the documentation shows and refuse mistakes.
import { mount as lens } from '../../skills/glassdrop/recipes/liquid-lens/liquid-lens.js';
import { mount as reveal } from '../../skills/glassdrop/recipes/text-reveal/text-reveal.js';
import { mount as surface } from '../../skills/glassdrop/recipes/shader-surface/shader-surface.js';
import { mount as melt } from '../../skills/glassdrop/recipes/image-melt/image-melt.js';
import { mount as orbit, type StudioModel } from '../../skills/glassdrop/recipes/orbit-studio/orbit-studio.js';
import { mount as scroll } from '../../skills/glassdrop/recipes/scroll-stage/scroll-stage.js';
import { mount as story, track } from '../../skills/glassdrop/recipes/scene-story/scene-story.js';
import { mount as carousel } from '../../skills/glassdrop/recipes/spring-carousel/spring-carousel.js';
import { mount as sheet } from '../../skills/glassdrop/recipes/morph-sheet/morph-sheet.js';
import { mount as button } from '../../skills/glassdrop/recipes/press-button/press-button.js';
import { mount as segments } from '../../skills/glassdrop/recipes/segmented-control/segmented-control.js';
import { mount as pages } from '../../skills/glassdrop/recipes/page-transitions/page-transitions.js';

declare const host: HTMLElement;
declare const model: StudioModel;

lens(host, { target: 'h1', satellites: 2 }).set?.({ magnification: 2 });
reveal(host, { mode: 'rise', stagger: 40 });
surface(host, { preset: 'ink', colors: ['#000', '#111', '#222'] }).setPreset('aurora');
void melt(host).to(1, [0.2, 0.8]);
orbit(host, { model, open: { distance: 3 } }).explode(1, { immediate: true });
scroll(host, { onProgress: (progress, { index }) => progress + index }).goTo(2);
story(host, { model: { view: {}, update: () => ({}) }, keys: [{ hour: 1, target: [0, 1, 2] }] });
export const key: { a: number } = track([{ a: 1 }, { a: 2 }], 0.5);
carousel(host).goTo(2);
void sheet(host).open('id');
void button(host, { action: async () => 1 }).run();
segments(host).set('week');
pages().destroy();

// @ts-expect-error unknown option
lens(host, { magnify: 2 });
// @ts-expect-error a model is required
orbit(host, {});
