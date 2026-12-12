import { apiBaseUrl } from "./destinations.js";

async function requestAuth(path, { method = "GET", body, token } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${apiBaseUrl}/auth/${path}`, {
    method,
    headers,
    ...(body ? { body: JSON.stringify(body) } : {}),
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join(" ")
      : typeof detail === "string"
        ? detail
        : "The account service returned an error.";
    throw new Error(message);
  }
  return payload;
}

export function registerAccount(account) {
  return requestAuth("register", { method: "POST", body: account });
}

export function loginAccount(credentials) {
  return requestAuth("login", { method: "POST", body: credentials });
}

export function getCurrentUser(token) {
  return requestAuth("me", { token });
}

export function logoutAccount(token) {
  return requestAuth("logout", { method: "POST", token });
}

export function googleLogin(credential) {
  return requestAuth("google", { method: "POST", body: { credential } });
}

export function updateProfile(token, body) {
  return requestAuth("me", { method: "PUT", token, body });
}

export function updatePreferences(token, preferences) {
  return requestAuth("me/preferences", { method: "PUT", token, body: { travel_preferences: preferences } });
}

export function changePassword(token, body) {
  return requestAuth("me/password", { method: "PUT", token, body });
}
