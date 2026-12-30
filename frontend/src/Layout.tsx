import { useCallback, useRef, useState, type ReactNode } from "react";
import { Bookmark, Mountain, X } from "lucide-react";
import "@fontsource-variable/dm-sans";
import "@fontsource/instrument-serif/latin-400.css";
import "./style.css";
import { Account, type Access } from "./Account";
import { TripAccount, type SignIn } from "./TripAccount";

export function Layout({
  planning,
  children,
  onAccess,
}: {
  planning?: boolean;
  children: ReactNode;
  onAccess?: (role: Access) => void;
}) {
  const viewingSaved = location.hash.startsWith("#saved");
  const [email, setEmail] = useState<string | null>();
  const [saved, markSaved] = useState<string>();
  const onUser = useCallback((next: string | null) => {
    if (!next) markSaved(undefined);
    setEmail(next);
  }, []);
  const login = useRef<SignIn>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <TripAccount value={{ email, signIn: (after) => login.current?.(after), saved, markSaved }}>
      <header>
        <a className="skip-link" href="#main-content">
          Skip to content
        </a>
        <div className="wrap bar">
          <a className="brand" href="/#home">
            <span>
              <Mountain aria-hidden="true" />
            </span>
            TripSathi
          </a>
          <nav aria-label="Primary navigation">
            <a
              href="/#destinations"
              aria-current={planning === false && !viewingSaved ? "page" : undefined}
            >
              Explore
            </a>
            <a href="/#plan" aria-current={planning ? "page" : undefined}>
              Plan a Trip
            </a>
            {email && (
              <a
                className="saved-nav"
                href="/#saved"
                aria-label="Saved trips"
                aria-current={viewingSaved ? "page" : undefined}
              >
                <Bookmark /> <span>Saved trips</span>
              </a>
            )}
            <Account onAccess={onAccess} onUser={onUser} login={login} />
          </nav>
        </div>
      </header>
      {children}
      <footer>
        <div className="wrap bar">
          <p>TripSathi · Travel in Nepal · Prices in NPR</p>
          <div className="actions">
            <button onClick={() => dialog.current?.showModal()}>How it works</button>
            <a href="/credits.html" target="_blank" rel="noopener">
              Photo credits
            </a>
            <a href="/status" target="_blank" rel="noopener">
              System status
            </a>
          </div>
        </div>
      </footer>
      <dialog ref={dialog} aria-labelledby="guide">
        <button className="close" aria-label="Close" onClick={() => dialog.current?.close()}>
          <X />
        </button>
        <h2 id="guide">How it works</h2>
        <ol>
          <li>
            Explore the catalog or start with your trip length, party size and total budget from
            Kathmandu.
          </li>
          <li>
            Pick interests and add an optional English note. Best Match considers your itinerary and
            budget. Compare AI Match and Shared Interests or choose a destination directly.
          </li>
          <li>
            Simulated estimates use assumed rates or capacities. Best Match gives these less weight. Only
            complete estimates without simulations can earn a Within budget label.
          </li>
          <li>
            Review your schedule and costs. Choose Save plan to keep the itinerary in Saved trips, or
            print a PDF. Confirm times and costs before traveling.
          </li>
        </ol>
      </dialog>
    </TripAccount>
  );
}
