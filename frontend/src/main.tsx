const path = location.pathname.replace(/\/$/, "");
if (path === "/admin") {
  document.title = "TripSathi · Admin panel";
  void import("./admin");
} else if (path === "/status") {
  document.title = "TripSathi · System status";
  void import("./status");
} else if (path === "" || path === "/index.html") {
  void import("./planner");
} else {
  void import("./pages").then(({ renderPage }) => renderPage(path));
}
