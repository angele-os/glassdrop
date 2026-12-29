import type { Handle } from '../../lib/types';

export interface SegmentedControlOptions { fast?: [number, number]; slow?: [number, number] }
export function mount(host: HTMLElement, options?: SegmentedControlOptions): Handle & { readonly value: string | null; set(value: string): void };
