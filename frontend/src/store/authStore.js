import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

export const useAuthStore = create(
  persist(
    (set) => ({
      token: null,
      user: null,
      expiresAt: null,
      setSession: ({ access_token, expires_in, user }) =>
        set({ token: access_token, user, expiresAt: Date.now() + expires_in * 1000 }),
      logout: () => set({ token: null, user: null, expiresAt: null }),
    }),
    {
      name: 'eventcheck-auth',
      storage: createJSONStorage(() => localStorage),
      // Jeton expiré au rechargement de la page => déconnexion
      onRehydrateStorage: () => (state) => {
        if (state?.expiresAt && state.expiresAt < Date.now()) state.logout()
      },
    },
  ),
)
