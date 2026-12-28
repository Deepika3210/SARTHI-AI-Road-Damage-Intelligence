import React, { useEffect, useRef } from 'react'
import L from 'leaflet'
import { LocateFixed } from 'lucide-react'
import { useToast } from '../context/ToastContext'

// Fix default Leaflet marker icons in Vite builds
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const SEVERITY_COLORS = {
  Critical: '#EF4444',
  High: '#F59E0B',
  Medium: '#3B82F6',
  Low: '#22C55E',
}

export default function LeafletMap({
  markers = [],
  center = [12.9716, 77.5946],
  zoom = 12,
  height = 420,
  selectable = false,
  selectedPosition = null,
  onSelectPosition = null,
  onMarkerClick = null,
}) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const layerGroupRef = useRef(null)
  const selectedMarkerRef = useRef(null)
  const { notify } = useToast()

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return

    const map = L.map(containerRef.current, {
      center,
      zoom,
      zoomControl: true,
    })

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map)

    layerGroupRef.current = L.layerGroup().addTo(map)
    mapRef.current = map

    return () => {
      map.remove()
      mapRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    if (!map) return
    const handleClick = (e) => {
      if (selectable && onSelectPosition) {
        onSelectPosition({
          lat: Number(e.latlng.lat.toFixed(6)),
          lng: Number(e.latlng.lng.toFixed(6)),
        })
      }
    }
    map.on('click', handleClick)
    return () => map.off('click', handleClick)
  }, [selectable, onSelectPosition])

  useEffect(() => {
    const group = layerGroupRef.current
    const map = mapRef.current
    if (!group || !map) return

    group.clearLayers()

    markers.forEach((m) => {
      if (typeof m.latitude !== 'number' || typeof m.longitude !== 'number') return
      const color = SEVERITY_COLORS[m.severity] || '#14B8A6'
      const circle = L.circleMarker([m.latitude, m.longitude], {
        radius: 9,
        fillColor: color,
        color: '#F8FAFC',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.9,
      })

      const popupHtml = `
        <div style="min-width:200px;font-family:Inter,sans-serif;color:#0F172A">
          <div style="font-weight:700;margin-bottom:4px">${m.report_code || ''} — ${m.title || 'Road Report'}</div>
          <div style="font-size:12px;margin-bottom:2px"><b>Category:</b> ${m.damage_category || ''}</div>
          <div style="font-size:12px;margin-bottom:2px"><b>Severity:</b> ${m.severity || ''} | <b>Status:</b> ${m.status || ''}</div>
          <div style="font-size:12px;margin-bottom:4px"><b>Coords:</b> ${m.latitude.toFixed(5)}, ${m.longitude.toFixed(5)}</div>
          ${m.address ? `<div style="font-size:12px;color:#475569">${m.address}</div>` : ''}
        </div>
      `
      circle.bindPopup(popupHtml)
      if (onMarkerClick) {
        circle.on('click', () => onMarkerClick(m))
      }
      circle.addTo(group)
    })

    if (!selectable && markers.length > 0) {
      const valid = markers.filter((m) => typeof m.latitude === 'number' && typeof m.longitude === 'number')
      if (valid.length > 0) {
        const bounds = L.latLngBounds(valid.map((m) => [m.latitude, m.longitude]))
        map.fitBounds(bounds, { padding: [40, 40], maxZoom: 14 })
      }
    }
  }, [markers, selectable, onMarkerClick])

  useEffect(() => {
    const map = mapRef.current
    if (!map) return

    if (selectedMarkerRef.current) {
      map.removeLayer(selectedMarkerRef.current)
      selectedMarkerRef.current = null
    }

    if (selectable && selectedPosition?.lat && selectedPosition?.lng) {
      selectedMarkerRef.current = L.marker([selectedPosition.lat, selectedPosition.lng]).addTo(map)
      map.panTo([selectedPosition.lat, selectedPosition.lng])
    }
  }, [selectable, selectedPosition])

  const locateUser = () => {
    if (!navigator.geolocation) {
      notify('Geolocation is not supported by this browser.', 'warning')
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(6))
        const lng = Number(pos.coords.longitude.toFixed(6))
        mapRef.current?.setView([lat, lng], 15)
        if (selectable && onSelectPosition) {
          onSelectPosition({ lat, lng })
        }
        notify(`Centered map to current location (${lat}, ${lng})`, 'success')
      },
      (err) => {
        notify(`Location permission denied or unavailable: ${err.message}`, 'warning')
      },
      { enableHighAccuracy: true, timeout: 10000 }
    )
  }

  return (
    <div style={{ position: 'relative' }}>
      <button
        type="button"
        onClick={locateUser}
        className="btn btn-outline btn-sm"
        style={{
          position: 'absolute',
          top: 12,
          right: 12,
          zIndex: 500,
          background: '#111C2E',
          borderColor: 'rgba(148,163,184,0.4)',
        }}
      >
        <LocateFixed size={15} />
        My Location
      </button>
      <div ref={containerRef} style={{ height, width: '100%' }} />
    </div>
  )
}

