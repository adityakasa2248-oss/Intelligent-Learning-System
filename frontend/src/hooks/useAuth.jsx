import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authAPI } from "../services/api";
import { isSupabaseConfigured, supabase } from "../services/supabase";

const AuthContext = createContext(null);

function requireSupabase() {
  if (!supabase || !isSupabaseConfigured) {
    throw new Error(
      "Supabase Auth is not configured. Please set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY."
    );
  }
  return supabase;
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [passwordRecovery, setPasswordRecovery] = useState(false);

  const syncOrFetchProfile = useCallback(async (activeSession, overrides = {}) => {
    if (!activeSession?.access_token) {
      setUser(null);
      return null;
    }
    try {
      const profile = await authAPI.me();
      setUser(profile);
      return profile;
    } catch {
      const synced = await authAPI.syncProfile(overrides);
      setUser(synced);
      return synced;
    }
  }, []);

  useEffect(() => {
    if (!supabase) {
      setLoading(false);
      return;
    }

    let active = true;

    supabase.auth.getSession().then(async ({ data: { session: initialSession } }) => {
      if (!active) return;
      setSession(initialSession);
      if (initialSession) {
        try {
          await syncOrFetchProfile(initialSession);
        } catch {
          setUser(null);
        }
      } else {
        setUser(null);
      }
      if (active) setLoading(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, nextSession) => {
      if (!active) return;
      setSession(nextSession);
      if (event === "PASSWORD_RECOVERY") {
        setPasswordRecovery(true);
      }
      if (!nextSession) {
        setUser(null);
        setPasswordRecovery(false);
      } else if (event === "SIGNED_IN") {
        syncOrFetchProfile(nextSession).catch(() => {});
      }
    });

    return () => {
      active = false;
      subscription.unsubscribe();
    };
  }, [syncOrFetchProfile]);

  const login = async (email, password) => {
    const client = requireSupabase();
    const { data, error } = await client.auth.signInWithPassword({
      email: email.trim().toLowerCase(),
      password,
    });
    if (error) throw new Error(error.message);
    setSession(data.session);
    return syncOrFetchProfile(data.session);
  };

  const register = async (payload) => {
    const client = requireSupabase();
    const email = payload.email.trim().toLowerCase();
    const metadata = {
      full_name: payload.full_name.trim(),
      role: payload.role,
      grade_level: payload.grade_level?.trim() || "Grade 6-8",
      learning_goal: payload.learning_goal?.trim() || "",
      department: payload.department?.trim() || "Mathematics",
      consent_given: Boolean(payload.consent_given),
    };

    const { data, error } = await client.auth.signUp({
      email,
      password: payload.password,
      options: { data: metadata },
    });
    if (error) throw new Error(error.message);

    // If email confirmation is required, Supabase returns user with session=null
    if (!data.session) {
      return { user: null, needsEmailConfirmation: true, email };
    }

    setSession(data.session);
    const profile = await authAPI.syncProfile(metadata);
    setUser(profile);
    return { user: profile, needsEmailConfirmation: false, email };
  };

  const resetPassword = async (email) => {
    const client = requireSupabase();
    const { error } = await client.auth.resetPasswordForEmail(email.trim().toLowerCase(), {
      redirectTo: `${window.location.origin}/login`,
    });
    if (error) throw new Error(error.message);
  };

  const updatePassword = async (newPassword) => {
    const client = requireSupabase();
    const { error } = await client.auth.updateUser({ password: newPassword });
    if (error) throw new Error(error.message);
    setPasswordRecovery(false);
  };

  const logout = async () => {
    if (supabase) {
      await supabase.auth.signOut();
    }
    setSession(null);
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
        session,
        loading,
        passwordRecovery,
        login,
        register,
        logout,
        resetPassword,
        updatePassword,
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
