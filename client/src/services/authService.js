// Login and identity against /api/auth/. The tokens go straight to apiClient (setTokens): nobody else sees them.
import apiClient, { clearTokens, setTokens } from "./apiClient";

const authService = {
  /** POST /auth/token/ {username, password} -> stores {access, refresh} and returns the user */
  login: async (username, password) => {
    const { data } = await apiClient.post("/auth/token/", { username, password });
    setTokens({ access: data.access, refresh: data.refresh });
    return data.user;
  },
  /** GET /auth/me/ -> the user behind the current access token */
  me: () => apiClient.get("/auth/me/").then((r) => r.data),
  /** With JWT the server keeps no session: logging out is forgetting the tokens. */
  logout: () => clearTokens(),
};

export default authService;
