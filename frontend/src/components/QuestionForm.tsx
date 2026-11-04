import React, { useEffect, useState } from "react";

interface QuestionFormProps {
  onSubmit: (question: string) => void;
  disabled?: boolean;
  /** Text to place in the box, e.g. from an example chip; n changes on every click. */
  preset?: { text: string; n: number } | null;
}

const MAX_CHARS = 1000;

export function QuestionForm({ onSubmit, disabled = false, preset = null }: QuestionFormProps): React.ReactElement {
  const [value, setValue] = useState("");
  const remaining = MAX_CHARS - value.length;

  useEffect(() => {
    if (preset) setValue(preset.text.slice(0, MAX_CHARS));
  }, [preset]);

  function handleSubmit(e: React.FormEvent): void {
    e.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSubmit(trimmed);
  }

  return (
    <form className="question-form" onSubmit={handleSubmit} aria-label="Ask a question">
      <label htmlFor="question-input" className="sr-only">Your question</label>
      <textarea
        id="question-input"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        maxLength={MAX_CHARS}
        rows={4}
        placeholder="Ask about FDA guidance for pharmaceutical manufacturing…"
        disabled={disabled}
        required
      />
      <div className="form-row">
        <span className="char-count" aria-live="polite">{remaining} characters remaining</span>
        <button type="submit" className="btn-primary" disabled={disabled || value.trim().length === 0}>
          Ask
        </button>
      </div>
    </form>
  );
}
