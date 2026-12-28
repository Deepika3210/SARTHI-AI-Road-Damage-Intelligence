import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LogIn } from 'lucide-react'
import { authAPI } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'

export default function CitizenLoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { saveSession } = useAuth()
  const { notify } = useToast()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await authAPI.login({ email, password, expected_role: 'citizen' })
      saveSession(res.data.access_token, res.data.user)
      notify(`Welcome back, ${res.data.user.full_name}`, 'success')
      navigate('/citizen/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 20 }}>
      <div className="card" style={{ width: '100%', maxWidth: 430 }}>
        <Link to="/" style={{ fontSize: '0.82rem', color: 'var(--teal)' }}>
          &larr; Back to SARTHI AI Home
        </Link>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 800, marginTop: 10 }}>Citizen Login</h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: 18 }}>
          Sign in to report road damage and track municipal repairs.
        </p>

        {error && (
          <div className="alert alert-danger" style={{ marginBottom: 14 }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input
              type="email"
              className="form-control"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="citizen@sarthi.ai"
            />
          </div>
          <div className="form-group">
            <label className="form-label">Password</label>
            <input
              type="password"
              className="form-control"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
            />
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
            <LogIn size={16} />
            {loading ? 'Signing In...' : 'Sign In as Citizen'}
          </button>
        </form>

        <button
          type="button"
          className="btn btn-outline btn-sm"
          style={{ width: '100%', marginTop: 10 }}
          onClick={() => {
            setEmail('citizen@sarthi.ai')
            setPassword('Citizen@123')
          }}
        >
          Fill Demo Citizen Credentials
        </button>

        <div style={{ marginTop: 18, fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', justifyContent: 'space-between' }}>
          <Link to="/register" style={{ color: 'var(--teal)' }}>Create Citizen Account</Link>
          <Link to="/municipal/login" style={{ color: 'var(--blue)' }}>Municipal Authority Portal &rarr;</Link>
        </div>
      </div>
    </div>
  )
}

