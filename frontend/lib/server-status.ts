import { create } from "zustand";

/**
 * True while at least one API request has been waiting longer than the
 * "slow" threshold. On the free hosting tier the backend sleeps when idle and
 * the first request after that can take close to a minute; this lets the UI
 * say so instead of looking broken.
 */
interface ServerStatus {
  waking: boolean;
  setWaking: (waking: boolean) => void;
}

export const useServerStatus = create<ServerStatus>((set) => ({
  waking: false,
  setWaking: (waking) => set({ waking }),
}));
