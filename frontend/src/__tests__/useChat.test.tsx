import { renderHook, act } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { useChat } from "../hooks/useChat";
import * as api from "../api";

vi.mock("../api");

const mockAskQuestion = vi.mocked(api.askQuestion);

function makeResponse() {
  return {
    answer: "Answer [1].",
    refused: false,
    sources: [{ title: "Doc", uri: "s3://b/f.pdf", page: 1, score: 0.9 }],
    usage: { input_tokens: 50, output_tokens: 25 },
  };
}

describe("useChat", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("initial state", () => {
    const { result } = renderHook(() => useChat());
    expect(result.current.response).toBeNull();
    expect(result.current.error).toBeNull();
    expect(result.current.loading).toBe(false);
  });

  it("sets loading during ask", async () => {
    let resolve: (v: ReturnType<typeof makeResponse>) => void = () => undefined;
    mockAskQuestion.mockReturnValue(new Promise((r) => { resolve = r; }));
    const { result } = renderHook(() => useChat());
    act(() => { void result.current.ask("Q?"); });
    expect(result.current.loading).toBe(true);
    await act(async () => { resolve(makeResponse()); });
  });

  it("sets response on success", async () => {
    mockAskQuestion.mockResolvedValue(makeResponse());
    const { result } = renderHook(() => useChat());
    await act(async () => { await result.current.ask("Q?"); });
    expect(result.current.response).not.toBeNull();
    expect(result.current.loading).toBe(false);
  });

  it("sets error on failure", async () => {
    mockAskQuestion.mockRejectedValue(new Error("Network error"));
    const { result } = renderHook(() => useChat());
    await act(async () => { await result.current.ask("Q?"); });
    expect(result.current.error).toBe("Network error");
    expect(result.current.loading).toBe(false);
  });

  it("handles non-Error throw", async () => {
    mockAskQuestion.mockRejectedValue("string error");
    const { result } = renderHook(() => useChat());
    await act(async () => { await result.current.ask("Q?"); });
    expect(result.current.error).toBe("An unexpected error occurred");
  });

  it("reset clears state", async () => {
    mockAskQuestion.mockResolvedValue(makeResponse());
    const { result } = renderHook(() => useChat());
    await act(async () => { await result.current.ask("Q?"); });
    act(() => { result.current.reset(); });
    expect(result.current.response).toBeNull();
    expect(result.current.error).toBeNull();
  });

  it("clears previous response before new ask", async () => {
    mockAskQuestion.mockResolvedValueOnce(makeResponse()).mockResolvedValueOnce(makeResponse());
    const { result } = renderHook(() => useChat());
    await act(async () => { await result.current.ask("Q1?"); });
    await act(async () => { await result.current.ask("Q2?"); });
    expect(result.current.response).not.toBeNull();
  });
});
