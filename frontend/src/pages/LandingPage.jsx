import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Bot,
  Camera,
  FileText,
  MapPin,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { mapAPI, systemAPI } from '../services/api'

export default function LandingPage() {
  const [systemInfo, setSystemInfo] = useState(null)
  const [markerCount, setMarkerCount] = useState(null)

  useEffect(() => {
    systemAPI.status().then((r) => setSystemInfo(r.data)).catch(() => {})
    mapAPI.getMarkers().then((r) => setMarkerCount(r.data.count)).catch(() => {})
  }, [])

  const features = [
    {
      icon: Camera,
      title: 'YOLO Road Damage AI',
      desc: 'Detects D00 Longitudinal Cracks, D10 Transverse Cracks, D20 Alligator Cracks, and D40 Potholes with real confidence scoring.',
    },
    {
      icon: MapPin,
      title: 'Interactive OpenStreetMap',
      desc: 'Pin road defects with browser GPS or map click and monitor citywide spatial damage distribution in real time.',
    },
    {
      icon: ShieldCheck,
      title: 'Municipal Authority Workflow',
      desc: 'Role-protected dashboard for engineers to verify detections, update statuses, write review notes, and prioritize hotspots.',
    },
    {
      icon: Bot,
      title: 'RAG AI Assistant & PDF Dossiers',
      desc: 'Query SARTHI AI Assistant backed by local RAG documents and export official ReportLab inspection PDFs.',
    },
  ]

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-main)', color: 'var(--text-primary)' }}>
      {/* Top Navbar */}
      <header
        style={{
          maxWidth: 1240,
          margin: '0 auto',
          padding: '20px 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 16,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div className="brand-logo">SA</div>
          <div>
            <div style={{ fontWeight: 800, fontSize: '1.1rem' }}>SARTHI AI</div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
              Road Damage Intelligence Platform
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link to="/map" className="btn btn-outline">
            <MapPin size={16} /> Live Map
          </Link>
          <Link to="/login" className="btn btn-outline">
            Citizen Login
          </Link>
          <Link to="/municipal/login" className="btn btn-secondary">
            Municipal Portal
          </Link>
          <Link to="/register" className="btn btn-primary">
            Get Started <ArrowRight size={16} />
          </Link>
        </div>
      </header>

      {/* Hero Section */}
      <section style={{ maxWidth: 1240, margin: '24px auto 40px', padding: '0 24px' }}>
        <div
          className="card"
          style={{
            padding: '44px 36px',
            background:
              'radial-gradient(circle at top right, rgba(20,184,166,0.16), transparent 45%), radial-gradient(circle at bottom left, rgba(59,130,246,0.14), transparent 45%), var(--bg-card)',
          }}
        >
          <span className="badge badge-teal" style={{ marginBottom: 16 }}>
            <Sparkles size={14} /> AI-Powered Civic Road Infrastructure Intelligence
          </span>
          <h1 style={{ fontSize: 'clamp(1.9rem, 4vw, 3rem)', fontWeight: 800, lineHeight: 1.15, maxWidth: 820 }}>
            Detect Road Damage with YOLO Vision. Dispatch Municipal Repairs Faster.
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '1.05rem', maxWidth: 720, marginTop: 16 }}>
            SARTHI AI unifies community road damage reporting, Ultralytics YOLO detection on the RDD2022 taxonomy,
            interactive Leaflet geospatial mapping, Pandas/PySpark analytics, and ReportLab engineering dossiers.
          </p>

          <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', marginTop: 28 }}>
            <Link to="/register" className="btn btn-primary">
              Report Road Damage
              <ArrowRight size={16} />
            </Link>
            <Link to="/login" className="btn btn-outline">
              Citizen Sign In
            </Link>
            <Link to="/municipal/login" className="btn btn-secondary">
              Municipal Authority Login
            </Link>
          </div>

          {/* Live backend status pills */}
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 28, paddingTop: 20, borderTop: '1px solid var(--border-subtle)' }}>
            <span className="badge badge-muted">
              <FileText size={13} /> Active Tracked Reports: {markerCount ?? '—'}
            </span>
            <span className="badge badge-muted">
              SQL Backend: {systemInfo?.database?.backend || 'Checking...'}
            </span>
            <span className="badge badge-muted">
              MongoDB: {systemInfo?.mongodb?.connected ? 'Connected' : systemInfo?.mongodb?.backend || 'Checking...'}
            </span>
            <span className="badge badge-muted">
              AI Engine: {systemInfo?.yolo?.model_status || 'Ready'}
            </span>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section style={{ maxWidth: 1240, margin: '0 auto 64px', padding: '0 24px' }}>
        <div className="grid-2">
          {features.map((f) => {
            const Icon = f.icon
            return (
              <div key={f.title} className="card">
                <div
                  style={{
                    width: 44,
                    height: 44,
                    borderRadius: 10,
                    background: 'rgba(20, 184, 166, 0.14)',
                    color: 'var(--teal)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    marginBottom: 14,
                  }}
                >
                  <Icon size={22} />
                </div>
                <h2 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 8 }}>{f.title}</h2>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem' }}>{f.desc}</p>
              </div>
            )
          })}
        </div>
      </section>
    </div>
  )
}

