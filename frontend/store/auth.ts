import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  isLoading: boolean;
  /** True once the saved login state has been read from the browser's storage. */
  hasHydrated: boolean;
  setUser: (user: User | null) => void;
  setLoading: (v: boolean) => void;
  isAuthenticated: () => boolean;
}

export const useAuth = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      isLoading: true,
      hasHydrated: false,

      setUser:    (user)    => set({ user, isLoading: false }),
      setLoading: (v)       => set({ isLoading: v }),
      isAuthenticated: ()   => get().user !== null,
    }),
    {
      name: "orderoasis-auth",
      // Only persist the user, not isLoading
      partialize: (s) => ({ user: s.user }),
      // Read from storage after the first paint (see StoreHydrator), so the first
      // client render matches the server HTML. Pages that redirect logged-out
      // visitors must wait for `hasHydrated` before deciding.
      skipHydration: true,
      onRehydrateStorage: () => () => {
        useAuth.setState({ hasHydrated: true });
      },
    }
  )
);
