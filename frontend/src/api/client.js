import axios from "axios";

// Base URL: in dev, Vite proxies "/api" to the backend. In a built image served
// by nginx, VITE_API_URL can point directly at the API.
const baseURL = import.meta.env.VITE_API_URL || "/api/v1";

const api = axios.create({ baseURL });

// In-memory access token (not persisted) + refresh token in localStorage.
// Keeping the access token out of storage limits XSS token theft; the short-
// lived access token is refreshed transparently using the refresh token.
let accessToken = null;
const REFRESH_KEY = "refresh_token";

export function setTokens({ access, refresh }) {
  accessToken = access ?? accessToken;
  if (refresh !== undefined) {
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
    else localStorage.removeItem(REFRESH_KEY);
  }
}

export function clearTokens() {
  accessToken = null;
  localStorage.removeItem(REFRESH_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
}

export function hasSession() {
  return Boolean(accessToken || getRefreshToken());
}

// Attach the bearer token to every outgoing request.
api.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

// On a 401, try a single transparent refresh, then replay the request.
let refreshing = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const status = error.response?.status;

    if (status === 401 && !original._retry && getRefreshToken()) {
      original._retry = true;
      try {
        refreshing =
          refreshing ||
          axios.post(`${baseURL}/auth/refresh`, {
            refresh_token: getRefreshToken(),
          });
        const { data } = await refreshing;
        refreshing = null;
        setTokens({ access: data.access_token, refresh: data.refresh_token });
        original.headers.Authorization = `Bearer ${data.access_token}`;
        return api(original);
      } catch (refreshErr) {
        refreshing = null;
        clearTokens();
        return Promise.reject(refreshErr);
      }
    }
    return Promise.reject(error);
  }
);

// Normalise the API error envelope { error: { code, message, details } }.
export function errorMessage(err) {
  const env = err?.response?.data?.error;
  if (env?.message) return env.message;
  if (Array.isArray(env?.details) && env.details.length) {
    return env.details.map((d) => d.msg || d.message).join("; ");
  }
  return err?.message || "Something went wrong";
}

export default api;
