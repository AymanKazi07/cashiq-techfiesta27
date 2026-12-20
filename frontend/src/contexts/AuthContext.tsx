import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "@/services/api";
import { User } from "@/types";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  demoMode: boolean;
  setSession: (token: string, user: User, demoMode?: boolean) => void;
  refreshUser: () => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthCtx>({
  user: null,
  loading: true,
  demoMode: true,
  setSession: () => {},
  refreshUser: async () => {},
  logout: () => {},
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [demoMode, setDemoMode] = useState(true);

  const refreshUser = async () => {
    const token = localStorage.getItem("cashiq_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get("/auth/me");
      setUser(data);
    } catch {
      localStorage.removeItem("cashiq_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const setSession = (token: string, u: User, isDemo = true) => {
    localStorage.setItem("cashiq_token", token);
    setUser(u);
    setDemoMode(isDemo);
  };

  const logout = () => {
    localStorage.removeItem("cashiq_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, demoMode, setSession, refreshUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
