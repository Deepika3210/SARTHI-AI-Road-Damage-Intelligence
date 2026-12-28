import React, { useEffect, useState } from 'react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Cpu, Download, Flame, Play } from 'lucide-react'
import Layout from '../components/Layout'
import StatCard from '../components/StatCard'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { analyticsAPI, pdfAPI } from '../services/api'

const CHART_COLORS = ['#14B8A6', '#3B82F6', '#F59E0B', '#EF4444', '#22C55E', '#A855F7']

export default function AnalyticsDashboardPage() {
  const { user } = useAuth()
  const { notify } = useToast()

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [etlResult, setEtlResult] = useState(null)
  const [sparkResult, setSparkResult] = useState(null)
  const [runningEtl, setRunningEtl] = useState(false)
  const [runningSpark, setRunningSpark] = useState(false)

  useEffect(() => {
    analyticsAPI
      .summary()
      .then((res) => setData(res.data))
      .finally(() => setLoading(false))
  }, [])

  const handleRunEtl = async () => {
    setRunningEtl(true)
    try {
      const res = await analyticsAPI.runEtl()
      setEtlResult(res.data)
      notify('Pandas/NumPy ETL pipeline completed.', 'success')
    } catch (err) {
      notify(err.response?.data?.detail || 'ETL run failed.', 'error')
    } finally {
      setRunningEtl(false)
    }
  }

  const handleRunSpark = async () => {
    setRunningSpark(true)
    try {
      const res = await analyticsAPI.runSpark()
      setSparkResult(res.data)
      notify('PySpark batch job completed.', 'success')
    } catch (err) {
      notify(err.response?.data?.detail || 'PySpark run failed.', 'error')
    } finally {
      setRunningSpark(false)
    }
  }

  const handleDownloadPdf = async () => {
    try {
      const res = await pdfAPI.downloadAnalyticsPdf()
      const url = URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = url
      a.download = 'SARTHI_Analytics_Summary.pdf'
      a.click()
      URL.revokeObjectURL(url)
      notify('Analytics PDF downloaded.', 'success')
    } catch {
      notify('Analytics PDF download failed.', 'error')
    }
  }

  if (loading) {
    return (
      <Layout title="Analytics & Data Engineering">
        <div style={{ padding: 50, display: 'flex', justifyContent: 'center' }}><div className="spinner" /></div>
      </Layout>
    )
  }

  return (
    <Layout title="Analytics & Data Engineering">
      {user?.role === 'municipal' && (
        <div className="card" style={{ marginBottom: 20, display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <h2 className="card-title">Data Engineering & Batch Pipelines</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.86rem' }}>
              Execute Pandas/NumPy ETL cleaning, Apache PySpark batch aggregation, or export ReportLab PDF summaries.
            </p>
          </div>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-outline" onClick={handleRunEtl} disabled={runningEtl}>
              <Play size={15} /> {runningEtl ? 'Running ETL...' : 'Run Pandas ETL'}
            </button>
            <button type="button" className="btn btn-secondary" onClick={handleRunSpark} disabled={runningSpark}>
              <Cpu size={15} /> {runningSpark ? 'Running PySpark...' : 'Run PySpark Batch'}
            </button>
            <button type="button" className="btn btn-primary" onClick={handleDownloadPdf}>
              <Download size={15} /> Export PDF Summary
            </button>
          </div>
        </div>
      )}

      <div className="grid-4" style={{ marginBottom: 20 }}>
        <StatCard title="Total Reports" value={data?.total_reports ?? 0} subtitle="Analyzed records" />
        <StatCard title="Pending / Review" value={data?.pending_reports ?? 0} subtitle="Open triage backlog" accent="var(--warning)" />
        <StatCard title="In Progress" value={data?.in_progress_reports ?? 0} subtitle="Active crews" accent="var(--blue)" />
        <StatCard title="Resolved" value={data?.resolved_reports ?? 0} subtitle="Closed repairs" accent="var(--success)" />
      </div>

      {/* Charts Row 1 */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 14 }}>Damage Category Distribution</h3>
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={data?.by_category || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" allowDecimals={false} />
                <Tooltip contentStyle={{ background: '#111C2E', border: '1px solid #334155', color: '#F8FAFC' }} />
                <Bar dataKey="count" fill="#14B8A6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 14 }}>Report Status Breakdown</h3>
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie data={data?.by_status || []} dataKey="count" nameKey="name" cx="50%" cy="50%" outerRadius={95} label>
                  {(data?.by_status || []).map((_, idx) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: '#111C2E', border: '1px solid #334155', color: '#F8FAFC' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 14 }}>Severity Distribution</h3>
          <div style={{ width: '100%', height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={data?.by_severity || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                <XAxis dataKey="name" stroke="#94A3B8" />
                <YAxis stroke="#94A3B8" allowDecimals={false} />
                <Tooltip contentStyle={{ background: '#111C2E', border: '1px solid #334155', color: '#F8FAFC' }} />
                <Bar dataKey="count" fill="#3B82F6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 14 }}>Monthly Reporting Trend</h3>
          <div style={{ width: '100%', height: 260 }}>
            <ResponsiveContainer>
              <AreaChart data={data?.monthly_reports || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                <XAxis dataKey="month" stroke="#94A3B8" />
                <YAxis stroke="#94A3B8" allowDecimals={false} />
                <Tooltip contentStyle={{ background: '#111C2E', border: '1px solid #334155', color: '#F8FAFC' }} />
                <Area type="monotone" dataKey="count" stroke="#14B8A6" fill="rgba(20,184,166,0.22)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Scikit-learn Spatial Hotspot Clustering */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Flame size={18} color="var(--warning)" /> Scikit-learn Geospatial Hotspot Clusters
          </h3>
          <span className="badge badge-blue">{data?.hotspot_clusters?.algorithm || 'KMeans'}</span>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Cluster ID</th>
                <th>Centroid (Lat, Lng)</th>
                <th>Total Reports</th>
                <th>High / Critical</th>
                <th>Sample Wards</th>
              </tr>
            </thead>
            <tbody>
              {(data?.hotspot_clusters?.clusters || []).map((c) => (
                <tr key={c.cluster_id}>
                  <td>Cluster #{c.cluster_id + 1}</td>
                  <td>{c.center_lat}, {c.center_lng}</td>
                  <td>{c.report_count}</td>
                  <td><span className="badge badge-danger">{c.high_or_critical_count}</span></td>
                  <td style={{ color: 'var(--text-secondary)' }}>{c.sample_wards?.join(', ') || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* ETL / PySpark Job Output Panels */}
      {etlResult && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h3 className="card-title" style={{ marginBottom: 10 }}>Pandas & NumPy ETL Output</h3>
          <pre style={{ background: 'var(--bg-input)', padding: 14, borderRadius: 8, overflowX: 'auto', fontSize: '0.82rem' }}>
            {JSON.stringify(etlResult, null, 2)}
          </pre>
        </div>
      )}

      {sparkResult && (
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 10 }}>Apache PySpark Batch Processing Output</h3>
          <pre style={{ background: 'var(--bg-input)', padding: 14, borderRadius: 8, overflowX: 'auto', fontSize: '0.82rem' }}>
            {JSON.stringify(sparkResult, null, 2)}
          </pre>
        </div>
      )}
    </Layout>
  )
}

