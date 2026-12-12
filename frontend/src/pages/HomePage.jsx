import { useState } from "react";

import Brand from "../components/Brand.jsx";
import DestinationCatalog from "../components/DestinationCatalog.jsx";

const discoverySteps = [
  {
    number: "01",
    title: "Search Nepal",
    description: "Find places by destination name, district or province.",
  },
  {
    number: "02",
    title: "Narrow your options",
    description: "Filter by region, interests and the available budget tiers.",
  },
  {
    number: "03",
    title: "Check the details",
    description: "Review source notes and see which estimates are still unknown.",
  },
];

export default function HomePage({ notice, onSignIn, onSignOut, session }) {
  const [catalogKey, setCatalogKey] = useState(0);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchRequest, setSearchRequest] = useState(null);

  function submitHeroSearch(event) {
    event.preventDefault();
    setSearchRequest((current) => ({
      query: searchQuery.trim(),
      revision: (current?.revision ?? 0) + 1,
    }));
    document.getElementById("destinations")?.scrollIntoView?.({ behavior: "smooth" });
  }

  return (
    <div className="app-shell" id="home">
      <header className="site-header">
        <div className="header-inner">
          <Brand />
          <nav aria-label="Main navigation" className="main-nav">
            <a aria-current="page" href="#home">
              Home
            </a>
            <a href="#destinations">Explore destinations</a>
            <a href="#recommendations">Recommendations</a>
          </nav>
          <div className="header-account">
            {session ? (
              <>
                <a className="header-auth-action" href="#my-trips">My trips</a>
                {session.user.role === "admin" && <a className="header-auth-action" href="#admin">Dashboard</a>}
                <a href="#profile" className="header-auth-action profile-link">
                  <span className="account-greeting">Hi, {session.user.display_name}</span>
                  Profile
                </a>
                <button className="header-auth-action" onClick={() => { setCatalogKey((key) => key + 1); onSignOut(); }} type="button">
                  Sign out
                </button>
              </>
            ) : (
              <button className="header-auth-action" onClick={() => onSignIn()} type="button">
                Sign in
              </button>
            )}
            <a className="header-action" href="#destinations">
              Explore places <span aria-hidden="true">↗</span>
            </a>
          </div>
        </div>
      </header>

      <main>
        <section aria-labelledby="hero-title" className="hero" id="plan">
          <img
            alt="Himalayan peaks and green valleys of Nepal at sunrise"
            className="hero-image"
            fetchPriority="high"
            src="/images/stitch/nepal-hero.jpg"
          />
          <div aria-hidden="true" className="hero-scrim" />
          <div className="hero-copy">
            <p className="eyebrow hero-eyebrow">
              <span aria-hidden="true">✦</span> Explore Nepal your way
            </p>
            <h1 id="hero-title">
              Find your way across all seven provinces of <em>Nepal.</em>
            </h1>
            <p className="hero-description">
              Explore destination details, available budget tiers and source notes for places
              across Nepal.
            </p>
            <form aria-label="Search Nepal destinations" className="hero-search" onSubmit={submitHeroSearch}>
              <label className="sr-only" htmlFor="hero-search">
                Search Nepal destinations
              </label>
              <input
                autoComplete="off"
                id="hero-search"
                maxLength={120}
                onChange={(event) => setSearchQuery(event.target.value)}
                placeholder="Search Pokhara, Lumbini, Rara Lake…"
                type="search"
                value={searchQuery}
              />
              <button className="hero-search-submit" type="submit">
                Search
              </button>
            </form>
            <a className="hero-secondary-action" href="#recommendations">
              Find my recommendations <span aria-hidden="true">→</span>
            </a>
          </div>
          <div className="hero-caption">
            <span>Nepal · 7 provinces</span>
            <strong>Explore Nepal your way</strong>
          </div>
        </section>

        <section aria-labelledby="steps-title" className="steps-section" id="how-it-works">
          <div className="section-heading">
            <div>
              <p className="eyebrow">A clear place to start</p>
              <h2 id="steps-title">Explore with the details in view.</h2>
            </div>
            <p className="section-intro">
              Search the catalog, compare the information available and follow each place back
              to its source notes.
            </p>
          </div>
          <ol className="steps-list">
            {discoverySteps.map((step) => (
              <li className="step-card" key={step.number}>
                <span className="step-number">{step.number}</span>
                <h3>{step.title}</h3>
                <p>{step.description}</p>
              </li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="destinations-title" className="catalog-section" id="destinations">
          <div className="catalog-heading">
            <div>
              <p className="eyebrow">From Koshi to Sudurpashchim</p>
              <h2 id="destinations-title">Explore Nepal destinations</h2>
              <p className="catalog-intro">
                Choose a starting point or add stops to plan your trip. Itinerary stops have confirmed travel months.
              </p>
            </div>
            <span aria-hidden="true" className="catalog-mark">✳</span>
          </div>
          <DestinationCatalog
            key={catalogKey}
            session={session}
            onSignIn={onSignIn}
            onQueryChange={setSearchQuery}
            searchRequest={searchRequest}
          />
        </section>
      </main>

      {notice && <p className="auth-global-notice" role="status">{notice}</p>}

      <footer className="site-footer">
        <Brand />
        <p>Destination discovery for Nepal, with transparent data notes.</p>
        <span>© TripSathi</span>
      </footer>
    </div>
  );
}
