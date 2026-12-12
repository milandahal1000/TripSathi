import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import Profile from "./Profile.jsx";
import Recommendations from "./Recommendations.jsx";

const user = { display_name: "Asha", email: "asha@example.test", has_password: true };
const session = { token: "token", user };
const change = (input, value) => fireEvent.change(input, { target: { value } });
afterEach(() => vi.unstubAllGlobals());

it("confirms changes to login details and handles a duplicate contact", async () => {
  const fetch = vi.fn().mockResolvedValue({ ok: false, json: async () => ({ detail: "Already registered" }) });
  vi.stubGlobal("fetch", fetch);
  render(<Profile session={session} />);
  const info = within(screen.getByRole("form", { name: "Personal info" }));
  expect(info.queryByLabelText("Current password")).toBeNull();
  change(info.getByLabelText("Phone number"), "+9779812345678");
  change(info.getByLabelText("Current password"), "Trail#42");
  fireEvent.click(info.getByText("Save personal info"));
  expect((await screen.findByRole("alert")).textContent).toBe("Already registered");
  expect(fetch.mock.calls[0][1].headers.Authorization).toBe("Bearer token");
});

it("keeps Google-only login details read-only", () => {
  render(<Profile session={{ user: { ...user, google_linked: true, has_password: false } }} />);
  expect(screen.getByLabelText("Email address").readOnly).toBe(true);
  expect(screen.getByLabelText("Phone number").readOnly).toBe(true);
  expect(screen.queryByLabelText("New password")).toBeNull();
});

it("opens recommendations with saved preferences and allows clearing defaults", async () => {
  const onSaved = vi.fn();
  const fetch = vi.fn(async (_, { body }) => ({ ok: true, json: async () => ({ ...user, ...JSON.parse(body) }) }));
  vi.stubGlobal("fetch", fetch);
  const { rerender } = render(<Profile session={session} onSaved={onSaved} />);
  change(screen.getByLabelText("Maximum budget (NPR)"), "34000");
  const add = screen.getByRole("button", { name: "Add nature" });
  fireEvent.click(add);
  fireEvent.click(add);
  fireEvent.click(screen.getByText("Save preferences"));
  await screen.findByText("Travel preferences saved.");
  const saved = { ...session, user: onSaved.mock.calls[0][0] };
  rerender(<Recommendations session={saved} />);
  expect(screen.getByLabelText("Maximum budget (NPR)").value).toBe("34000");
  expect(screen.getByLabelText("Interests").value).toBe("nature, nature");
  expect(screen.getByLabelText("Travel month (optional)").value).toBe("");
  rerender(<Profile session={saved} onSaved={onSaved} />);
  fireEvent.click(screen.getByText("Clear preferences"));
  await screen.findByText("Travel preferences cleared.");
  expect(onSaved.mock.calls[1][0].travel_preferences).toBeNull();
});

it("checks confirmation before sending a new password", async () => {
  const onPasswordChanged = vi.fn();
  const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => null });
  vi.stubGlobal("fetch", fetch);
  render(<Profile session={session} onPasswordChanged={onPasswordChanged} />);
  change(screen.getByLabelText("Current password"), "Trail#42");
  change(screen.getByLabelText("New password"), "Trail#43");
  change(screen.getByLabelText("Confirm new password"), "Trail#44");
  fireEvent.click(screen.getByText("Change password"));
  await screen.findByText("The new passwords do not match.");
  expect(fetch).not.toHaveBeenCalled();
  change(screen.getByLabelText("Confirm new password"), "Trail#43");
  fireEvent.click(screen.getByText("Change password"));
  await vi.waitFor(() => expect(onPasswordChanged).toHaveBeenCalledOnce());
});
