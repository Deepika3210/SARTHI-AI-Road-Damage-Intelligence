import React from 'react'

const STATUS_CLASS = {
  Pending: 'badge-warning',
  'Under Review': 'badge-blue',
  'In Progress': 'badge-teal',
  Resolved: 'badge-success',
  Rejected: 'badge-danger',
}

const SEVERITY_CLASS = {
  Low: 'badge-muted',
  Medium: 'badge-blue',
  High: 'badge-warning',
  Critical: 'badge-danger',
}

export function StatusBadge({ status }) {
  return <span className={`badge ${STATUS_CLASS[status] || 'badge-muted'}`}>{status}</span>
}

export function SeverityBadge({ severity }) {
  return <span className={`badge ${SEVERITY_CLASS[severity] || 'badge-muted'}`}>{severity}</span>
}

