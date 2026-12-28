import React, { createContext, useContext, useEffect, useState } from 'react'
import { authAPI } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('sarthi_user')
      return saved ? JSON.parse(saved) : null
    } catch {
      return null
    }
  })
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('sarthi_token')))

  useEffect(() => {
    const token = localStorage.getItem('sarthi_token')
    if (!token) {
      setLoading(false)
      return
    }
    authAPI
      .me()
      .then((res) => {
        setUser(res.data)
        localStorage.setItem('sarthi_user', JSON.stringify(res.data))
      })
      .catch(() => {
        localStorage.removeItem('sarthi_token')
        localStorage.removeItem('sarthi_user')
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const saveSession = (token, userData) => {
    localStorage.setItem('sarthi_token', token)
    localStorage.setItem('sarthi_user', JSON.stringify(userData))
    setUser(userData)
  }

  const logout = () => {
    localStorage.removeItem('sarthi_token')
    localStorage.removeItem('sarthi_user')
    setUser(null)
  }

  const refreshUser = async () => {
    const res = await authAPI.me()
    setUser(res.data)
    localStorage.setItem('sarthi_user', JSON.stringify(res.data))
    return res.data
  }

  return (
    <AuthContext.Provider value={{ user, loading, saveSession, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}

