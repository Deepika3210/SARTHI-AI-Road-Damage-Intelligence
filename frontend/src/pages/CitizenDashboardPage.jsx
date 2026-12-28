import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Bot,
  Camera,
  CheckCircle2,
  ClipboardList,
  Clock,
  FilePlus2,
  MapPin,
} from 'lucide-react'
import Layout from '../components/Layout'
import StatCard from '../components/StatCard'
import { SeverityBadge, StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../context/AuthContext'
import { reportsAPI } from '../services/api'

export default function CitizenDashboardPage() {
  const { user } = useAuth()
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    reportsAPI
      .myReports()
      .then((res) => setReports(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load dashboard data.'))
      .finally(() => setLoading(false))
  }, [])

  const pending = reports.filter((r) => r.status === 'Pending' || r.status === 'Under Review').length
  const inProgress = reports.filter((r) => r.status === 'In Progress').length
  const resolved = reports.filter((r) => r.status === 'Resolved').length

  return (
    <Layout title="Citizen Dashboard">
      <div className="card" style={{ marginBottom: 20, display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16 }}>
        <div>
          <h2 style={{ fontSize: '1.35rem', fontWeight: 700 }}>Welcome, {user?.full_name}</h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
            Scan road surfaces using YOLO AI, submit geolocated damage reports, and monitor municipal repairs.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link to="/detect" className="btn btn-outline">
            <Camera size={16} /> AI Road Scan
          </Link>
          <Link to="/submit-report" className="btn btn-primary">
            <FilePlus2 size={16} /> Submit Report
          </Link>
        </div>
      </div>

      {error && <div className="alert alert-danger" style={{ marginBottom: 16 }}>{error}</div>}

      <div className="grid-4" style={{ marginBottom: 20 }}>
        <StatCard title="My Total Reports" value={reports.length} subtitle="Submitted to municipality" icon={ClipboardList} />
        <StatCard title="Pending / Review" value={pending} subtitle="Awaiting crew triage" icon={Clock} accent="var(--warning)" />
        <StatCard title="In Progress" value={inProgress} subtitle="Active repair dispatched" icon={AlertTriangle} accent="var(--blue)" />
        <StatCard title="Resolved" value={resolved} subtitle="Verified repaired" icon={CheckCircle2} accent="var(--success)" />
      </div>

      <div className="grid-3" style={{ marginBottom: 20 }}>
        <Link to="/detect" className="card" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <Camera size={24} color="var(--teal)" />
          <div>
            <div style={{ fontWeight: 700 }}>AI Damage Detection</div>
            <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>Upload or capture road photos</div>
          </div>
        </Link>
        <Link to="/map" className="card" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <MapPin size={24} color="var(--blue)" />
          <div>
            <div style={{ fontWeight: 700 }}>Interactive Road Map</div>
            <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>Explore citywide damage pins</div>
          </div>
        </Link>
        <Link to="/chatbot" className="card" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <Bot size={24} color="var(--warning)" />
          <div>
            <div style={{ fontWeight: 700 }}>SARTHI AI Assistant</div>
            <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>Ask about potholes & status</div>
          </div>
        </Link>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">My Recent Reports</h3>
          <Link to="/my-reports" style={{ color: 'var(--teal)', fontSize: '0.88rem', fontWeight: 600 }}>
            View All &rarr;
          </Link>
        </div>

        {loading ? (
          <div style={{ padding: 30, display: 'flex', justifyContent: 'center' }}><div className="spinner" /></div>
        ) : reports.length === 0 ? (
          <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>
            You have not submitted any reports yet. Click <b>Submit Report</b> to report a road hazard.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Date</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {reports.slice(0, 6).map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 600 }}>{r.report_code}</td>
                    <td>{r.title}</td>
                    <td>{r.damage_category}</td>
                    <td><SeverityBadge severity={r.severity} /></td>
                    <td><StatusBadge status={r.status} /></td>
                    <td style={{ color: 'var(--text-secondary)' }}>{new Date(r.created_at).toLocaleDateString()}</td>
                    <td>
                      <Link to={`/reports/${r.id}`} className="btn btn-outline btn-sm">Details</Link>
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

