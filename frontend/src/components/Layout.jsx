import React, { useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  Bot,
  Camera,
  ClipboardList,
  FilePlus2,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  ShieldCheck,
  UserCircle,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Layout({ title, children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const citizenLinks = [
    { to: '/citizen/dashboard', label: 'Citizen Dashboard', icon: LayoutDashboard },
    { to: '/detect', label: 'AI Damage Detection', icon: Camera },
    { to: '/submit-report', label: 'Submit Report', icon: FilePlus2 },
    { to: '/my-reports', label: 'My Reports', icon: ClipboardList },
    { to: '/map', label: 'Road Damage Map', icon: MapPin },
    { to: '/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/chatbot', label: 'SARTHI AI Assistant', icon: Bot },
    { to: '/profile', label: 'My Profile', icon: UserCircle },
  ]

  const municipalLinks = [
    { to: '/municipal/dashboard', label: 'Authority Dashboard', icon: ShieldCheck },
    { to: '/municipal/reports', label: 'Manage Reports', icon: ClipboardList },
    { to: '/map', label: 'Geospatial Map', icon: MapPin },
    { to: '/analytics', label: 'Analytics & ETL', icon: BarChart3 },
    { to: '/detect', label: 'AI Inspection Lab', icon: Camera },
    { to: '/chatbot', label: 'SARTHI AI Assistant', icon: Bot },
    { to: '/profile', label: 'Officer Profile', icon: UserCircle },
  ]

  const links = user?.role === 'municipal' ? municipalLinks : citizenLinks

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-logo">SA</div>
          <div>
            <div className="brand-title">SARTHI AI</div>
            <div className="brand-sub">Road Intelligence Platform</div>
          </div>
          <button
            className="mobile-menu-btn"
            style={{ marginLeft: 'auto' }}
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={16} />
          </button>
        </div>

        <div className="nav-section-label">
          {user?.role === 'municipal' ? 'Municipal Authority' : 'Citizen Portal'}
        </div>

        <nav className="nav-list">
          {links.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="sidebar-footer">
          <div style={{ padding: '8px 10px', marginBottom: 8 }}>
            <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{user?.full_name}</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
              {user?.role === 'municipal' ? 'Municipal Officer' : 'Citizen Reporter'}
            </div>
          </div>
          <button className="btn btn-outline" style={{ width: '100%' }} onClick={handleLogout}>
            <LogOut size={16} />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button
              className="mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <h1 style={{ fontSize: '1.15rem', fontWeight: 700 }}>{title}</h1>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span className={`badge ${user?.role === 'municipal' ? 'badge-blue' : 'badge-teal'}`}>
              <Activity size={13} />
              {user?.role === 'municipal' ? 'Municipal Mode' : 'Citizen Mode'}
            </span>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>
    </div>
  )
}

