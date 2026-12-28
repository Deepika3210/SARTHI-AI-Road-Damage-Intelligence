import React, { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Camera, FilePlus2, ScanSearch, Upload } from 'lucide-react'
import Layout from '../components/Layout'
import LeafletMap from '../components/LeafletMap'
import { useToast } from '../context/ToastContext'
import { detectionAPI, reportsAPI, resolveMediaUrl } from '../services/api'

const CATEGORIES = [
  'D00 - Longitudinal Crack',
  'D10 - Transverse Crack',
  'D20 - Alligator Crack',
  'D40 - Pothole',
  'Unclassified',
]

const SEVERITIES = ['Low', 'Medium', 'High', 'Critical']

export default function SubmitReportPage() {
  const location = useLocation()
  const preDetection = location.state?.detection || null
  const navigate = useNavigate()
  const { notify } = useToast()

  const [detection, setDetection] = useState(preDetection)
  const [scanning, setScanning] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    title: '',
    description: '',
    damage_category: preDetection?.primary_category || 'D40 - Pothole',
    severity: 'High',
    address: '',
    ward: '',
  })

  const [coords, setCoords] = useState({ lat: 12.9716, lng: 77.5946 })

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setScanning(true)
    setError('')
    try {
      const res = await detectionAPI.detect(file, 0.25)
      setDetection(res.data)
      if (res.data.primary_category && res.data.primary_category !== 'Unclassified') {
        setForm((prev) => ({ ...prev, damage_category: res.data.primary_category }))
      }
      notify('Image uploaded and analyzed with YOLO.', 'success')
    } catch (err) {
      const msg = err.response?.data?.detail || 'Image analysis failed.'
      setError(msg)
      notify(msg, 'error')
    } finally {
      setScanning(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (form.title.trim().length < 3) {
      setError('Please enter a descriptive report title (at least 3 characters).')
      return
    }
    if (form.description.trim().length < 5) {
      setError('Please enter a brief description of the road damage.')
      return
    }

    setSubmitting(true)
    try {
      const payload = {
        ...form,
        latitude: coords.lat,
        longitude: coords.lng,
        detection_id: detection?.detection_id || null,
      }
      const res = await reportsAPI.create(payload)
      notify(`Report ${res.data.report_code} submitted successfully!`, 'success')
      navigate(`/reports/${res.data.id}`)
    } catch (err) {
      const msg = err.response?.data?.detail || 'Failed to submit report.'
      setError(msg)
      notify(msg, 'error')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Layout title="Submit Road Damage Report">
      <form onSubmit={handleSubmit}>
        <div className="grid-2">
          {/* Left: Details + Image */}
          <div className="card">
            <h2 className="card-title" style={{ marginBottom: 14 }}>1. Damage Details & Photo</h2>

            {error && <div className="alert alert-danger" style={{ marginBottom: 14 }}>{error}</div>}

            <div className="form-group">
              <label className="form-label">Report Title *</label>
              <input
                className="form-control"
                required
                minLength={3}
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g., Deep Pothole near Indiranagar Metro Pillar"
              />
            </div>

            <div className="grid-2" style={{ gap: 12 }}>
              <div className="form-group">
                <label className="form-label">Damage Category *</label>
                <select
                  className="form-control"
                  value={form.damage_category}
                  onChange={(e) => setForm({ ...form, damage_category: e.target.value })}
                >
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Severity Level *</label>
                <select
                  className="form-control"
                  value={form.severity}
                  onChange={(e) => setForm({ ...form, severity: e.target.value })}
                >
                  {SEVERITIES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Description & Landmarks *</label>
              <textarea
                className="form-control"
                required
                minLength={5}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Describe road condition, traffic hazard, lane position, and nearby landmarks..."
              />
            </div>

            <div className="grid-2" style={{ gap: 12 }}>
              <div className="form-group">
                <label className="form-label">Street Address</label>
                <input
                  className="form-control"
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  placeholder="100 Feet Road, Indiranagar"
                />
              </div>
              <div className="form-group">
                <label className="form-label">Ward / Zone</label>
                <input
                  className="form-control"
                  value={form.ward}
                  onChange={(e) => setForm({ ...form, ward: e.target.value })}
                  placeholder="Ward 80"
                />
              </div>
            </div>

            {/* Image Attachment */}
            <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: 14, marginTop: 6 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                <span className="form-label">Road Photo & YOLO Scan</span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <label className="btn btn-outline btn-sm" style={{ cursor: 'pointer' }}>
                    <Upload size={14} /> Upload Photo
                    <input type="file" accept="image/*" onChange={handleImageUpload} hidden />
                  </label>
                  <label className="btn btn-outline btn-sm" style={{ cursor: 'pointer' }}>
                    <Camera size={14} /> Camera
                    <input type="file" accept="image/*" capture="environment" onChange={handleImageUpload} hidden />
                  </label>
                </div>
              </div>

              {scanning && (
                <div className="alert alert-info">
                  <ScanSearch size={16} /> Running OpenCV & YOLO detection on uploaded photo...
                </div>
              )}

              {detection && (
                <div style={{ background: 'var(--bg-input)', padding: 12, borderRadius: 10 }}>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 8 }}>
                    {detection.message}
                  </div>
                  <img
                    src={resolveMediaUrl(detection.annotated_image_url)}
                    alt="Annotated scan"
                    style={{ width: '100%', maxHeight: 200, objectFit: 'contain', borderRadius: 8 }}
                  />
                </div>
              )}
            </div>
          </div>

          {/* Right: Map Selection */}
          <div className="card">
            <h2 className="card-title" style={{ marginBottom: 8 }}>2. Pin Geographical Location</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.86rem', marginBottom: 12 }}>
              Click anywhere on the map or click <b>My Location</b> to set exact GPS coordinates.
            </p>

            <LeafletMap
              selectable
              selectedPosition={coords}
              onSelectPosition={setCoords}
              center={[coords.lat, coords.lng]}
              height={370}
            />

            <div className="grid-2" style={{ gap: 12, marginTop: 14 }}>
              <div className="form-group">
                <label className="form-label">Latitude</label>
                <input
                  type="number"
                  step="any"
                  className="form-control"
                  value={coords.lat}
                  onChange={(e) => setCoords({ ...coords, lat: Number(e.target.value) })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Longitude</label>
                <input
                  type="number"
                  step="any"
                  className="form-control"
                  value={coords.lng}
                  onChange={(e) => setCoords({ ...coords, lng: Number(e.target.value) })}
                />
              </div>
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: 8 }} disabled={submitting || scanning}>
              <FilePlus2 size={17} />
              {submitting ? 'Submitting Report...' : 'Submit Road Damage Report'}
            </button>
          </div>
        </div>
      </form>
    </Layout>
  )
}

