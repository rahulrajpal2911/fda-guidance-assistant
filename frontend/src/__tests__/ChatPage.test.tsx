import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { ChatPage } from "../pages/ChatPage";
import * as api from "../api";
import type { AuthUser } from "aws-amplify/auth";

vi.mock("../api");

const mockAskQuestion = vi.mocked(api.askQuestion);

function makeUser(): AuthUser {
  return { username: "rahul", userId: "sub-abc" } as AuthUser;
}

function makeResponse(refused = false) {
  return {
    answer: refused ? "Out of scope." : "Data integrity answer [1].",
    refused,
    sources: refused ? [] : [{ title: "Doc", uri: "s3://b/f.pdf", page: 1, score: 0.9 }],
    usage: { input_tokens: 100, output_tokens: 50 },
  };
}

describe("ChatPage", () => {
  beforeEach(() => { vi.clearAllMocks(); });

  it("renders heading and form", () => {
    render(<ChatPage user={makeUser()} onSignOut={vi.fn()} />);
    expect(screen.getByText(/FDA Guidance Assistant/i)).toBeInTheDocument();
    expect(screen.getByRole("textbox")).toBeInTheDocument();
  });

  it("shows username", () => {
    render(<ChatPage user={makeUser()} onSignOut={vi.fn()} />);
    expect(screen.getByText(/rahul/i)).toBeInTheDocument();
  });

  it("calls onSignOut when button clicked", async () => {
    const user = userEvent.setup();
    const onSignOut = vi.fn();
    render(<ChatPage user={makeUser()} onSignOut={onSignOut} />);
    await user.click(screen.getByRole("button", { name: /sign out/i }));
    expect(onSignOut).toHaveBeenCalled();
  });

  it("shows loading state", async () => {
    const user = userEvent.setup();
    let resolve: (v: ReturnType<typeof makeResponse>) => void = () => undefined;
    mockAskQuestion.mockReturnValue(new Promise((r) => { resolve = r; }));
    render(<ChatPage user={makeUser()} onSignOut={vi.fn()} />);
    await user.type(screen.getByRole("textbox"), "What is CGMP?");
    await user.click(screen.getByRole("button", { name: /ask/i }));
    expect(screen.getByText(/thinking/i)).toBeInTheDocument();
    await waitFor(() => { resolve(makeResponse()); });
  });

  it("shows answer after successful request", async () => {
    const user = userEvent.setup();
    mockAskQuestion.mockResolvedValue(makeResponse());
    render(<ChatPage user={makeUser()} onSignOut={vi.fn()} />);
    await user.type(screen.getByRole("textbox"), "What is CGMP?");
    await user.click(screen.getByRole("button", { name: /ask/i }));
    await waitFor(() => {
      expect(screen.getByText(/Data integrity answer/i)).toBeInTheDocument();
    });
  });

  it("shows error on failure", async () => {
    const user = userEvent.setup();
    mockAskQuestion.mockRejectedValue(new Error("Network error"));
    render(<ChatPage user={makeUser()} onSignOut={vi.fn()} />);
    await user.type(screen.getByRole("textbox"), "Q?");
    await user.click(screen.getByRole("button", { name: /ask/i }));
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Network error");
    });
  });

  it("shows refused answer", async () => {
    const user = userEvent.setup();
    mockAskQuestion.mockResolvedValue(makeResponse(true));
    render(<ChatPage user={makeUser()} onSignOut={vi.fn()} />);
    await user.type(screen.getByRole("textbox"), "Who won World Cup?");
    await user.click(screen.getByRole("button", { name: /ask/i }));
    await waitFor(() => {
      expect(screen.getByText(/Out of scope/i)).toBeInTheDocument();
    });
  });

  it("shows disclaimer text", () => {
    render(<ChatPage user={makeUser()} onSignOut={vi.fn()} />);
    expect(screen.getByText(/does not provide legal or regulatory advice/i)).toBeInTheDocument();
  });
});
