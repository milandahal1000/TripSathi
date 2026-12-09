import Brand from "../components/Brand.jsx";
import DestinationCatalog from "../components/DestinationCatalog.jsx";

const planningSteps = [
  {
    number: "01",
    title: "Set your preferences",
    description: "Choose a budget, travel month, trip length and interests.",
  },
  {
    number: "02",
    title: "Compare destinations",
    description: "Review ranked places with clear reasons behind each result.",
  },
  {
    number: "03",
    title: "Shape your itinerary",
    description: "Arrange selected places into a plan that respects your limits.",
  },
];

export default function HomePage({ notice, onSignIn, onSignOut, session }) {
  return (
    <div className="app-shell" id="home">
      <header className="site-header">
        <div className="header-inner">
          <Brand />
          <nav aria-label="Main navigation" className="main-nav">
            <a href="#how-it-works">How it works</a>
            <a href="#destinations">Destinations</a>
          </nav>
          <div className="header-account">
            {session ? (
              <>
                <span className="account-greeting">Hi, {session.user.display_name}</span>
                <button className="header-auth-action" onClick={onSignOut} type="button">
                  Sign out
                </button>
              </>
            ) : (
              <button className="header-auth-action" onClick={onSignIn} type="button">
                Sign in
              </button>
            )}
            <a className="header-action" href="#plan">
            Start planning <span aria-hidden="true">↗</span>
            </a>
          </div>
        </div>
      </header>

      <main>
        <section aria-labelledby="hero-title" className="hero" id="plan">
          <div className="hero-copy">
            <p className="eyebrow"><span /> Nepal, your way</p>
            <h1 aria-label="Find your kind of journey." id="hero-title">
              Find your kind
              <br />
              of <em>journey.</em>
            </h1>
            <p className="hero-description">
              Discover places across Nepal that fit your budget, travel month and
              interests. Build a trip at your own pace.
            </p>
            <a className="primary-action" href="#destinations">
              Explore the possibilities <span aria-hidden="true">→</span>
            </a>
            <p className="hero-note">Made for the way you want to travel.</p>
          </div>
          <div aria-hidden="true" className="hero-art">
            <div className="sun" />
            <div className="mountain mountain-back" />
            <div className="mountain mountain-front" />
            <div className="trail-line" />
            <span className="art-label">NEPAL · 26°N 86°E</span>
          </div>
          <div aria-hidden="true" className="hero-index">
            <span>01</span>
            <span className="index-rule" />
            <span>03</span>
          </div>
        </section>

        <section aria-labelledby="steps-title" className="steps-section" id="how-it-works">
          <div className="section-heading">
            <div>
              <p className="eyebrow">A little more considered</p>
              <h2 id="steps-title">A trip that starts with you.</h2>
            </div>
            <p className="section-intro">
              A clear path from the places you love to a plan you can make your own.
            </p>
          </div>
          <ol className="steps-list">
            {planningSteps.map((step) => (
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
              <p className="eyebrow">The places come first</p>
              <h2 id="destinations-title">Made for Nepal.</h2>
            </div>
            <span aria-hidden="true" className="catalog-spark">✳</span>
          </div>
          <DestinationCatalog />
        </section>
      </main>

      {notice && <p className="auth-global-notice" role="status">{notice}</p>}

      <footer className="site-footer">
        <Brand />
        <p>Thoughtful travel planning for Nepal.</p>
        <span>© TripSathi</span>
      </footer>
    </div>
  );
}
