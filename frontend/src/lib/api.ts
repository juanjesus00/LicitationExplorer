import axios from 'axios'
import { useSession } from './session'

// Cliente HTTP único. Envía el token y la empresa activa en cada llamada.
export const api = axios.create({ baseURL: '/api/v1' })

api.interceptors.request.use((config) => {
  const { accessToken, companyId } = useSession.getState()
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
  if (companyId) config.headers['X-Company-Id'] = String(companyId)
  return config
})

// Convierte el error del backend ({ error: { message } }) en texto.
export function errorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { error?: { message?: string }; detail?: string } | undefined
    return data?.error?.message ?? data?.detail ?? 'Error de conexión con el servidor.'
  }
  return 'Ha ocurrido un error.'
}
