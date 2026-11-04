import React from "react";
import { useAuthenticator, Authenticator } from "@aws-amplify/ui-react";
import "@aws-amplify/ui-react/styles.css";
import "./styles.css";
import { ChatPage } from "./pages/ChatPage";

function AuthenticatedApp(): React.ReactElement {
  const { signOut, user } = useAuthenticator((ctx: { user: ReturnType<typeof useAuthenticator>["user"] }) => [ctx.user]);
  return <ChatPage user={user} onSignOut={signOut} />;
}

// Accounts are created by an administrator only, so the sign-up tab is hidden.
const authComponents = {
  Header(): React.ReactElement {
    return (
      <div className="login-brand">
        <div className="login-logo" aria-hidden="true">FDA</div>
        <h1>FDA Guidance Assistant</h1>
        <p>Cited answers from public US FDA CGMP guidance documents</p>
      </div>
    );
  },
  Footer(): React.ReactElement {
    return (
      <p className="login-footer">
        Access is by invitation only. Contact the administrator for an account.
        <br />
        Study tool only; not legal or regulatory advice.
      </p>
    );
  },
};

function LoginLayout({ children }: { children: React.ReactNode }): React.ReactElement {
  const { authStatus } = useAuthenticator((ctx) => [ctx.authStatus]);
  if (authStatus === "authenticated") return <>{children}</>;
  return (
    <div className="login-page">
      <header className="login-topbar">
        <span className="login-topbar-title">FDA Guidance Assistant</span>
        <span className="login-topbar-sub">BCA Project · Retrieval-augmented Q&amp;A on Amazon Bedrock</span>
      </header>
      <div className="login-body">
        <section className="login-intro" aria-label="About this tool">
          <h2>Ask questions about FDA guidance, get answers with citations</h2>
          <ul>
            <li>Data integrity and CGMP records</li>
            <li>21 CFR Part 11 scope and application</li>
            <li>Process validation</li>
            <li>Out-of-specification (OOS) investigations</li>
            <li>Contract manufacturing quality agreements</li>
          </ul>
          <p>Every answer cites the guidance passage it came from. Questions outside these documents are declined.</p>
        </section>
        <div className="login-card">{children}</div>
      </div>
    </div>
  );
}

export default function App(): React.ReactElement {
  return (
    <Authenticator.Provider>
      <LoginLayout>
        <Authenticator hideSignUp loginMechanisms={["email"]} components={authComponents}>
          <AuthenticatedApp />
        </Authenticator>
      </LoginLayout>
    </Authenticator.Provider>
  );
}
