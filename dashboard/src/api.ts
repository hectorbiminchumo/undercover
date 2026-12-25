import { useCallback, useEffect, useState } from "react";

const POLL_MS = 2000;
const OFFLINE = "The backend isn't responding. Trying again.";

/** Call the backend: a GET, or a POST when there's a body. */
export async function request<T>(path: string, body?: object): Promise<T> {
  const response = await fetch(
    `/api${path}`,
    body && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  ).catch(() => {
    throw new Error(OFFLINE);
  });
  // Vite's proxy answers with a 500 when the backend is down.
  if (response.status >= 500) throw new Error(OFFLINE);
  if (!response.ok) {
    const { detail } = (await response.json()) as { detail: string };
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

interface Loaded<T> {
  data: T | undefined;
  error: string | undefined;
  load: () => Promise<void>;
}

/** Load something from the backend and keep it up to date. */
export function useApi<T>(path: string): Loaded<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<string>();

  const load = useCallback(
    () =>
      request<T>(path).then(
        (latest) => {
          setData(latest);
          setError(undefined);
        },
        (problem: unknown) => {
          setError((problem as Error).message);
        },
      ),
    [path],
  );

  useEffect(() => {
    void load();
    const timer = setInterval(() => void load(), POLL_MS);
    return () => {
      clearInterval(timer);
    };
  }, [load]);

  return { data, error, load };
}
