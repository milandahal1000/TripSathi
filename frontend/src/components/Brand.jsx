export default function Brand({ admin = false }) {
  return (
    <a aria-label="TripSathi home" className="brand" href="#home">
      <span aria-hidden="true" className="brand-mark">
        <svg fill="none" viewBox="0 0 24 24">
          <path d="m3 18 6-8 4 5 3-4 5 7H3Z" />
          <path d="m7 18 5-7 2 3" />
        </svg>
      </span>
      <span className="brand-copy">
        <span className="brand-name">TripSathi{admin && " Admin"}</span>
        <span className="brand-tagline">{admin ? "Tourism Data Console" : "Explore Nepal Your Way"}</span>
      </span>
    </a>
  );
}
