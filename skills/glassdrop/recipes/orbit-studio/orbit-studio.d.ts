import type { Handle } from '../../lib/types';

export type Vec3 = [number, number, number];
export interface StudioNode {
  geometry: { positions: Float32Array; normals: Float32Array; indices: Uint32Array } | null;
  material: Record<string, unknown> | null;
  position: Vec3; rotation: Vec3; scale: Vec3;
  children: StudioNode[];
  visible: boolean;
}
export interface StudioPart { id: string; nodes: StudioNode[]; anchor?: Vec3; name?: string; note?: string }
export interface StudioModel {
  view: { root: StudioNode; [key: string]: unknown };
  parts?: StudioPart[];
  /** world position of a part; centred = what the camera looks at, else where its label points */
  anchor?(part: StudioPart, open: number, centred?: boolean): Vec3;
  update?(time: number, open: number): void;
}
export interface OrbitStudioOptions {
  model: StudioModel;
  label?: string;
  yaw?: number; pitch?: number; pitchRange?: [number, number];
  distance?: number; target?: Vec3; fov?: number; shift?: [number, number];
  open?: { distance?: number; target?: Vec3; pitch?: number } | null;
  idle?: number;
  zoom?: number;
  hover?: boolean;
}
export interface OrbitStudioHandle extends Handle {
  supported: boolean;
  canvas?: HTMLCanvasElement;
  turn(yaw: number, pitch?: number): void;
  zoom?(factor: number): void;
  explode(amount: number, options?: { immediate?: boolean }): void;
  focus(id: string | null): void;
  reset(): void;
  refresh?(): void;
  setSpeed(speed: number): void;
}
export function mount(host: HTMLElement, options: OrbitStudioOptions): OrbitStudioHandle;
