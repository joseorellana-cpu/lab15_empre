// The ONLY Axios instance of the app, and the ONLY place that knows the tokens.
// · The API's base address comes from VITE_API_URL (.env). Only the address goes there: everything in a VITE_
//   variable is packed into the JavaScript the browser downloads, so a secret must never be put there.
// · The JWT pair {access, refresh} is kept here (memory + localStorage for reloads). Components never read it,
//   never log it and never add headers by hand: the request interceptor adds "Authorization: Bearer <access>".
// · Expiry: on a 401 the response interceptor tries ONE refresh (shared by the requests that fail at the same
//   time) and repeats the request; if the refresh fails too, it ends the session (onSessionExpired).
import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
const STORAGE_KEY = "tienda.tokens";

const apiClient = axios.create({
  baseURL: API_URL,
  timeout: 10000,
  headers: { Accept: "application/json" },
});

// A separate instance for the refresh call, so it never goes through the interceptors below.
const refreshClient = axios.create({ baseURL: API_URL, timeout: 10000 });

function readTokens() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(STORAGE_KEY));
    return saved?.access && saved?.refresh ? saved : null;
  } catch {
    return null;
  }
}

let tokens = readTokens();
let refreshing = null;
let onSessionExpired = null;

export function setTokens(next) {
  tokens = next;
  try {
    if (next) window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    else window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // storage blocked: the tokens stay in memory until the tab is closed
  }
}

export function clearTokens() {
  setTokens(null);
}

export function hasTokens() {
  return Boolean(tokens);
}

/** Called when the refresh token is no longer accepted: the app closes the session and goes to the login. */
export function setSessionExpiredHandler(handler) {
  onSessionExpired = handler;
}

apiClient.interceptors.request.use((config) => {
  if (tokens?.access) config.headers.Authorization = `Bearer ${tokens.access}`;
  return config;
});

function refreshAccess() {
  if (!refreshing) {
    refreshing = refreshClient
      .post("/auth/token/refresh/", { refresh: tokens.refresh })
      .then((response) => {
        setTokens({ ...tokens, access: response.data.access });
        return response.data.access;
      })
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const isAuthCall = original?.url?.startsWith("/auth/token");
    if (error.response?.status !== 401 || !tokens?.refresh || isAuthCall || original._retried) {
      return Promise.reject(error);
    }
    original._retried = true;
    try {
      const access = await refreshAccess();
      original.headers.Authorization = `Bearer ${access}`;
      return apiClient(original);
    } catch (refreshError) {
      clearTokens();
      if (onSessionExpired) onSessionExpired();
      return Promise.reject(error);
    }
  }
);

export default apiClient;
