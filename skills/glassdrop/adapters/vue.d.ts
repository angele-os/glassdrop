import type { ShallowRef, WatchSource } from 'vue';

export function useRecipe<E extends Element, O, H extends { destroy(): void }>(
  mount: (host: E, options?: O) => H,
  options?: () => O | undefined,
  sources?: WatchSource[]
): { host: ShallowRef<E | null>; handle: ShallowRef<H | null> };
