import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { hasTokens } from "../services/apiClient";
import authService from "../services/authService";

const USER_KEY = "tienda.user";
const AuthContext = createContext(null);

// The context keeps only WHO is inside (to show the name and decide screens). The tokens live in apiClient.
function readUser() {
  try {
    const user = JSON.parse(window.localStorage.getItem(USER_KEY));
    return user && hasTokens() ? user : null;
  } catch {
    return null;
  }
}

function saveUser(user) {
  try {
    if (user) window.localStorage.setItem(USER_KEY, JSON.stringify(user));
    else window.localStorage.removeItem(USER_KEY);
  } catch {
    // storage blocked
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(readUser);

  const login = useCallback(async (username, password) => {
    const next = await authService.login(username, password);
    saveUser(next);
    setUser(next);
    return next;
  }, []);

  const logout = useCallback(() => {
    authService.logout();
    saveUser(null);
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, isAuthenticated: Boolean(user), login, logout }), [user, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
