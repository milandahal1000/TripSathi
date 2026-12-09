import { useEffect, useState } from "react";

import { logoutAccount } from "./services/auth.js";
import HomePage from "./pages/HomePage.jsx";
import AuthDialog from "./components/AuthDialog.jsx";

import AdminCatalog from "./pages/AdminCatalog.jsx";

export default function App() {
  const [session, setSession] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [notice, setNotice] = useState("");

  const [adminRoute, setAdminRoute] = useState(window.location.hash === "#admin");
  useEffect(() => {
    const onHashChange = () => setAdminRoute(window.location.hash === "#admin");
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  async function signOut() {
    const token = session?.token;
    setSession(null);
    if (adminRoute) window.location.hash = "home";
    setNotice("");
    try {
      if (token) await logoutAccount(token);
      setNotice("You are signed out.");
    } catch {
      setNotice("Signed out on this device; server sign-out could not be confirmed.");
    }
  }

  if (adminRoute && session?.user.role === "admin") {
    return <AdminCatalog token={session.token} onSignOut={signOut} />;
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
