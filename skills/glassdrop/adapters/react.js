'use client';
// React adapter: const [host, handle] = useRecipe(mount, options, deps)
import { useEffect, useRef } from 'react';

export function useRecipe(mount, options, deps = []) {
  const host = useRef(null), handle = useRef(null);
  useEffect(() => {
    if (!host.current) return undefined;
    const current = mount(host.current, options);
    handle.current = current;
    return () => {
      handle.current = null;
      current.destroy();
    };
    // options are read when the recipe is mounted: list in deps what must remount it
  }, [mount, ...deps]); // eslint-disable-line react-hooks/exhaustive-deps
  return [host, handle];
}
