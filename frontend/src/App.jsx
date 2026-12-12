import { useEffect, useState } from "react";

import { logoutAccount } from "./services/auth.js";
import HomePage from "./pages/HomePage.jsx";
import AuthDialog from "./components/AuthDialog.jsx";

import SavedTrips from "./pages/SavedTrips.jsx";
import Recommendations from "./pages/Recommendations.jsx";
import Profile from "./pages/Profile.jsx";
import AdminCatalog from "./pages/AdminCatalog.jsx";

export default function App() {
  const [session, setSession] = useState(null);
  const [authDialog, setAuthDialog] = useState(null);
  const [notice, setNotice] = useState("");

  const [route, setRoute] = useState(window.location.hash);
  useEffect(() => {
    const onHashChange = () => setRoute(window.location.hash);
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const savedRoute = /^#my-trips(?:\/(\d+))?$/.exec(route);

  function signIn(afterSignIn) {
    setNotice("");
    setAuthDialog({ afterSignIn });
  }

  async function signOut() {
    const token = session?.token;
    setSession(null);
    if (route === "#profile" || route === "#admin" || route === "#recommendations" || savedRoute) window.location.hash = "home";
    setNotice("");
    try {
      if (token) await logoutAccount(token);
      setNotice("You are signed out.");
    } catch {
      setNotice("Signed out on this device; server sign-out could not be confirmed.");
    }
  }

  if (route === "#profile" && session) {
    return <Profile session={session} onSignOut={signOut}
      onSaved={(user) => setSession((current) => current?.token === session.token ? { ...current, user } : current)}
      onPasswordChanged={() => {
        setSession(null);
        setNotice("Password changed. Sign in again with your new password.");
        window.location.hash = "home";
      }}
    />;
  }

  if (route === "#admin" && session?.user.role === "admin") {
    return <AdminCatalog user={session.user} token={session.token} onSignOut={signOut} />;
  }

  return (
    <>
      {savedRoute ? <SavedTrips key={`${session?.user.id ?? "guest"}-${route}`} session={session}
        tripId={savedRoute[1]} onSignIn={() => signIn()} onSignOut={signOut}/> : route === "#recommendations" ? (
        <Recommendations session={session} onSignIn={() => signIn()} onSignOut={signOut} />
      ) : <HomePage
        notice={notice}
        onSignIn={signIn}
        onSignOut={signOut}
        session={session}
      />}
      {authDialog && (
        <AuthDialog
          onAuthenticated={(next) => {
            setSession(next);
            authDialog.afterSignIn?.();
          }}
          onClose={() => setAuthDialog(null)}
        />
      )}
    </>
  );
}
