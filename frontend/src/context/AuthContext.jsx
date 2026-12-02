import { createContext, useCallback, useContext, useEffect, useState } from "react"
import api, { clearSession, saveSession } from "../api/client"

const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!localStorage.getItem("access"))

  const fetchMe = useCallback(async () => {
    const { data } = await api.get("auth/me/")
    setUser(data)
    return data
  }, [])

  useEffect(() => {
    if (!localStorage.getItem("access")) return
    fetchMe()
      .catch(() => clearSession())
      .finally(() => setLoading(false))
  }, [fetchMe])

  const login = async (username, password) => {
    const { data } = await api.post("token/", { username, password })
    saveSession(data)
    return fetchMe()
  }

  // Registering does NOT log you in: the email must be confirmed first (a link is sent to the inbox).
  const register = async ({ username, email, password, organization_name, language }) => {
    await api.post("auth/register/", { username, email, password, organization_name, language })
  }

  const googleLogin = async (credential, organization_name, language) => {
    const { data } = await api.post("auth/google/", { credential, organization_name, language })
    saveSession(data)
    return fetchMe()
  }

  const logout = () => {
    clearSession()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, googleLogin, logout, refreshUser: fetchMe }}>
      {children}
    </AuthContext.Provider>
  )
}
