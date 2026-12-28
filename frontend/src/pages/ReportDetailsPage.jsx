import React, { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { Download, MessageSquarePlus, RefreshCw } from 'lucide-react'
import Layout from '../components/Layout'
import LeafletMap from '../components/LeafletMap'
import { SeverityBadge, StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { pdfAPI, reportsAPI, resolveMediaUrl } from '../services/api'

const STATUSES = ['Pending', 'Under Review', 'In Progress', 'Resolved', 'Rejected']

export default function ReportDetailsPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const { notify } = useToast()

  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [newStatus, setNewStatus] = useState('')
  const [statusComment, setStatusComment] = useState('')
  const [noteText, setNoteText] = useState('')
  const [isInternal, setIsInternal] = useState(false)
  const [saving, setSaving] = useState(false)

  const loadReport = () => {
    setLoading(true)
    reportsAPI
      .getById(id)
      .then((res) => {
        setReport(res.data)
        setNewStatus(res.data.status)
      })
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load report.'))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadReport()
  }, [id])

  const handleStatusUpdate = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const res = await reportsAPI.updateStatus(id, { status: newStatus, comment: statusComment })
      setReport(res.data)
      setStatusComment('')
      notify(`Status updated to ${newStatus}`, 'success')
    } catch (err) {
      notify(err.response?.data?.detail || 'Failed to update status.', 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleAddNote = async (e) => {
    e.preventDefault()
    if (!noteText.trim()) return
    setSaving(true)
    try {
      const res = await reportsAPI.addNote(id, { note: noteText, is_internal: isInternal })
      setReport(res.data)
      setNoteText('')
      notify('Municipal note added.', 'success')
    } catch (err) {
      notify(err.response?.data?.detail || 'Failed to add note.', 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleDownloadPdf = async () => {
    try {
      const res = await pdfAPI.downloadReportPdf(id)
      const blobUrl = URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = blobUrl
      a.download = `SARTHI_${report.report_code}.pdf`
      a.click()
      URL.revokeObjectURL(blobUrl)
      notify('PDF dossier downloaded.', 'success')
    } catch {
      notify('Failed to generate PDF report.', 'error')
    }
  }

  if (loading) {
    return (
      <Layout title="Report Details">
        <div style={{ padding: 50, display: 'flex', justifyContent: 'center' }}><div className="spinner" /></div>
      </Layout>
    )
  }

  if (error || !report) {
    return (
      <Layout title="Report Details">
        <div className="alert alert-danger">{error || 'Report not found.'}</div>
      </Layout>
    )
  }

  const rawImg = report.images?.find((i) => i.image_type === 'raw')
  const annImg = report.images?.find((i) => i.image_type === 'annotated')

  return (
    <Layout title={`Report ${report.report_code}`}>
      <div className="card" style={{ marginBottom: 20, display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 6 }}>
            <span className="badge badge-muted">{report.report_code}</span>
            <StatusBadge status={report.status} />
            <SeverityBadge severity={report.severity} />
          </div>
          <h2 style={{ fontSize: '1.35rem', fontWeight: 700 }}>{report.title}</h2>
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.86rem', marginTop: 4 }}>
            Category: <b>{report.damage_category}</b> | Reported by {report.citizen_name || `User #${report.citizen_id}`} on{' '}
            {new Date(report.created_at).toLocaleString()}
          </div>
        </div>

        <button type="button" className="btn btn-primary" onClick={handleDownloadPdf}>
          <Download size={16} /> Download PDF Dossier
        </button>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        {/* Left: Description & Images */}
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 10 }}>Inspection Details</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: 16 }}>{report.description}</p>

          <div className="grid-2" style={{ gap: 12, marginBottom: 16 }}>
            <div style={{ background: 'var(--bg-input)', padding: 12, borderRadius: 8 }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Address / Ward</div>
              <div style={{ fontWeight: 600 }}>{report.address || 'N/A'} {report.ward ? `(${report.ward})` : ''}</div>
            </div>
            <div style={{ background: 'var(--bg-input)', padding: 12, borderRadius: 8 }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>AI Model & Confidence</div>
              <div style={{ fontWeight: 600 }}>
                {report.ai_model_used || 'N/A'}{' '}
                {report.ai_confidence != null ? `(${(report.ai_confidence * 100).toFixed(1)}%)` : ''}
              </div>
            </div>
          </div>

          {(rawImg || annImg) && (
            <div className="grid-2" style={{ gap: 12 }}>
              {rawImg && (
                <div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: 6 }}>Uploaded Image</div>
                  <img
                    src={resolveMediaUrl(rawImg.url)}
                    alt="Raw road damage"
                    style={{ width: '100%', maxHeight: 240, objectFit: 'cover', borderRadius: 8 }}
                  />
                </div>
              )}
              {annImg && (
                <div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: 6 }}>YOLO Annotated Image</div>
                  <img
                    src={resolveMediaUrl(annImg.url)}
                    alt="Annotated road damage"
                    style={{ width: '100%', maxHeight: 240, objectFit: 'cover', borderRadius: 8 }}
                  />
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right: Location Map */}
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 10 }}>
            Location ({report.latitude.toFixed(5)}, {report.longitude.toFixed(5)})
          </h3>
          <LeafletMap
            markers={[report]}
            center={[report.latitude, report.longitude]}
            zoom={15}
            height={300}
          />
        </div>
      </div>

      {/* Municipal Controls (Only Municipal Role) */}
      {user?.role === 'municipal' && (
        <div className="grid-2" style={{ marginBottom: 20 }}>
          <div className="card">
            <h3 className="card-title" style={{ marginBottom: 12 }}>Update Report Status</h3>
            <form onSubmit={handleStatusUpdate}>
              <div className="form-group">
                <label className="form-label">New Status</label>
                <select className="form-control" value={newStatus} onChange={(e) => setNewStatus(e.target.value)}>
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Status Change Comment</label>
                <input
                  className="form-control"
                  value={statusComment}
                  onChange={(e) => setStatusComment(e.target.value)}
                  placeholder="Inspection findings or crew dispatch note..."
                />
              </div>
              <button type="submit" className="btn btn-secondary" disabled={saving}>
                <RefreshCw size={15} /> Update Status
              </button>
            </form>
          </div>

          <div className="card">
            <h3 className="card-title" style={{ marginBottom: 12 }}>Add Municipal Review Note</h3>
            <form onSubmit={handleAddNote}>
              <div className="form-group">
                <label className="form-label">Engineering Note</label>
                <textarea
                  className="form-control"
                  required
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                  placeholder="Record field assessment, material estimate, or repair verification..."
                />
              </div>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12, fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
                <input type="checkbox" checked={isInternal} onChange={(e) => setIsInternal(e.target.checked)} />
                Internal municipal note only (hidden from citizens)
              </label>
              <button type="submit" className="btn btn-primary" disabled={saving}>
                <MessageSquarePlus size={15} /> Save Note
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Municipal Notes & Status History */}
      <div className="grid-2">
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 12 }}>Municipal Review Notes</h3>
          {report.municipal_notes?.length ? (
            <div style={{ display: 'grid', gap: 10 }}>
              {report.municipal_notes.map((n) => (
                <div key={n.id} style={{ background: 'var(--bg-input)', padding: 12, borderRadius: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                    <b>{n.author_name || `Officer #${n.author_id}`}</b>
                    <span>{new Date(n.created_at).toLocaleString()}</span>
                  </div>
                  <div>{n.note}</div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ color: 'var(--text-secondary)' }}>No municipal notes recorded yet.</div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 12 }}>Status Audit Timeline</h3>
          <div style={{ display: 'grid', gap: 10 }}>
            {report.status_history?.map((h) => (
              <div key={h.id} style={{ background: 'var(--bg-input)', padding: 12, borderRadius: 8 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                  <span>{h.old_status ? `${h.old_status} → ${h.new_status}` : `Created as ${h.new_status}`}</span>
                  <span>{new Date(h.changed_at).toLocaleString()}</span>
                </div>
                {h.comment && <div style={{ fontSize: '0.9rem' }}>{h.comment}</div>}
              </div>
            ))}
          </div>
        </div>
      </div>
    </Layout>
  )
}

