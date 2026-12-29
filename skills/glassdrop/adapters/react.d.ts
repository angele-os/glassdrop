import type { RefObject } from 'react';

export function useRecipe<E extends Element, O, H extends { destroy(): void }>(
  mount: (host: E, options?: O) => H,
  options?: NoInfer<O>,
  deps?: readonly unknown[]
): [
  host: RefObject<any>,           // goes on any element: React refs are not covariant, so a precise type would refuse <div>
  handle: RefObject<H | null>
];
