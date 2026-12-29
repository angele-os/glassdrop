import type { Handle } from '../../lib/types';

export type PressState = 'idle' | 'busy' | 'done' | 'failed';
export interface PressButtonOptions { action?: ((event?: Event) => Promise<unknown>) | null; pull?: number; rest?: number }
export function mount(button: HTMLElement, options?: PressButtonOptions): Handle & { readonly state: PressState; run(event?: Event): Promise<void>; setState(state: PressState): void };
