import { lazy, Suspense, useEffect, useRef } from "react";

const ItineraryMap = lazy(() => import("./ItineraryMap.jsx"));
const npr = (value) => `NPR ${Number(value).toLocaleString("en-NP")}`;
const km = (metres) =>
  `${(metres / 1000).toLocaleString("en-NP", { maximumFractionDigits: 2 })} km`;

export default function ItineraryView({ plan, startName }) {
  const heading = useRef(null);
  useEffect(() => {
    heading.current?.focus();
  }, [plan]);
  let start = startName;
  return (
    <section className="generated-trip" aria-label="Generated itinerary">
      <div className="match-heading">
        <h2 tabIndex={-1} ref={heading}>
          Your itinerary
        </h2>
        <p>
          {
            {
              complete: "All selected stops fit.",
              partial: "Some selected stops fit.",
              infeasible: "No selected stop fits this plan.",
            }[plan.status]
          }
        </p>
      </div>
      <div className="trip-columns">
        <div className="trip-days">
          {plan.days.map((day) => {
            const origin = start;
            if (day.stops.length) start = day.stops.at(-1).name;
            return (
              <article className="trip-panel" key={day.number}>
                <h3>Day {day.number}</h3>
                <p>Start at {origin}</p>
                {day.stops.length ? (
                  <ol>
                    {day.stops.map((stop) => (
                      <li key={stop.destination_id}>
                        <strong>{stop.name}</strong>
                        <p>
                          {stop.travel_minutes} min driving · {km(stop.distance_metres)} ·{" "}
                          {stop.visit_minutes} min visiting (
                          {stop.duration_source === "traveler"
                            ? "your estimate"
                            : "catalog estimate"}
                          )
                        </p>
                      </li>
                    ))}
                  </ol>
                ) : (
                  <p>No stops scheduled.</p>
                )}
                <p>
                  {day.travel_minutes + day.visit_minutes} / {plan.daily_limit_minutes} min used ·{" "}
                  {npr(day.estimated_cost_npr)} allowance
                </p>
              </article>
            );
          })}
        </div>
        <aside className="trip-side">
          <section className="trip-panel">
            <h3>Estimated expenses</h3>
            <p>
              <strong>{npr(plan.estimated_total_npr)}</strong> for {plan.days.length}{" "}
              {plan.days.length === 1 ? "day" : "days"} · Original budget{" "}
              {npr(plan.original_budget_npr)}
            </p>
            {Number(plan.estimated_total_npr) > Number(plan.original_budget_npr) && (
              <p className="trip-over-budget">
                Allowance exceeds the budget by{" "}
                {npr(Number(plan.estimated_total_npr) - Number(plan.original_budget_npr))}.
              </p>
            )}
            <p>
              {npr(plan.days[0].estimated_cost_npr)} per day. {plan.expense_assumption}
            </p>
            <p>
              {plan.total_travel_minutes} min driving · {km(plan.total_distance_metres)} ·{" "}
              {plan.total_visit_minutes} min visiting
            </p>
          </section>
          {plan.unassigned.length > 0 && (
            <section className="trip-panel">
              <h3>Unscheduled stops</h3>
              <ul>
                {plan.unassigned.map((item) => (
                  <li key={item.destination_id}>
                    <strong>{item.name || item.destination_id}</strong> · {item.reason}
                  </li>
                ))}
              </ul>
            </section>
          )}
          <section className="trip-panel">
            <h3>Route map</h3>
            {plan.routing_messages.map((message) => (
              <p role="status" key={message}>
                {message}
              </p>
            ))}
            <Suspense fallback={<p>Loading map…</p>}>
              <ItineraryMap days={plan.days} />
            </Suspense>
          </section>
        </aside>
      </div>
    </section>
  );
}
