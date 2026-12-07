import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  isLoading: boolean;
  setUser: (user: User | null) => void;
  setLoading: (v: boolean) => void;
  isAuthenticated: () => boolean;
}

export const useAuth = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      isLoading: true,

      setUser:    (user)    => set({ user, isLoading: false }),
      setLoading: (v)       => set({ isLoading: v }),
      isAuthenticated: ()   => get().user !== null,
    }),
    {
      name: "orderoasis-auth",
      // Only persist the user, not isLoading
      partialize: (s) => ({ user: s.user }),
    }
  )
);
