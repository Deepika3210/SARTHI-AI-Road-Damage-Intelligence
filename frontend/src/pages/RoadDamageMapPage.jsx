import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { MapPin } from 'lucide-react'
import Layout from '../components/Layout'
import LeafletMap from '../components/LeafletMap'
import { SeverityBadge, StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../context/AuthContext'
import { mapAPI } from '../services/api'

export default function RoadDamageMapPage() {
  const { user } = useAuth()
  const [markers, setMarkers] = useState([])
  const [status, setStatus] = useState('')
  const [category, setCategory] = useState('')
  const [severity, setSeverity] = useState('')
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadMarkers = () => {
    setLoading(true)
    const params = {}
    if (status) params.status = status
    if (category) params.category = category
    if (severity) params.severity = severity
    mapAPI
      .getMarkers(params)
      .then((res) => setMarkers(res.data.markers || []))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadMarkers()
  }, [status, category, severity])

  const content = (
    <>
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <select className="form-control" style={{ width: 170 }} value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">All Statuses</option>
              <option value="Pending">Pending</option>
              <option value="Under Review">Under Review</option>
              <option value="In Progress">In Progress</option>
              <option value="Resolved">Resolved</option>
              <option value="Rejected">Rejected</option>
            </select>

            <select className="form-control" style={{ width: 200 }} value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="">All Categories</option>
              <option value="D00">D00 - Longitudinal Crack</option>
              <option value="D10">D10 - Transverse Crack</option>
              <option value="D20">D20 - Alligator Crack</option>
              <option value="D40">D40 - Pothole</option>
            </select>

            <select className="form-control" style={{ width: 160 }} value={severity} onChange={(e) => setSeverity(e.target.value)}>
              <option value="">All Severities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>

          <span className="badge badge-teal">
            <MapPin size={14} /> {loading ? 'Loading...' : `${markers.length} Geolocated Reports`}
          </span>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <LeafletMap markers={markers} height={500} onMarkerClick={setSelected} />
      </div>

      {selected && (
        <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
              <b>{selected.report_code}</b>
              <StatusBadge status={selected.status} />
              <SeverityBadge severity={selected.severity} />
            </div>
            <div style={{ fontWeight: 600 }}>{selected.title}</div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
              {selected.damage_category} | {selected.address || `${selected.latitude}, ${selected.longitude}`}
            </div>
          </div>
          {user && (
            <Link to={`/reports/${selected.id}`} className="btn btn-primary btn-sm">
              Open Full Report
            </Link>
          )}
        </div>
      )}
    </>
  )

  if (user) {
    return <Layout title="Interactive Road Damage Map">{content}</Layout>
  }

  return (
    <div style={{ minHeight: '100vh', padding: 24, maxWidth: 1280, margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
        <Link to="/" style={{ color: 'var(--teal)', fontWeight: 700 }}>&larr; SARTHI AI Home</Link>
        <div style={{ display: 'flex', gap: 10 }}>
          <Link to="/login" className="btn btn-outline btn-sm">Citizen Login</Link>
          <Link to="/municipal/login" className="btn btn-secondary btn-sm">Municipal Portal</Link>
        </div>
      </div>
      {content}
    </div>
  )
}

