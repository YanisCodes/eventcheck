import { create } from 'zustand'

/** Compte les requêtes "lentes" en cours pour afficher le bandeau de cold start. */
export const useServerStore = create((set) => ({
  slowRequests: 0,
  startSlow: () => set((s) => ({ slowRequests: s.slowRequests + 1 })),
  endSlow: () => set((s) => ({ slowRequests: Math.max(0, s.slowRequests - 1) })),
}))
