import { useEffect, useRef, useCallback } from 'react';
import type { SSEEvent } from '../types';

export function useSSE(
  sessionId: string | null,
  onEvent: (event: SSEEvent) => void,
  onDone: () => void,
  onError: (msg: string) => void
) {
  const abortRef = useRef<AbortController | null>(null);

  const abort = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  useEffect(() => {
    console.log("[useSSE] useEffect triggered, sessionId:", sessionId);
    
    if (!sessionId) return;

    const controller = new AbortController();
    abortRef.current = controller;

    (async () => {
      try {
        console.log("[useSSE] fetching /api/analyze/" + sessionId);
        const response = await fetch(`/api/analyze/${sessionId}`, {
          signal: controller.signal,
        });
        console.log("[useSSE] response status:", response.status);

        if (!response.ok || !response.body) {
          onError(`HTTP ${response.status}`);
          return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                console.log("[useSSE] event:", data.step || data.message);
                if (data.message === 'Analysis complete') {
                  onDone();
                } else if (data.step) {
                  onEvent(data as SSEEvent);
                }
              } catch {}
            }
          }
        }
      } catch (err: any) {
        if (err.name !== 'AbortError') {
          console.error("[useSSE] error:", err.message);
          onError(err.message || 'Connection failed');
        }
      }
    })();

    return () => {
      console.log("[useSSE] cleanup, aborting");
      controller.abort();
    };
  }, [sessionId]);

  return { abort };
}
