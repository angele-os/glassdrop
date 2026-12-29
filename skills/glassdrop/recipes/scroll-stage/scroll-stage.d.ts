import type { Handle } from '../../lib/types';

export interface ScrollStageOptions {
  steps?: string;
  smoothing?: number;
  onProgress?: ((progress: number, info: { index: number; count: number; reduced: boolean }) => void) | null;
}
export function mount(host: HTMLElement, options?: ScrollStageOptions): Handle & { readonly progress: number; goTo(index: number): void };
