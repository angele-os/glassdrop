// Vue adapter: const { host, handle } = useRecipe(mount, () => options, [refs])
import { onBeforeUnmount, onMounted, shallowRef, watch } from 'vue';

export function useRecipe(mount, options = () => undefined, sources = []) {
  const host = shallowRef(null), handle = shallowRef(null);
  const stop = () => { if (handle.value) handle.value.destroy(); handle.value = null; };
  const start = () => { stop(); if (host.value) handle.value = mount(host.value, options()); };
  onMounted(start);
  onBeforeUnmount(stop);
  if (sources.length) watch(sources, start, { flush: 'post' });
  return { host, handle };
}
