import React, { useState } from 'react'
import { Save, Shield, User } from 'lucide-react'
import Layout from '../components/Layout'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { authAPI } from '../services/api'

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const { notify } = useToast()
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    ward_or_city: user?.ward_or_city || '',
  })
  const [saving, setSaving] = useState(false)

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      await authAPI.updateProfile(form)
      await refreshUser()
      notify('Profile updated successfully.', 'success')
    } catch (err) {
      notify(err.response?.data?.detail || 'Failed to update profile.', 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Layout title="User Profile">
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Account Identity</h2>
            <span className={`badge ${user?.role === 'municipal' ? 'badge-blue' : 'badge-teal'}`}>
              <Shield size={13} /> {user?.role?.toUpperCase()}
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 20 }}>
            <div
              style={{
                width: 60,
                height: 60,
                borderRadius: '50%',
                background: 'rgba(20,184,166,0.16)',
                color: 'var(--teal)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <User size={28} />
            </div>
            <div>
              <div style={{ fontSize: '1.15rem', fontWeight: 700 }}>{user?.full_name}</div>
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>{user?.email}</div>
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', marginTop: 4 }}>
                Joined: {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}
              </div>
            </div>
          </div>

          <form onSubmit={handleSave}>
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input
                className="form-control"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Phone Number</label>
              <input
                className="form-control"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Ward / City / Division</label>
              <input
                className="form-control"
                value={form.ward_or_city}
                onChange={(e) => setForm({ ...form, ward_or_city: e.target.value })}
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              <Save size={16} />
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
          </form>
        </div>

        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 12 }}>Role & Permissions</h2>
          {user?.role === 'municipal' ? (
            <ul style={{ paddingLeft: 18, color: 'var(--text-secondary)', display: 'grid', gap: 8, fontSize: '0.92rem' }}>
              <li>View and filter all citizen-submitted road damage reports across wards.</li>
              <li>Inspect raw and YOLO-annotated images with bounding box confidence scores.</li>
              <li>Update report statuses (Pending, Under Review, In Progress, Resolved, Rejected).</li>
              <li>Record official public and internal municipal engineering review notes.</li>
              <li>Run Pandas/NumPy ETL pipelines, PySpark batch jobs, and download PDF summaries.</li>
            </ul>
          ) : (
            <ul style={{ paddingLeft: 18, color: 'var(--text-secondary)', display: 'grid', gap: 8, fontSize: '0.92rem' }}>
              <li>Upload or capture road images and run real-time YOLO damage detection.</li>
              <li>Pin exact geographical damage coordinates on OpenStreetMap / Leaflet.</li>
              <li>Submit road damage reports and track live municipal resolution updates.</li>
              <li>Download ReportLab PDF dossiers for submitted reports.</li>
              <li>Ask SARTHI AI Assistant questions on damage types, repair standards, and reporting.</li>
            </ul>
          )}
        </div>
      </div>
    </Layout>
  )
}

