import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authAPI, tokenStorage } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const restoreSession = useCallback(async () => {
    const token = tokenStorage.get();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await authAPI.me();
      setUser(profile);
    } catch {
      tokenStorage.clear();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    restoreSession();
  }, [restoreSession]);

  const login = async (identifier, password) => {
    const res = await authAPI.login({
      email: identifier.trim().toLowerCase(),
      password,
    });
    tokenStorage.set(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload) => {
    const res = await authAPI.register({
      ...payload,
      email: payload.email.trim().toLowerCase(),
      full_name: payload.full_name.trim(),
      consent_given: Boolean(payload.consent_given),
    });
    tokenStorage.set(res.access_token);
    setUser(res.user);
    return { user: res.user, needsEmailConfirmation: false };
  };

  const logout = async () => {
    tokenStorage.clear();
    setUser(null);
  };

  const refreshProfile = async () => {
    const profile = await authAPI.me();
    setUser(profile);
    return profile;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
