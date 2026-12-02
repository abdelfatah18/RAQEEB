import axios from "axios"

export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/"

const api = axios.create({ baseURL: API_URL })

export function saveSession({ access, refresh }) {
  if (access) localStorage.setItem("access", access)
  if (refresh) localStorage.setItem("refresh", refresh)
}
export function clearSession() {
  localStorage.removeItem("access")
  localStorage.removeItem("refresh")
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access")
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

let refreshing = null

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    const status = error.response?.status
    const isTokenCall = original?.url?.startsWith("token/")
    if (status === 401 && original && !original._retry && !isTokenCall && localStorage.getItem("refresh")) {
      original._retry = true
      try {
        refreshing =
          refreshing ||
          axios
            .post(API_URL + "token/refresh/", { refresh: localStorage.getItem("refresh") })
            .finally(() => { refreshing = null })
        const { data } = await refreshing
        saveSession(data)
        original.headers.Authorization = `Bearer ${data.access}`
        return api(original)
      } catch {
        clearSession()
        window.location.href = "/login"
      }
    }
    return Promise.reject(error)
  }
)

/** Turn a DRF error response into one readable string. */
export function errMsg(err) {
  const d = err?.response?.data
  if (!d) return err?.message || "Error"
  if (typeof d === "string") return d.slice(0, 200)
  if (d.detail) return String(d.detail)
  return Object.entries(d)
    .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(" ") : typeof v === "object" ? JSON.stringify(v) : v}`)
    .join(" | ")
}

export default api
