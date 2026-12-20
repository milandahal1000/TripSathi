import { useRef, useState, type ReactNode } from "react";
import { Mountain, X } from "lucide-react";
import "@fontsource-variable/dm-sans";
import "@fontsource/instrument-serif/latin-400.css";
import "./style.css";
import { Account, type Access } from "./Account";

import { TripAccount } from "./TripAccount";

export function Layout({
  planning,
  children,
  onAccess,
}: {
  planning?: boolean;
  children: ReactNode;
  onAccess?: (role: Access) => void;
}) {
  const [email, setEmail] = useState<string | null>();
  const [saved, markSaved] = useState<string>();
  const login = useRef<() => void>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <TripAccount value={{ email, signIn: () => login.current?.(), saved, markSaved }}>
      <header>
        <div className="wrap bar">
          <a className="brand" href="/#home">
            <span>
              <Mountain aria-hidden="true" />
            </span>
            TripSathi
          </a>
          <nav aria-label="Primary navigation">
            <a href="/#destinations" aria-current={planning === false ? "page" : undefined}>
              Explore
            </a>
            <a href="/#plan" aria-current={planning ? "page" : undefined}>
              Plan a Trip
            </a>
            <Account onAccess={onAccess} onUser={setEmail} login={login} />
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
            Pick interests and add an optional English note for AI matches. Compare with shared interests
            or choose a destination directly.
          </li>
          <li>
            Review your schedule and costs. Sign in to save a trip to your profile, or print a PDF. Confirm times and
            costs before traveling.
          </li>
        </ol>
      </dialog>
    </TripAccount>
  );
}
