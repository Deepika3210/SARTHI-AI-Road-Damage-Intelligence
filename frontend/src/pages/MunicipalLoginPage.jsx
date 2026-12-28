import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'
import { authAPI } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'

export default function MunicipalLoginPage() {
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
      const res = await authAPI.login({ email, password, expected_role: 'municipal' })
      saveSession(res.data.access_token, res.data.user)
      notify('Municipal Authority authenticated.', 'success')
      navigate('/municipal/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Municipal authentication failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 20 }}>
      <div className="card" style={{ width: '100%', maxWidth: 430, borderColor: 'rgba(59,130,246,0.35)' }}>
        <Link to="/" style={{ fontSize: '0.82rem', color: 'var(--blue)' }}>
          &larr; Back to SARTHI AI Home
        </Link>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: 12 }}>
          <ShieldCheck size={24} color="var(--blue)" />
          <h1 style={{ fontSize: '1.45rem', fontWeight: 800 }}>Municipal Authority Login</h1>
        </div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', margin: '6px 0 18px' }}>
          Restricted portal for municipal road engineers and civic administrators.
        </p>

        {error && (
          <div className="alert alert-danger" style={{ marginBottom: 14 }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Official Email</label>
            <input
              type="email"
              className="form-control"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="municipal@sarthi.ai"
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
              placeholder="Enter officer password"
            />
          </div>

          <button type="submit" className="btn btn-secondary" style={{ width: '100%' }} disabled={loading}>
            <ShieldCheck size={16} />
            {loading ? 'Verifying Credentials...' : 'Sign In to Authority Console'}
          </button>
        </form>

        <button
          type="button"
          className="btn btn-outline btn-sm"
          style={{ width: '100%', marginTop: 10 }}
          onClick={() => {
            setEmail('municipal@sarthi.ai')
            setPassword('Municipal@123')
          }}
        >
          Fill Demo Municipal Credentials
        </button>

        <div style={{ marginTop: 18, fontSize: '0.85rem', textAlign: 'center' }}>
          <Link to="/login" style={{ color: 'var(--teal)' }}>
            Switch to Citizen Login &rarr;
          </Link>
        </div>
      </div>
    </div>
  )
}

