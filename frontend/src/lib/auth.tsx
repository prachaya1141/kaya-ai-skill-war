import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, setToken, getToken } from "./api";
import type { User } from "./types";

interface Ctx {
  user: User | null; ready: boolean;
  login: (username: string, pw: string) => Promise<User>;
  quick: (username: string) => Promise<User>;
  logout: () => Promise<void>;
}
const AuthCtx = createContext<Ctx>(null as unknown as Ctx);
export const useAuth = () => useContext(AuthCtx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let live = true;
    (async () => {
      const as = new URLSearchParams(location.search).get("as");
      try {
        if (as) {
          const r = await api.post<{ token: string; user: User }>("/api/login/quick", { username: as });
          setToken(r.token); if (live) setUser(r.user);
        } else if (getToken()) {
          const u = await api.get<User>("/api/me");
          if (live) setUser(u);
        }
      } catch { setToken(null); }
      if (live) setReady(true);
    })();
    return () => { live = false; };
  }, []);

  const finish = (r: { token: string; user: User }) => { setToken(r.token); setUser(r.user); return r.user; };
  const value: Ctx = {
    user, ready,
    login: async (username, password) => finish(await api.post("/api/login", { username, password })),
    quick: async (username) => finish(await api.post("/api/login/quick", { username })),
    logout: async () => { try { await api.post("/api/logout"); } catch { /* ignore */ } setToken(null); setUser(null); },
  };
  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>;
}
