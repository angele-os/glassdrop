import type { Handle } from '../../lib/types';

export interface SpringCarouselOptions { track?: string; prev?: string; next?: string; stiffness?: number; damping?: number; slideLabel?: string }
export function mount(host: HTMLElement, options?: SpringCarouselOptions):
  Handle & { readonly index: number; goTo(index: number): void; next(): void; prev(): void };
