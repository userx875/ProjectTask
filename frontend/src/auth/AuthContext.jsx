import { createContext, useContext, useEffect, useState } from "react";
import api, {
  clearTokens,
  getRefreshToken,
  setTokens,
} from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // On mount, if a refresh token exists, restore the session by fetching /me
  // (the request interceptor will trigger a refresh to mint an access token).
  useEffect(() => {
    async function restore() {
      if (!getRefreshToken()) {
        setLoading(false);
        return;
      }
      try {
        const { data } = await api.get("/users/me");
        setUser(data);
      } catch {
        clearTokens();
      } finally {
        setLoading(false);
      }
    }
    restore();
  }, []);

  async function login(email, password) {
    const { data } = await api.post("/auth/login", { email, password });
    setTokens({ access: data.access_token, refresh: data.refresh_token });
    const me = await api.get("/users/me");
    setUser(me.data);
    return me.data;
  }

  async function register(email, password, fullName) {
    await api.post("/auth/register", {
      email,
      password,
      full_name: fullName || null,
    });
    return login(email, password);
  }

  function logout() {
    clearTokens();
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, isAuthenticated: !!user }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
