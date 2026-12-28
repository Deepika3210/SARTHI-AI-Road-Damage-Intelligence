import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Download, Search } from 'lucide-react'
import Layout from '../components/Layout'
import { SeverityBadge, StatusBadge } from '../components/StatusBadge'
import { useToast } from '../context/ToastContext'
import { pdfAPI, reportsAPI } from '../services/api'

const STATUSES = ['Pending', 'Under Review', 'In Progress', 'Resolved', 'Rejected']

export default function MunicipalReportsPage() {
  const [reports, setReports] = useState([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [severityFilter, setSeverityFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const { notify } = useToast()

  const loadReports = () => {
    setLoading(true)
    const params = {}
    if (search.trim()) params.search = search.trim()
    if (statusFilter) params.status = statusFilter
    if (categoryFilter) params.category = categoryFilter
    if (severityFilter) params.severity = severityFilter

    reportsAPI
      .listAll(params)
      .then((res) => setReports(res.data))
      .catch(() => notify('Failed to fetch municipal report queue.', 'error'))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadReports()
  }, [statusFilter, categoryFilter, severityFilter])

  const quickStatusChange = async (reportId, nextStatus) => {
    try {
      const res = await reportsAPI.updateStatus(reportId, {
        status: nextStatus,
        comment: `Status changed to ${nextStatus} from Municipal Management Console`,
      })
      setReports((prev) => prev.map((r) => (r.id === reportId ? res.data : r)))
      notify(`Report updated to ${nextStatus}`, 'success')
    } catch (err) {
      notify(err.response?.data?.detail || 'Status update failed.', 'error')
    }
  }

  const downloadPdf = async (report) => {
    try {
      const res = await pdfAPI.downloadReportPdf(report.id)
      const url = URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = url
      a.download = `SARTHI_${report.report_code}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      notify('PDF generation failed.', 'error')
    }
  }

  return (
    <Layout title="Municipal Report Management">
      <div className="card" style={{ marginBottom: 18 }}>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: 230 }}>
            <Search size={16} style={{ position: 'absolute', left: 12, top: 12, color: 'var(--text-secondary)' }} />
            <input
              className="form-control"
              style={{ paddingLeft: 36 }}
              placeholder="Search code, title, ward, address..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadReports()}
            />
          </div>

          <select className="form-control" style={{ width: 170 }} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>

          <select className="form-control" style={{ width: 190 }} value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
            <option value="">All Categories</option>
            <option value="D00">D00 - Longitudinal</option>
            <option value="D10">D10 - Transverse</option>
            <option value="D20">D20 - Alligator</option>
            <option value="D40">D40 - Pothole</option>
          </select>

          <select className="form-control" style={{ width: 150 }} value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
            <option value="">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>

          <button type="button" className="btn btn-primary" onClick={loadReports}>Apply</button>
        </div>
      </div>

      <div className="card">
        {loading ? (
          <div style={{ padding: 36, display: 'flex', justifyContent: 'center' }}><div className="spinner" /></div>
        ) : reports.length === 0 ? (
          <div style={{ padding: 32, textAlign: 'center', color: 'var(--text-secondary)' }}>
            No reports found for selected filters.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Title & Location</th>
                  <th>Category</th>
                  <th>Severity</th>
                  <th>Current Status</th>
                  <th>Quick Update</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 700 }}>{r.report_code}</td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{r.title}</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                        {r.ward || r.address || `${r.latitude.toFixed(4)}, ${r.longitude.toFixed(4)}`}
                      </div>
                    </td>
                    <td>{r.damage_category}</td>
                    <td><SeverityBadge severity={r.severity} /></td>
                    <td><StatusBadge status={r.status} /></td>
                    <td>
                      <select
                        className="form-control"
                        style={{ padding: '6px 8px', fontSize: '0.82rem', minWidth: 140 }}
                        value={r.status}
                        onChange={(e) => quickStatusChange(r.id, e.target.value)}
                      >
                        {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                      </select>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <Link to={`/reports/${r.id}`} className="btn btn-outline btn-sm">Review</Link>
                        <button type="button" className="btn btn-outline btn-sm" onClick={() => downloadPdf(r)} title="Download PDF">
                          <Download size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Layout>
  )
}

