import type { Handle } from '../../lib/types';

export type SurfacePreset = 'caustics' | 'ink' | 'aurora';
export interface ShaderSurfaceOptions {
  preset?: SurfacePreset;
  colors?: [string, string, string] | null;
  speed?: number;
  resolution?: number;
  pointer?: boolean;
}
export const PRESETS: Record<SurfacePreset, string>;
export function mount(host: HTMLElement, options?: ShaderSurfaceOptions): Handle & { supported: boolean; setPreset(name: SurfacePreset, colors?: [string, string, string] | null): void };
