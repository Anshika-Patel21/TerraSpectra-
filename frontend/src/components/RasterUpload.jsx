import SpectralProfile from './SpectralProfile'
import { useState, useRef, useEffect } from 'react'
import './ImagePrediction.css'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000'
).replace(/\/+$/, '')

function RasterUpload({ onViewMap, onInspection }) {
  const [file, setFile] = useState(null)
  const [error, setError] = useState('')
  const [metadata, setMetadata] = useState(null)
  const [loading, setLoading] = useState(false)
  const requestRef = useRef(null)

  useEffect(() => {
    return () => requestRef.current?.abort()
  }, [])

  const handleFileChange = (event) => {
    const selected = event.target.files[0]

    setFile(null)
    setError('')
    setMetadata(null)

    if (!selected) return

    if (!/\.(tif|tiff)$/i.test(selected.name)) {
      setError('Please select a TIFF or GeoTIFF file.')
      event.target.value = ''
      return
    }

    if (selected.size === 0) {
      setError('The selected raster is empty.')
      event.target.value = ''
      return
    }

    if (selected.size > 50 * 1024 * 1024) {
      setError('Raster exceeds the current 50 MB upload limit.')
      event.target.value = ''
      return
    }

    setFile(selected)
  }

  const handleInspect = async () => {
    if (!file || loading) return

    setLoading(true)
    setError('')
    setMetadata(null)

    const controller = new AbortController()
    requestRef.current = controller

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(
        `${API_BASE_URL}/inspect-raster`,
        {
          method: 'POST',
          body: formData,
          signal: controller.signal,
        }
      )

      const data = await response.json().catch(() => null)

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === 'string'
            ? data.detail
            : `Raster inspection failed (${response.status}).`
        )
      }

      const info = data?.metadata

      if (
        !info ||
        ![info.width, info.height, info.band_count].every(
          value => Number.isInteger(value) && value > 0
        )
      ) {
        throw new Error('Invalid raster metadata response.')
      }

      setMetadata(info)
      onInspection?.({
        ...info,
        filename: file.name,
        inspectedAt: new Date().toISOString()
      })

    } catch (err) {
      if (err.name === 'AbortError') return

      setError(
        err instanceof TypeError
          ? 'Unable to connect to the raster API.'
          : err.message
      )
    } finally {
      if (requestRef.current === controller) {
        requestRef.current = null
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }
  }

  return (
    <section className="prediction-container">
      <div className="prediction-upload-card">
        <h2>Hyperspectral Raster Upload</h2>

        <p>Upload a TIFF or GeoTIFF for spectral and spatial inspection.</p>

        <input
          type="file"
          accept=".tif,.tiff"
          onChange={handleFileChange}
          disabled={loading}
          aria-label="Select raster file"
        />

        {file && (
          <div>
            <h3>Selected Raster</h3>
            <p>Filename: {file.name}</p>
            <p>Size: {(file.size / 1024 / 1024).toFixed(2)} MB</p>
          </div>
        )}

        <button
          type="button"
          onClick={handleInspect}
          disabled={!file || loading}
        >
          {loading ? 'Inspecting Raster...' : 'Inspect Raster'}
        </button>

        {error && (
          <p className="prediction-error" role="alert">
            {error}
          </p>
        )}

        <p className="forecast-note">
          Metadata inspection only. Hyperspectral disease
          prediction is not yet available.
        </p>
      </div>

      {metadata && (
        <div className="prediction-result-card">
          <h2>Raster Metadata</h2>

          {metadata.crs === 'EPSG:4326' &&
            metadata.has_georeferencing &&
            metadata.bounds && (
              <button
                type="button"
                onClick={() => onViewMap?.({
                  ...metadata,
                  filename: file.name,
                })}
              >
                View on GIS Map
              </button>
          )}

          {metadata.crs !== 'EPSG:4326' && (
            <p>
              Map visualization currently requires EPSG:4326.
            </p>
          )}

          <p>Width: {metadata.width} pixels</p>
          <p>Height: {metadata.height} pixels</p>
          <p>Spectral Bands: {metadata.band_count}</p>
          <p>CRS: {metadata.crs || 'Not available'}</p>
          <p>
            CRS Available:
            {metadata.has_georeferencing ? ' Yes' : ' No'}
          </p>
          <p>
            Data Types:
            {Array.isArray(metadata.data_types)
              ? ` ${[...new Set(metadata.data_types)].join(', ')}`
              : ' Unknown'}
          </p>

          <h3>Spatial Resolution</h3>
          <p>X: {metadata.resolution?.x ?? 'Unknown'}</p>
          <p>Y: {metadata.resolution?.y ?? 'Unknown'}</p>
          <p>Resolution is expressed in raster coordinate units.</p>

          <h3>Raster Boundaries</h3>
          <p>Left: {metadata.bounds?.left ?? 'Unknown'}</p>
          <p>Right: {metadata.bounds?.right ?? 'Unknown'}</p>
          <p>Top: {metadata.bounds?.top ?? 'Unknown'}</p>
          <p>Bottom: {metadata.bounds?.bottom ?? 'Unknown'}</p>
        </div>
      )}
          {metadata?.spectral_profile && (
        <SpectralProfile
          profile={metadata.spectral_profile}
          sampling={metadata.spectral_sampling}
        />
      )}
    </section>
  )
}

export default RasterUpload
