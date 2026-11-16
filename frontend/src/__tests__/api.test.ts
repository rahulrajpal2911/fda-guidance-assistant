import { describe, it, expect, vi, beforeEach } from "vitest";
import * as amplifyAuth from "aws-amplify/auth";

vi.mock("aws-amplify/auth");

const mockFetchAuthSession = vi.mocked(amplifyAuth.fetchAuthSession);

beforeEach(() => {
  vi.clearAllMocks();
  // Default: return a mock session with a token
  mockFetchAuthSession.mockResolvedValue({
    tokens: {
      idToken: { toString: () => "mock-id-token" },
      accessToken: { toString: () => "mock-access-token" },
    },
  } as unknown as Awaited<ReturnType<typeof amplifyAuth.fetchAuthSession>>);
});

describe("api module", () => {
  it("askQuestion sends POST with Authorization header", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ answer: "A", refused: false, sources: [], usage: { input_tokens: 1, output_tokens: 1 } }),
    });
    vi.stubGlobal("fetch", mockFetch);

    const { askQuestion } = await import("../api");
    await askQuestion("What is CGMP?");

    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/ask"),
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({ Authorization: "mock-id-token" }),
      })
    );
    vi.unstubAllGlobals();
  });

  it("askQuestion throws on non-ok response", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      text: () => Promise.resolve("Internal Server Error"),
    });
    vi.stubGlobal("fetch", mockFetch);

    const { askQuestion } = await import("../api");
    await expect(askQuestion("Q?")).rejects.toThrow("API error 500");
    vi.unstubAllGlobals();
  });

  it("askQuestion uses empty token when session has no tokens", async () => {
    mockFetchAuthSession.mockResolvedValue({} as unknown as Awaited<ReturnType<typeof amplifyAuth.fetchAuthSession>>);
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ answer: "A", refused: false, sources: [], usage: { input_tokens: 1, output_tokens: 1 } }),
    });
    vi.stubGlobal("fetch", mockFetch);

    const { askQuestion } = await import("../api");
    await askQuestion("Q?");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        headers: expect.objectContaining({ Authorization: "" }),
      })
    );
    vi.unstubAllGlobals();
  });

  it("submitFeedback sends POST request", async () => {
    const mockFetch = vi.fn().mockResolvedValue({ ok: true });
    vi.stubGlobal("fetch", mockFetch);

    const { submitFeedback } = await import("../api");
    await submitFeedback("Q?", "helpful");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/ask"),
      expect.objectContaining({ method: "POST" })
    );
    vi.unstubAllGlobals();
  });
});
