import type { Handle } from '../../lib/types';

export interface TextRevealOptions {
  mode?: 'light' | 'rise';
  start?: number;
  end?: number;
  stagger?: number;
}
export function mount(host: HTMLElement, options?: TextRevealOptions): Handle;
