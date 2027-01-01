import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export type AccountType = 'company' | 'individual'

type SessionState = {
  accessToken: string | null
  refreshToken: string | null
  companyId: number | null
  // Tipo de la cuenta activa: empresa (todo) o persona física (solo licitaciones).
  accountType: AccountType | null
  setTokens: (access: string, refresh: string) => void
  setCompany: (id: number | null, accountType?: AccountType | null) => void
  setAccountType: (type: AccountType | null) => void
  logout: () => void
}

// Guarda la sesión en localStorage. Se borra al cerrar sesión.
export const useSession = create<SessionState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      companyId: null,
      accountType: null,
      setTokens: (access, refresh) => set({ accessToken: access, refreshToken: refresh }),
      setCompany: (id, accountType) =>
        set((s) => ({ companyId: id, accountType: accountType !== undefined ? accountType : s.accountType })),
      setAccountType: (type) => set({ accountType: type }),
      logout: () => set({ accessToken: null, refreshToken: null, companyId: null, accountType: null }),
    }),
    { name: 'licitaradar-session' },
  ),
)
