import React from 'react'

export default function StatCard({ title, value, subtitle, icon: Icon, accent = 'var(--teal)' }) {
  return (
    <div className="card" style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
      <div>
        <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', fontWeight: 500 }}>{title}</div>
        <div style={{ fontSize: '1.75rem', fontWeight: 800, margin: '6px 0 4px', color: 'var(--text-primary)' }}>
          {value}
        </div>
        {subtitle && <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>{subtitle}</div>}
      </div>
      {Icon && (
        <div
          style={{
            width: 42,
            height: 42,
            borderRadius: 10,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: 'rgba(20, 184, 166, 0.12)',
            color: accent,
            flexShrink: 0,
          }}
        >
          <Icon size={21} />
        </div>
      )}
    </div>
  )
}

