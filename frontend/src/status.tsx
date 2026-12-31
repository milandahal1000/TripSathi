import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Layout } from "./Layout";
import { apiTimeout } from "./api";

const states = {
  checking: {
    message: "Checking the planner and travel data…",
    api: "Checking",
    database: "Checking",
  },
  ready: {
    message: "Both services are connected.",
    api: "Reachable",
    database: "Connected",
  },
  "database-down": {
    message: "Trip data is temporarily unavailable. Try again in a few minutes.",
    api: "Reachable",
    database: "Unavailable",
  },
  "api-down": {
    message: "We couldn’t reach TripSathi. Check your connection and try again.",
    api: "Unreachable",
    database: "Not checked",
  },
};

function App() {
  const [status, setStatus] = useState<keyof typeof states>("checking");

  async function check() {
    setStatus("checking");
    try {
      const response = await fetch("/api/health", { signal: AbortSignal.timeout(apiTimeout) });
      const data = await response.json();
      if (data.api === "ok" && response.ok && data.database === "ok") {
        setStatus("ready");
      } else if (data.api === "ok" && response.status === 503 && data.database === "unavailable") {
        setStatus("database-down");
      } else {
        setStatus("api-down");
      }
    } catch {
      setStatus("api-down");
    }
  }

  useEffect(() => {
    void check();
  }, []);

  const checking = status === "checking";
  const { message, api, database } = states[status];

  return (
    <Layout>
      <main className="wrap page status" id="main-content" tabIndex={-1}>
        <section className="panel" aria-labelledby="title">
          <div className="eyebrow">TripSathi services</div>
          <h1 id="title">System status</h1>
          <div role="status">
            <p>{message}</p>
            <div className="row">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <rect x="3" y="4" width="18" height="7" rx="2" />
                <rect x="3" y="13" width="18" height="7" rx="2" />
                <path d="M7 7.5h1M7 16.5h1" />
              </svg>
              Trip planner
              <span className={checking ? "" : status === "api-down" ? "error" : "ok"}>{api}</span>
            </div>
            <div className="row">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <ellipse cx="12" cy="5" rx="8" ry="3" />
                <path d="M4 5v14a8 3 0 0 0 16 0V5M4 12a8 3 0 0 0 16 0" />
              </svg>
              Travel data
              <span className={status === "ready" ? "ok" : status === "database-down" ? "error" : ""}>
                {database}
              </span>
            </div>
          </div>
          <button className="primary" disabled={checking} onClick={check}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M20 11a8 8 0 1 0-2 6M20 5v6h-6" />
            </svg>
            {checking ? "Checking…" : "Check again"}
          </button>
        </section>
      </main>
    </Layout>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
