import React, { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Camera, CheckCircle, FilePlus2, ScanSearch, Upload, VideoOff } from 'lucide-react'
import Layout from '../components/Layout'
import { useToast } from '../context/ToastContext'
import { detectionAPI, resolveMediaUrl } from '../services/api'

export default function AIDetectionPage() {
  const [modelStatus, setModelStatus] = useState(null)
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [confidence, setConfidence] = useState(0.25)
  const [running, setRunning] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const [cameraActive, setCameraActive] = useState(false)
  const videoRef = useRef(null)
  const streamRef = useRef(null)

  const { notify } = useToast()
  const navigate = useNavigate()

  useEffect(() => {
    detectionAPI.status().then((r) => setModelStatus(r.data)).catch(() => {})
    return () => stopCamera()
  }, [])

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    setCameraActive(false)
  }

  const startCamera = async () => {
    setError('')
    if (!navigator.mediaDevices?.getUserMedia) {
      notify('Camera API unavailable in this browser; please upload an image file.', 'warning')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
      streamRef.current = stream
      setCameraActive(true)
      setTimeout(() => {
        if (videoRef.current) videoRef.current.srcObject = stream
      }, 50)
    } catch (err) {
      notify(`Camera access denied: ${err.message}`, 'error')
    }
  }

  const captureFrame = () => {
    const video = videoRef.current
    if (!video) return
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth || 640
    canvas.height = video.videoHeight || 480
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height)
    canvas.toBlob((blob) => {
      if (!blob) return
      const file = new File([blob], `camera_capture_${Date.now()}.jpg`, { type: 'image/jpeg' })
      setSelectedFile(file)
      setPreviewUrl(URL.createObjectURL(blob))
      setResult(null)
      stopCamera()
      notify('Captured photo from camera.', 'success')
    }, 'image/jpeg', 0.92)
  }

  const onFileChange = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setSelectedFile(file)
    setPreviewUrl(URL.createObjectURL(file))
    setResult(null)
    setError('')
  }

  const runDetection = async () => {
    if (!selectedFile) {
      setError('Please select or capture a road image first.')
      return
    }
    setRunning(true)
    setError('')
    try {
      const res = await detectionAPI.detect(selectedFile, confidence)
      setResult(res.data)
      notify('AI analysis completed.', 'success')
    } catch (err) {
      const msg = err.response?.data?.detail || 'AI detection failed.'
      setError(msg)
      notify(msg, 'error')
    } finally {
      setRunning(false)
    }
  }

  return (
    <Layout title="AI Road Damage Detection">
      {/* Model Status Banner */}
      {modelStatus && (
        <div
          className={`alert ${modelStatus.is_custom_road_model ? 'alert-success' : 'alert-warning'}`}
          style={{ marginBottom: 20 }}
        >
          <ScanSearch size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <b>YOLO Engine Status:</b> {modelStatus.model_status} ({modelStatus.model_name}) —{' '}
            {modelStatus.is_custom_road_model
              ? 'Custom RDD2022 road-damage weights loaded for D00, D10, D20, and D40.'
              : 'Using pretrained fallback YOLO weights because custom RDD2022 weights (models/weights/best.pt) have not been trained yet. Real inference is performed without fabricated scores.'}
          </div>
        </div>
      )}

      <div className="grid-2">
        {/* Upload & Camera Card */}
        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 14 }}>1. Upload or Capture Road Image</h2>

          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 16 }}>
            <label className="btn btn-outline" style={{ cursor: 'pointer' }}>
              <Upload size={16} />
              Choose Image File
              <input type="file" accept="image/*" onChange={onFileChange} hidden />
            </label>

            {!cameraActive ? (
              <button type="button" className="btn btn-outline" onClick={startCamera}>
                <Camera size={16} /> Open Camera
              </button>
            ) : (
              <>
                <button type="button" className="btn btn-primary" onClick={captureFrame}>
                  <Camera size={16} /> Capture Frame
                </button>
                <button type="button" className="btn btn-danger" onClick={stopCamera}>
                  <VideoOff size={16} /> Stop Camera
                </button>
              </>
            )}
          </div>

          {cameraActive && (
            <div style={{ marginBottom: 14 }}>
              <video
                ref={videoRef}
                autoPlay
                playsInline
                style={{ width: '100%', borderRadius: 10, border: '1px solid var(--border-strong)' }}
              />
            </div>
          )}

          {previewUrl ? (
            <div style={{ marginBottom: 16 }}>
              <img
                src={previewUrl}
                alt="Road preview"
                style={{ width: '100%', maxHeight: 340, objectFit: 'contain', borderRadius: 10, background: '#0B1220' }}
              />
            </div>
          ) : (
            <div
              style={{
                height: 220,
                borderRadius: 10,
                border: '2px dashed var(--border-strong)',
                display: 'grid',
                placeItems: 'center',
                color: 'var(--text-secondary)',
                marginBottom: 16,
              }}
            >
              No road image selected yet (JPG, PNG, WEBP, BMP)
            </div>
          )}

          <div className="form-group">
            <label className="form-label">Confidence Threshold: {confidence.toFixed(2)}</label>
            <input
              type="range"
              min="0.10"
              max="0.85"
              step="0.05"
              value={confidence}
              onChange={(e) => setConfidence(Number(e.target.value))}
            />
          </div>

          {error && <div className="alert alert-danger" style={{ marginBottom: 12 }}>{error}</div>}

          <button type="button" className="btn btn-primary" style={{ width: '100%' }} onClick={runDetection} disabled={running || !selectedFile}>
            <ScanSearch size={17} />
            {running ? 'Running YOLO Inference...' : 'Run AI Road Damage Detection'}
          </button>
        </div>

        {/* Detection Output Card */}
        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 14 }}>2. Detection Output & Bounding Boxes</h2>

          {!result ? (
            <div style={{ padding: 40, textAlign: 'center', color: 'var(--text-secondary)' }}>
              Run detection on an image to inspect YOLO bounding boxes, confidence scores, and annotated output.
            </div>
          ) : (
            <div>
              <div className="alert alert-info" style={{ marginBottom: 14 }}>
                <CheckCircle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
                <div>{result.message}</div>
              </div>

              <div style={{ marginBottom: 14 }}>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 6 }}>
                  Annotated Image Output ({result.image_width} x {result.image_height} px)
                </div>
                <img
                  src={resolveMediaUrl(result.annotated_image_url)}
                  alt="Annotated road damage"
                  style={{ width: '100%', maxHeight: 300, objectFit: 'contain', borderRadius: 10, background: '#0B1220' }}
                />
              </div>

              <div className="grid-2" style={{ gap: 10, marginBottom: 14 }}>
                <div className="card" style={{ padding: 12, background: 'var(--bg-input)' }}>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Primary Classification</div>
                  <div style={{ fontWeight: 700 }}>{result.primary_category}</div>
                </div>
                <div className="card" style={{ padding: 12, background: 'var(--bg-input)' }}>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Max Confidence</div>
                  <div style={{ fontWeight: 700 }}>
                    {result.max_confidence != null ? `${(result.max_confidence * 100).toFixed(1)}%` : 'N/A'}
                  </div>
                </div>
              </div>

              {result.detections?.length > 0 && (
                <div className="table-wrap" style={{ marginBottom: 16 }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Code</th>
                        <th>Label</th>
                        <th>Confidence</th>
                        <th>BBox [x1,y1,x2,y2]</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.detections.map((d, i) => (
                        <tr key={i}>
                          <td><span className="badge badge-teal">{d.damage_code}</span></td>
                          <td>{d.label}</td>
                          <td>{(d.confidence * 100).toFixed(1)}%</td>
                          <td style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                            {d.bbox_xyxy.join(', ')}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <button
                type="button"
                className="btn btn-secondary"
                style={{ width: '100%' }}
                onClick={() => navigate('/submit-report', { state: { detection: result } })}
              >
                <FilePlus2 size={16} />
                Use This Scan to Submit Road Report
              </button>
            </div>
          )}
        </div>
      </div>
    </Layout>
  )
}

