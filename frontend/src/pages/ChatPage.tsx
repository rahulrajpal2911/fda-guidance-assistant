import React, { useState } from "react";
import type { AuthUser } from "aws-amplify/auth";
import { QuestionForm } from "../components/QuestionForm";
import { AnswerCard } from "../components/AnswerCard";
import { askQuestion, AskResponse } from "../api";

interface ChatPageProps {
  user: AuthUser;
  onSignOut: () => void;
}

const DOCUMENTS = [
  { code: "DOC01", title: "Data Integrity and Compliance With Drug CGMP: Q&A", year: "2018" },
  { code: "DOC02", title: "Part 11, Electronic Records; Electronic Signatures: Scope and Application", year: "2003" },
  { code: "DOC03", title: "Process Validation: General Principles and Practices", year: "2011" },
  { code: "DOC04", title: "Investigating Out-of-Specification (OOS) Test Results, Rev. 1", year: "2022" },
  { code: "DOC05", title: "Contract Manufacturing Arrangements for Drugs: Quality Agreements", year: "2016" },
];

const EXAMPLES = [
  "What are the three stages of process validation?",
  "When may a firm invalidate an OOS test result?",
  "Who should review audit trails, and how often?",
  "What should a quality agreement between owner and contract facility contain?",
];

const STEPS = [
  { title: "Retrieve", text: "Your question is matched against passages from five FDA guidance documents stored in an Amazon Bedrock knowledge base." },
  { title: "Answer", text: "Amazon Nova Lite writes a short answer using only the retrieved passages, treating them as data rather than instructions." },
  { title: "Verify", text: "Every citation is checked against the passages supplied. If an answer cannot be supported, the assistant declines instead of guessing." },
];

export function ChatPage({ user, onSignOut }: ChatPageProps): React.ReactElement {
  const [response, setResponse] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [preset, setPreset] = useState<{ text: string; n: number } | null>(null);

  const displayName = user.signInDetails?.loginId ?? user.username;

  async function handleAsk(question: string): Promise<void> {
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
  }

  return (
    <div className="chat-page">
      <header className="app-header">
        <div className="app-brand">
          <span className="app-logo" aria-hidden="true">FDA</span>
          <h1>FDA Guidance Assistant</h1>
        </div>
        <div className="app-user">
          <span className="app-user-name">Signed in as {displayName}</span>
          <button className="btn-ghost" onClick={onSignOut}>Sign out</button>
        </div>
      </header>

      <section className="hero" aria-label="Welcome">
        <div className="hero-inner">
          <p className="hero-kicker">Welcome</p>
          <h2>Quick, cited answers to pharmaceutical CGMP questions</h2>
          <p className="hero-lead">
            Regulatory guidance is long and spread across many documents. This
            assistant helps students and quality professionals find what the US
            Food and Drug Administration actually says, with a citation to the
            exact passage, so every answer can be checked against the source.
          </p>
          <div className="hero-badges">
            <span>5 FDA guidance documents</span>
            <span>Citations on every answer</span>
            <span>Declines when unsupported</span>
          </div>
        </div>
      </section>

      <div className="layout">
        <main className="main-col">
          <div className="panel">
            <h2 className="panel-title">Your question</h2>
            <p className="disclaimer">
              This tool answers questions using public US FDA guidance documents only.
              It does not provide legal or regulatory advice.
            </p>
            <QuestionForm onSubmit={handleAsk} disabled={loading} preset={preset} />
            <div className="examples" aria-label="Example questions">
              <span className="examples-label">Try an example:</span>
              {EXAMPLES.map((q) => (
                <button
                  key={q}
                  type="button"
                  className="chip"
                  disabled={loading}
                  onClick={() => setPreset((p) => ({ text: q, n: (p?.n ?? 0) + 1 }))}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>

          {loading && (
            <div className="panel status" aria-live="polite">
              <span className="spinner" aria-hidden="true" /> Thinking…
            </div>
          )}
          {error && <p role="alert" className="error panel">{error}</p>}
          {response && <AnswerCard response={response} />}
        </main>

        <aside className="side-col">
          <div className="panel">
            <h2 className="panel-title">How it works</h2>
            <ol className="steps">
              {STEPS.map((s, i) => (
                <li key={s.title}>
                  <span className="step-num">{i + 1}</span>
                  <div>
                    <strong>{s.title}</strong>
                    <p>{s.text}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>

          <div className="panel">
            <h2 className="panel-title">Documents covered</h2>
            <ul className="docs">
              {DOCUMENTS.map((d) => (
                <li key={d.code}>
                  <span className="doc-year">{d.year}</span>
                  <span>{d.title}</span>
                </li>
              ))}
            </ul>
            <p className="note">
              Questions about anything outside these documents are politely declined.
            </p>
          </div>
        </aside>
      </div>

      <footer className="app-footer">
        BCA 6th Semester Project · Retrieval-augmented generation on Amazon Bedrock (ap-south-1)
      </footer>
    </div>
  );
}
