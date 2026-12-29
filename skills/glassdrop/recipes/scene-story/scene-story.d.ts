import type { Handle } from '../../lib/types';

export type Key = number | number[] | { [name: string]: Key };
export interface SceneStoryModel {
  view: Record<string, unknown>;
  animated?: boolean;
  update(state: any, aspect: number, time: number): Record<string, unknown>;
}
export interface SceneStoryOptions {
  model: SceneStoryModel;
  keys: Key[];
  pin?: string;
  smoothing?: number;
  onState?: ((state: any, progress: number) => void) | null;
}
export function track<T extends Key>(keys: T[], t: number): T;
export function mount(host: HTMLElement, options: SceneStoryOptions): Handle & { supported: boolean; readonly state: any; goTo(index: number): void };
