import { useState } from "react";
import { catalogTags } from "../services/catalogPresentation.js";
import { months } from "../services/preferences.js";

export default function PreferenceFields({ defaults, stops }) {
  const planning = Boolean(stops);
  const available = (month) => !planning || stops.some((stop) => stop.planning_months.includes(month));
  const initialMonth = defaults?.travel_month;
  const [interests, setInterests] = useState(defaults?.interests.join(", ") ?? "");
  return (
    <>
      <div className="preference-fields">
        <label>Minimum budget (NPR)<input type="number" name="min" required min="0" step="0.01" defaultValue={defaults?.budget_min_npr ?? "0"} /></label>
        <label>Maximum budget (NPR)<input type="number" name="max" required min="0" step="0.01" placeholder="e.g. 40000" defaultValue={defaults?.budget_max_npr ?? ""} /></label>
        <label>Trip days<input type="number" name="days" min="1" max={planning ? 31 : 32767} step="1" required defaultValue={defaults?.trip_days ?? "3"} /></label>
        <label>{planning ? "Travel month" : "Travel month (optional)"}<select name="month" required={planning} defaultValue={initialMonth && available(initialMonth) ? initialMonth : ""}>
          <option value="">{planning ? "Choose a month" : "Any month"}</option>
          {months.map((month, i) => <option value={i + 1} key={month} disabled={!available(i + 1)}>{month}</option>)}
        </select></label>
      </div>
      <label>Interests<input name="interests" value={interests} onChange={(e) => setInterests(e.target.value)}
        aria-describedby="interest-help" placeholder="e.g. trekking, nature" /></label>
      <span id="interest-help">Separate tags with commas. Repeat an interest to give it more weight.</span>
      <div className="interest-choices" aria-label="Interest suggestions">
        {catalogTags.map((tag) => <button key={tag} type="button" aria-label={`Add ${tag}`}
          onClick={() => setInterests((current) => [current.trim().replace(/,+$/, ""), tag].filter(Boolean).join(", "))}>{tag} +</button>)}
      </div>
    </>
  );
}
