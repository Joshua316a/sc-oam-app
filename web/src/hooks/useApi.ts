import { useState, useEffect, useCallback } from 'react';

export function useApi<T>(endpoint: string, enabled = true) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const apiBase = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api';

  const fetchData = useCallback(async () => {
    if (!enabled) return;

    setLoading(true);
    setError(null);

    try {
      const result = await fetch(`${apiBase}/${endpoint}`);
      if (!result.ok) throw new Error('API error');
      const data = await result.json() as T;
      setData(data);
    } catch (error) {
      setError(error as Error);
    } finally {
      setLoading(false);
    }
  }, [endpoint, enabled, apiBase]);

  useEffect(() => {
    fetchData();
  }, [endpoint, enabled]);

  return { data, loading, error, refetch: fetchData };
}
