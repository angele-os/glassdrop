import type { Handle } from '../../lib/types';

export interface ImageMeltOptions { pictures?: string; amount?: number; split?: number; stiffness?: number; damping?: number; ripple?: boolean }
export function mount(host: HTMLElement, options?: ImageMeltOptions):
  Handle & { supported: boolean; readonly index: number; to(index: number, at?: [number, number]): Promise<void>; next(at?: [number, number]): Promise<void> };
