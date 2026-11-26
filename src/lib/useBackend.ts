import { useCallback, useEffect, useState } from 'react';
import { api, type HealthStatus } from './api';

export type Connection = 'checking' | 'online' | 'offline';

/** Polls /api/health/status so every screen knows whether local models, OCR and Gemini are available. */
export function useBackendStatus(intervalMs = 20000) {
  const [status, setStatus] = useState<HealthStatus | null>(null);
  const [connection, setConnection] = useState<Connection>('checking');

  const refresh = useCallback(async () => {
    try {
      const s = await api.status();
      setStatus(s);
      setConnection('online');
    } catch {
      setConnection('offline');
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, intervalMs);
    return () => clearInterval(id);
  }, [refresh, intervalMs]);

  return { status, connection, refresh };
}

export function useDebounced<T>(value: T, ms: number): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setV(value), ms);
    return () => clearTimeout(id);
  }, [value, ms]);
  return v;
}
