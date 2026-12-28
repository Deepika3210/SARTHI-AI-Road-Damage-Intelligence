import React from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function ProtectedRoute({ children, requiredRole }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center' }}>
        <div className="spinner" />
      </div>
    )
  }

  if (!user) {
    return <Navigate to={requiredRole === 'municipal' ? '/municipal/login' : '/login'} replace />
  }

  if (requiredRole && user.role !== requiredRole) {
    return <Navigate to={user.role === 'municipal' ? '/municipal/dashboard' : '/citizen/dashboard'} replace />
  }

  return children
}

