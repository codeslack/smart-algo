import { useState } from "react";

export function useAuth() {
  const [token, setToken] = useState<string | null>(
    localStorage.getItem("authToken")
  );

  const login = (newToken: string) => {
    localStorage.setItem("authToken", newToken);
    setToken(newToken);
  };

  const logout = () => {
    localStorage.removeItem("authToken");
    setToken(null);
  };

  return { token, login, logout, isAuthenticated: !!token };
}
