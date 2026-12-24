import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "../services/api";

export const codeOf = (e: unknown) => (e instanceof ApiError ? e.code : "internal_error");

/** Загрузка данных с состояниями loading / error и повтором. */
export function useLoad<T>(loader: () => Promise<T>) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const ref = useRef(loader);
  ref.current = loader;
  const reload = useCallback(() => {
    setError("");
    return ref.current().then(setData).catch((e) => setError(codeOf(e)));
  }, []);
  useEffect(() => { void reload(); }, [reload]);
  return { data, setData, error, reload };
}

/** Действие пользователя: блокирует повторные нажатия и показывает ошибку. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const running = useRef(false);
  const run = useCallback(async (action: () => Promise<unknown>) => {
    if (running.current) return false;
    running.current = true;
    setBusy(true);
    setError("");
    try {
      await action();
      return true;
    } catch (e) {
      setError(codeOf(e));
      return false;
    } finally {
      running.current = false;
      setBusy(false);
    }
  }, []);
  return { busy, error, run };
}
