import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";

const authState = { authStatus: "unauthenticated", user: { username: "rahul" }, signOut: vi.fn() };

vi.mock("@aws-amplify/ui-react", () => {
  type AuthProps = {
    children: React.ReactNode;
    components: { Header: () => React.ReactElement; Footer: () => React.ReactElement };
  };
  const Authenticator = ({ children, components }: AuthProps) =>
    authState.authStatus === "authenticated" ? (
      <>{children}</>
    ) : (
      <div>
        <components.Header />
        <components.Footer />
      </div>
    );
  Authenticator.Provider = ({ children }: { children: React.ReactNode }) => <>{children}</>;
  return { Authenticator, useAuthenticator: () => authState };
});

vi.mock("@aws-amplify/ui-react/styles.css", () => ({}));

vi.mock("../pages/ChatPage", () => ({
  ChatPage: ({ user }: { user: { username: string } }) => <p>chat page for {user.username}</p>,
}));

import App from "../App";

describe("App", () => {
  beforeEach(() => {
    authState.authStatus = "unauthenticated";
  });

  it("shows the login page with the topic list and invite-only note", () => {
    render(<App />);
    expect(screen.getByText(/Ask questions about FDA guidance/i)).toBeInTheDocument();
    expect(screen.getByText(/Process validation/i)).toBeInTheDocument();
    expect(screen.getByText(/invitation only/i)).toBeInTheDocument();
  });

  it("shows the chat page once the user is signed in", () => {
    authState.authStatus = "authenticated";
    render(<App />);
    expect(screen.getByText("chat page for rahul")).toBeInTheDocument();
    expect(screen.queryByText(/invitation only/i)).not.toBeInTheDocument();
  });
});
