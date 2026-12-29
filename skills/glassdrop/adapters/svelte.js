// Svelte adapter. Svelte 5.29+: <div {@attach recipe(mount, options, onReady)}>. Before: <div use:recipeAction={{ mount, options, onReady }}>
export function recipe(mount, options, onReady) {
  return (host) => {
    const handle = mount(host, options);
    if (onReady) onReady(handle);
    return () => handle.destroy();
  };
}

export function recipeAction(host, { mount, options, onReady }) {
  const stop = recipe(mount, options, onReady)(host);
  return { destroy: stop };
}
