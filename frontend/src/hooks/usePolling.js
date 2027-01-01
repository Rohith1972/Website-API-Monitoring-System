import { useEffect, useRef } from 'react';

/**
 * Runs callback on an interval while the browser tab is visible.
 */
export function usePolling(callback, delayMs = 20000, enabled = true) {
  const savedCallback = useRef(callback);

  useEffect(() => {
    savedCallback.current = callback;
  }, [callback]);

  useEffect(() => {
    if (!enabled || !delayMs) return undefined;

    const tick = () => {
      if (document.visibilityState === 'visible') {
        savedCallback.current();
      }
    };

    const id = window.setInterval(tick, delayMs);
    return () => window.clearInterval(id);
  }, [delayMs, enabled]);
}
