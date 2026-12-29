import type { Handle } from '../../lib/types';

export interface LiquidLensOptions {
  target?: HTMLElement | string | null;
  radius?: number;
  magnification?: number;
  bend?: number;
  dispersion?: number;
  satellites?: 0 | 1 | 2 | 3;
  drift?: boolean;
  rest?: [number, number];
  background?: string | null;
}
export interface LiquidLensHandle extends Handle {
  supported: boolean;
  moveTo?(x: number, y: number): void;
  set?(options: Partial<LiquidLensOptions>): void;
  refresh?(): void;
}
export function mount(host: HTMLElement, options?: LiquidLensOptions): LiquidLensHandle;
