export type Mount<E extends Element, O, H> = (host: E, options?: O) => H;

export function recipe<E extends Element, O, H extends { destroy(): void }>(
  mount: Mount<E, O, H>, options?: NoInfer<O>, onReady?: (handle: H) => void
): (host: E) => () => void;

export function recipeAction<E extends Element, O, H extends { destroy(): void }>(
  host: E, parameters: { mount: Mount<E, O, H>; options?: O; onReady?: (handle: H) => void }
): { destroy(): void };
