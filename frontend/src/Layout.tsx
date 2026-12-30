import { useCallback, useRef, useState, type ReactNode } from "react";
import { ArrowUp, ArrowUpRight, Bookmark, Mountain, X } from "lucide-react";
import "@fontsource-variable/dm-sans";
import "@fontsource/instrument-serif/latin-400.css";
import "./style.css";
import "./footer.css";
import { Account, type Access } from "./Account";
import { TripAccount, type SignIn } from "./TripAccount";

function Brand() {
  return (
    <a className="brand" href="/#home">
      <span><Mountain aria-hidden="true" /></span>
      TripSathi
    </a>
  );
}

function Footer({ guide }: { guide: () => void }) {
  return (
    <footer className="site-footer">
      <div className="wrap">
        <div className="footer-links">
          <div className="footer-intro">
            <Brand />
            <p>Plan trips across Nepal from Kathmandu, with daily itineraries and costs in NPR.</p>
          </div>
          <section>
            <h2>Explore</h2>
            <a href="/#destinations">Destinations</a>
            <a href="/#plan">Plan a trip</a>
            <a href="/#saved">Saved trips</a>
          </section>
          <section>
            <h2>TripSathi</h2>
            <a href="/about">About us</a>
            <a href="/contact">Contact us</a>
            <button onClick={guide}>How it works</button>
          </section>
          <button
            className="back-top"
            aria-label="Back to top"
            title="Back to top"
            onClick={() => {
              document.querySelector<HTMLElement>("header .brand")?.focus({ preventScroll: true });
              window.scrollTo(0, 0);
            }}
          >
            <ArrowUp aria-hidden="true" />
          </button>
        </div>
        <div className="footer-base">
          <span>© {new Date().getFullYear()} TripSathi</span>
          <a href="/credits.html" target="_blank" rel="noopener">
            Photo credits <ArrowUpRight aria-hidden="true" />
          </a>
          <a href="/status" target="_blank" rel="noopener">
            System status <ArrowUpRight aria-hidden="true" />
          </a>
        </div>
      </div>
    </footer>
  );
}

export function Layout({
  active,
  children,
  onAccess,
}: {
  active?: "explore" | "plan" | "saved";
  children: ReactNode;
  onAccess?: (role: Access) => void;
}) {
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
        <a className="skip-link" href="#main-content" onClick={(event) => {
          event.preventDefault();
          const main = document.getElementById("main-content");
          main?.focus({ preventScroll: true });
          main?.scrollIntoView();
        }}>
          Skip to content
        </a>
        <div className="wrap bar">
          <Brand />
          <nav aria-label="Primary navigation">
            <a href="/#destinations" aria-current={active === "explore" ? "page" : undefined}>
              Explore
            </a>
            <a href="/#plan" aria-current={active === "plan" ? "page" : undefined}>
              Plan a Trip
            </a>
            {email && (
              <a
                className="saved-nav"
                href="/#saved"
                aria-label="Saved trips"
                aria-current={active === "saved" ? "page" : undefined}
              >
                <Bookmark /> <span>Saved trips</span>
              </a>
            )}
            <Account onAccess={onAccess} onUser={onUser} login={login} />
          </nav>
        </div>
      </header>
      {children}
      <Footer guide={() => dialog.current?.showModal()} />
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
