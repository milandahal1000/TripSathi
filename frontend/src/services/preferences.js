export const months = ["January", "February", "March", "April", "May", "June", "July", "August",
  "September", "October", "November", "December"];

export function readPreferences(form) {
  const values = new FormData(form);
  const month = values.get("month");
  return {
    budget_min_npr: values.get("min"),
    budget_max_npr: values.get("max"),
    trip_days: Number(values.get("days")),
    travel_month: month ? Number(month) : null,
    interests: values.get("interests").split(",").map((tag) => tag.trim()).filter(Boolean),
  };
}
