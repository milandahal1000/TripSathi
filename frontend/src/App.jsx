import { useEffect, useState } from "react";

import { logoutAccount } from "./services/auth.js";
import HomePage from "./pages/HomePage.jsx";
import AuthDialog from "./components/AuthDialog.jsx";

import SavedTrips from "./pages/SavedTrips.jsx";
import Recommendations from "./pages/Recommendations.jsx";
import AdminCatalog from "./pages/AdminCatalog.jsx";

export default function App() {
  const [session, setSession] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [notice, setNotice] = useState("");

  const [route, setRoute] = useState(window.location.hash);
  useEffect(() => {
    const onHashChange = () => setRoute(window.location.hash);
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const savedRoute = /^#my-trips(?:\/(\d+))?$/.exec(route);

  async function signOut() {
    const token = session?.token;
    setSession(null);
    if (route === "#admin" || route === "#recommendations" || savedRoute) window.location.hash = "home";
    setNotice("");
    try {
      if (token) await logoutAccount(token);
      setNotice("You are signed out.");
    } catch {
      setNotice("Signed out on this device; server sign-out could not be confirmed.");
    }
  }

  if (route === "#admin" && session?.user.role === "admin") {
    return <AdminCatalog token={session.token} onSignOut={signOut} />;
  }

  return (
    <>
      {savedRoute ? <SavedTrips key={`${session?.user.id ?? "guest"}-${route}`} session={session}
        tripId={savedRoute[1]} onSignIn={() => setAuthOpen(true)} onSignOut={signOut}/> : route === "#recommendations" ? (
        <Recommendations session={session} onSignIn={() => setAuthOpen(true)} onSignOut={signOut} />
      ) : <HomePage
        notice={notice}
        onSignIn={() => {
          setNotice("");
          setAuthOpen(true);
        }}
        onSignOut={signOut}
        session={session}
      />}
      {authOpen && (
        <AuthDialog
          onAuthenticated={setSession}
          onClose={() => setAuthOpen(false)}
        />
      )}
    </>
  );
}
