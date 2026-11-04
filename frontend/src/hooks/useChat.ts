import { useState, useCallback } from "react";
import { askQuestion, AskResponse } from "../api";

export interface ChatState {
  response: AskResponse | null;
  error: string | null;
  loading: boolean;
  ask: (question: string) => Promise<void>;
  reset: () => void;
}

export function useChat(): ChatState {
  const [response, setResponse] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const ask = useCallback(async (question: string): Promise<void> => {
    setLoading(true);
    setError(null);
    setResponse(null);
    try {
      const result = await askQuestion(question);
      setResponse(result);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "An unexpected error occurred");
    } finally {
      setLoading(false);
    }
  }, []);

  const reset = useCallback((): void => {
    setResponse(null);
    setError(null);
    setLoading(false);
  }, []);

  return { response, error, loading, ask, reset };
}
