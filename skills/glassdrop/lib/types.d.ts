/** every GLASSDROP recipe returns at least this; call destroy() when the element leaves the page */
export interface Handle {
  destroy(): void;
}
