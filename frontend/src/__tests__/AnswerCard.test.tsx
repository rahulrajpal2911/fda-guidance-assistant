import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { AnswerCard } from "../components/AnswerCard";
import type { AskResponse } from "../api";

function makeResponse(overrides: Partial<AskResponse> = {}): AskResponse {
  return {
    answer: "Data integrity requires accurate records [1].",
    refused: false,
    sources: [
      {
        title: "Data Integrity Q&A",
        uri: "s3://bucket/data-integrity.pdf",
        page: 5,
        score: 0.92,
      },
    ],
    usage: { input_tokens: 100, output_tokens: 50 },
    ...overrides,
  };
}

describe("AnswerCard", () => {
  it("renders answer text", () => {
    render(<AnswerCard response={makeResponse()} />);
    expect(screen.getByText(/Data integrity requires accurate records/i)).toBeInTheDocument();
  });

  it("renders sources section when present", () => {
    render(<AnswerCard response={makeResponse()} />);
    expect(screen.getByRole("region", { name: /sources/i })).toBeInTheDocument();
    expect(screen.getByText(/Data Integrity Q&A/i)).toBeInTheDocument();
  });

  it("shows page number", () => {
    render(<AnswerCard response={makeResponse()} />);
    expect(screen.getByText(/p\. 5/i)).toBeInTheDocument();
  });

  it("shows relevance score", () => {
    render(<AnswerCard response={makeResponse()} />);
    expect(screen.getByText(/92%/i)).toBeInTheDocument();
  });

  it("renders refused state", () => {
    render(<AnswerCard response={makeResponse({ refused: true, sources: [] })} />);
    // No sources section when refused
    expect(screen.queryByRole("region", { name: /sources/i })).not.toBeInTheDocument();
  });

  it("hides sources section when empty array", () => {
    render(<AnswerCard response={makeResponse({ sources: [] })} />);
    expect(screen.queryByRole("region", { name: /sources/i })).not.toBeInTheDocument();
  });

  it("handles null page number", () => {
    const response = makeResponse({
      sources: [{ title: "Doc", uri: "s3://b/f.pdf", page: null, score: 0.8 }],
    });
    render(<AnswerCard response={response} />);
    expect(screen.queryByText(/p\./i)).not.toBeInTheDocument();
  });

  it("renders source as link", () => {
    render(<AnswerCard response={makeResponse()} />);
    const link = screen.getByRole("link", { name: /Data Integrity Q&A/i });
    expect(link).toHaveAttribute("href", "s3://bucket/data-integrity.pdf");
  });

  it("shows a readable title and FDA link for known corpus files", () => {
    render(<AnswerCard response={makeResponse({ sources: [
      { title: "s3://b/process-validation-2011.pdf", uri: "s3://b/process-validation-2011.pdf", page: 7, score: 0.93 },
    ] })} />);
    const link = screen.getByRole("link", { name: /Process Validation: General Principles/i });
    expect(link).toHaveAttribute("href", "https://www.fda.gov/media/71021/download#page=7");
    expect(screen.queryByText(/s3:\/\//)).not.toBeInTheDocument();
  });
});
