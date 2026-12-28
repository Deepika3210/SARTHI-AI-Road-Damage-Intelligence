import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FilePlus2, Search } from 'lucide-react'
import Layout from '../components/Layout'
import { SeverityBadge, StatusBadge } from '../components/StatusBadge'
import { reportsAPI } from '../services/api'

const STATUSES = ['', 'Pending', 'Under Review', 'In Progress', 'Resolved', 'Rejected']

export default function MyReportsPage() {
  const [reports, setReports] = useState([])
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(true)

  const fetchReports = () => {
    setLoading(true)
    const params = {}
    if (status) params.status = status
    if (search.trim()) params.search = search.trim()
    reportsAPI
      .myReports(params)
      .then((res) => setReports(res.data))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    fetchReports()
  }, [status])

  return (
    <Layout title="My Submitted Reports">
      <div className="card" style={{ marginBottom: 20 }}>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', flex: 1 }}>
            <div style={{ position: 'relative', minWidth: 240, flex: 1, maxWidth: 360 }}>
              <Search size={16} style={{ position: 'absolute', left: 12, top: 12, color: 'var(--text-secondary)' }} />
              <input
                className="form-control"
                style={{ paddingLeft: 36 }}
                placeholder="Search by code, title, address..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && fetchReports()}
              />
            </div>

            <select className="form-control" style={{ width: 190 }} value={status} onChange={(e) => setStatus(e.target.value)}>
              {STATUSES.map((s) => (
                <option key={s} value={s}>{s || 'All Statuses'}</option>
              ))}
            </select>

            <button type="button" className="btn btn-outline" onClick={fetchReports}>Filter</button>
          </div>

          <Link to="/submit-report" className="btn btn-primary">
            <FilePlus2 size={16} /> New Report
          </Link>
        </div>
      </div>

      <div className="card">
        {loading ? (
          <div style={{ padding: 32, display: 'flex', justifyContent: 'center' }}><div className="spinner" /></div>
        ) : reports.length === 0 ? (
          <div style={{ padding: 32, textAlign: 'center', color: 'var(--text-secondary)' }}>
            No reports match your filters.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Report ID</th>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Location</th>
                  <th>Date</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 700 }}>{r.report_code}</td>
                    <td>{r.title}</td>
                    <td>{r.damage_category}</td>
                    <td><SeverityBadge severity={r.severity} /></td>
                    <td><StatusBadge status={r.status} /></td>
                    <td style={{ color: 'var(--text-secondary)' }}>{r.address || `${r.latitude.toFixed(4)}, ${r.longitude.toFixed(4)}`}</td>
                    <td style={{ color: 'var(--text-secondary)' }}>{new Date(r.created_at).toLocaleDateString()}</td>
                    <td>
                      <Link to={`/reports/${r.id}`} className="btn btn-outline btn-sm">Inspect</Link>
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

