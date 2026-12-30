import { useEffect } from "react";
import { ArrowLeft, ArrowRight } from "lucide-react";
import "./not-found.css";

function CompassDial() {
  return (
    <svg viewBox="0 0 160 160" fill="none">
      <circle cx="80" cy="80" r="76" fill="#fffdf7" stroke="currentColor" strokeWidth="3" />
      <circle cx="80" cy="80" r="69" stroke="#b1bfb2" />
      {Array.from({ length: 60 }, (_, i) => (
        <path
          key={i}
          d={i % 5 ? "M80 14v3" : "M80 14v7"}
          stroke={i % 5 ? "#b1bfb2" : "currentColor"}
          transform={`rotate(${i * 6} 80 80)`}
        />
      ))}
      <g textAnchor="middle" fontSize="15" fontWeight="600" fill="currentColor">
        <text x="80" y="38" fill="#ad4c2c">N</text>
        <text x="129" y="85">E</text>
        <text x="80" y="133">S</text>
        <text x="31" y="85">W</text>
      </g>
      <path d="M80 45v70m-35-35h70M56 56l48 48m0-48-48 48" stroke="#d9e0d9" />
      <g transform="rotate(28 80 80)">
        <path d="M80 25L65 80h30z" fill="#d9754a" />
        <path d="M80 25v55h15z" fill="#b45230" />
        <path d="M80 135L65 80h30z" fill="#54816a" />
        <path d="M80 135V80h15z" fill="currentColor" />
        <circle cx="80" cy="80" r="6" fill="#fffdf7" stroke="currentColor" />
      </g>
    </svg>
  );
}

export function NotFound({ saved = false }: { saved?: boolean }) {
  useEffect(() => {
    const previous = document.title;
    document.title = "TripSathi · 404 Page not found";
    return () => {
      document.title = previous;
    };
  }, []);

  return (
    <section className="wrap not-found">
      <div className="error-code" aria-hidden="true">
        4<CompassDial />4
      </div>
      <h1><span className="sr">404 · </span>Page not found</h1>
      <p>
        {saved
          ? "We couldn’t find this itinerary in your saved trips."
          : "We couldn’t find that page. The link may be out of date or the address may be incorrect."}
      </p>
      <div className="actions">
        <a className="primary" href="/#home"><ArrowLeft /> Back home</a>
        <a className="secondary" href={saved ? "/#saved" : "/#destinations"}>
          {saved ? "Saved trips" : "Explore destinations"} <ArrowRight />
        </a>
      </div>
    </section>
  );
}
