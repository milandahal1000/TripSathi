if (location.pathname === "/status") {
  document.title = "TripSathi · System status";
  void import("./status");
} else {
  void import("./planner");
}
