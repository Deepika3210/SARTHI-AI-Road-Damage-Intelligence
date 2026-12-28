import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertOctagon,
  BarChart3,
  CheckCircle2,
  ClipboardList,
  Clock,
  Database,
  ShieldCheck,
} from 'lucide-react'
import Layout from '../components/Layout'
import StatCard from '../components/StatCard'
import { SeverityBadge, StatusBadge } from '../components/StatusBadge'
import { analyticsAPI, reportsAPI, systemAPI } from '../services/api'

export default function MunicipalDashboardPage() {
  const [summary, setSummary] = useState(null)
  const [recentReports, setRecentReports] = useState([])
  const [systemStatus, setSystemStatus] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      analyticsAPI.summary(),
      reportsAPI.listAll({ limit: 8 }),
      systemAPI.status(),
    ])
      .then(([sRes, rRes, sysRes]) => {
        setSummary(sRes.data)
        setRecentReports(rRes.data)
        setSystemStatus(sysRes.data)
      })
      .finally(() => setLoading(false))
  }, [])

  return (
    <Layout title="Municipal Authority Dashboard">
      <div className="card" style={{ marginBottom: 20, display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <ShieldCheck size={20} color="var(--blue)" />
            <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>Municipal Road Operations Command</h2>
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Monitor incoming AI-verified road damage reports, prioritize critical potholes, and coordinate repairs.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <Link to="/municipal/reports" className="btn btn-secondary">
            <ClipboardList size={16} /> Manage All Reports
          </Link>
          <Link to="/analytics" className="btn btn-primary">
            <BarChart3 size={16} /> Analytics & ETL
          </Link>
        </div>
      </div>

      <div className="grid-4" style={{ marginBottom: 20 }}>
        <StatCard title="Total Reports" value={summary?.total_reports ?? '—'} subtitle="Citywide database records" icon={ClipboardList} />
        <StatCard title="Pending Triage" value={summary?.pending_reports ?? '—'} subtitle="Pending + Under Review" icon={Clock} accent="var(--warning)" />
        <StatCard title="High / Critical" value={summary?.high_or_critical_reports ?? '—'} subtitle="Priority safety hazards" icon={AlertOctagon} accent="var(--danger)" />
        <StatCard title="Resolved" value={summary?.resolved_reports ?? '—'} subtitle="Completed repairs" icon={CheckCircle2} accent="var(--success)" />
      </div>

      {systemStatus && (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="card-header">
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Database size={18} color="var(--teal)" /> Platform Infrastructure Status
            </h3>
          </div>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <span className="badge badge-teal">SQL DB: {systemStatus.database?.backend}</span>
            <span className={`badge ${systemStatus.mongodb?.connected ? 'badge-success' : 'badge-warning'}`}>
              MongoDB: {systemStatus.mongodb?.connected ? 'Connected' : systemStatus.mongodb?.backend}
            </span>
            <span className={`badge ${systemStatus.yolo?.is_custom_road_model ? 'badge-success' : 'badge-warning'}`}>
              YOLO: {systemStatus.yolo?.model_status} ({systemStatus.yolo?.model_name})
            </span>
            <span className="badge badge-blue">
              RDD2022 Train Images: {systemStatus.dataset?.splits?.train?.images ?? 0}
            </span>
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Recent Citizen Reports</h3>
          <Link to="/municipal/reports" style={{ color: 'var(--teal)', fontSize: '0.88rem', fontWeight: 600 }}>
            Manage Queue &rarr;
          </Link>
        </div>

        {loading ? (
          <div style={{ padding: 30, display: 'flex', justifyContent: 'center' }}><div className="spinner" /></div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Title</th>
                  <th>Citizen</th>
                  <th>Category</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {recentReports.map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 700 }}>{r.report_code}</td>
                    <td>{r.title}</td>
                    <td style={{ color: 'var(--text-secondary)' }}>{r.citizen_name}</td>
                    <td>{r.damage_category}</td>
                    <td><SeverityBadge severity={r.severity} /></td>
                    <td><StatusBadge status={r.status} /></td>
                    <td>
                      <Link to={`/reports/${r.id}`} className="btn btn-outline btn-sm">Review</Link>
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

