import { useState } from "react";

import { logoutAccount } from "./services/auth.js";
import HomePage from "./pages/HomePage.jsx";
import AuthDialog from "./components/AuthDialog.jsx";

export default function App() {
  const [session, setSession] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [notice, setNotice] = useState("");

  async function signOut() {
    const token = session?.token;
    setSession(null);
    setNotice("");
    try {
      if (token) await logoutAccount(token);
      setNotice("You are signed out.");
    } catch {
      setNotice("Signed out on this device; server sign-out could not be confirmed.");
    }
  }

  return (
    <>
      <HomePage
        notice={notice}
        onSignIn={() => {
          setNotice("");
          setAuthOpen(true);
        }}
        onSignOut={signOut}
        session={session}
      />
      {authOpen && (
        <AuthDialog
          onAuthenticated={setSession}
          onClose={() => setAuthOpen(false)}
        />
      )}
    </>
  );
}
