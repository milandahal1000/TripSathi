if (location.pathname === "/admin" || location.pathname === "/admin/") {
  document.title = "TripSathi · Admin panel";
  void import("./admin");
} else if (location.pathname === "/status") {
  document.title = "TripSathi · System status";
  void import("./status");
} else {
  void import("./planner");
}
