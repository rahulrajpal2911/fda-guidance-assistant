import { fetchAuthSession } from "aws-amplify/auth";

export interface Source {
  title: string;
  uri: string;
  page: number | null;
  score: number;
}

export interface AskResponse {
  answer: string;
  refused: boolean;
  sources: Source[];
  usage: { input_tokens: number; output_tokens: number };
}

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export async function askQuestion(question: string): Promise<AskResponse> {
  const session = await fetchAuthSession();
  const token = session.tokens?.idToken?.toString() ?? "";

  const response = await fetch(`${API_BASE}/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: token,
    },
    body: JSON.stringify({ question }),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API error ${response.status}: ${text}`);
  }

  return response.json() as Promise<AskResponse>;
}

export async function submitFeedback(
  question: string,
  feedback: string
): Promise<void> {
  const session = await fetchAuthSession();
  const token = session.tokens?.idToken?.toString() ?? "";

  await fetch(`${API_BASE}/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: token,
    },
    body: JSON.stringify({ question, feedback }),
  });
}
