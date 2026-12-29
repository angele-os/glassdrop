import type { Handle } from '../../lib/types';

export interface PageTransitionsOptions { link?: string; hero?: string; name?: string }
export function mount(options?: PageTransitionsOptions): Handle;
