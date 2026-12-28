import { create } from 'zustand'
import { persist } from 'zustand/middleware'

type SessionState = {
  accessToken: string | null
  refreshToken: string | null
  companyId: number | null
  setTokens: (access: string, refresh: string) => void
  setCompany: (id: number | null) => void
  logout: () => void
}

// Guarda la sesión en localStorage. Se borra al cerrar sesión.
export const useSession = create<SessionState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      companyId: null,
      setTokens: (access, refresh) => set({ accessToken: access, refreshToken: refresh }),
      setCompany: (id) => set({ companyId: id }),
      logout: () => set({ accessToken: null, refreshToken: null, companyId: null }),
    }),
    { name: 'licitaradar-session' },
  ),
)
