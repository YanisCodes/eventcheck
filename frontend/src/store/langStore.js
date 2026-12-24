import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

export const LANGS = { fr: { dir: 'ltr', locale: 'fr-FR' }, ar: { dir: 'rtl', locale: 'ar-DZ' } }

export const useLangStore = create(
  persist(
    (set) => ({
      lang: 'fr',
      setLang: (lang) => set({ lang: LANGS[lang] ? lang : 'fr' }),
      toggle: () => set((s) => ({ lang: s.lang === 'fr' ? 'ar' : 'fr' })),
    }),
    { name: 'eventcheck-lang', storage: createJSONStorage(() => localStorage) },
  ),
)
