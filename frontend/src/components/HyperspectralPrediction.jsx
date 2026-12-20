import { useState, useRef, useEffect } from 'react'
import './ImagePrediction.css'
import './HyperspectralPrediction.css'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000'
).replace(/\/+$/, '')

function HyperspectralPrediction() {
  const [file, setFile] = useState(null)
  const [row, setRow] = useState('15')
  const [col, setCol] = useState('15')
  const [model, setModel] = useState('3dcnn')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const requestRef = useRef(null)

  useEffect(() => {
    return () => requestRef.current?.abort()
  }, [])

  const handleFileChange = (event) => {
    const selected = event.target.files[0]

    setFile(null)
    setResult(null)
    setError('')

    if (!selected) return

    if (!/\.mat$/i.test(selected.name)) {
      setError('Please upload a MATLAB .mat file.')
      event.target.value = ''
      return
    }

    if (!selected.size || selected.size > 150 * 1024 * 1024) {
      setError('File must be non-empty and below 150 MB.')
      event.target.value = ''
      return
    }

    setFile(selected)
  }

  const handlePredict = async () => {
    if (!file || loading) return

    setResult(null)
    setError('')

    if (
      !/^\d+$/.test(row) ||
      !/^\d+$/.test(col) ||
      !Number.isSafeInteger(Number(row)) ||
      !Number.isSafeInteger(Number(col))
    ) {
      setError('Row and column must be non-negative integers.')
      return
    }

    setLoading(true)

    const controller = new AbortController()
    requestRef.current = controller

    const endpoint = model === 'hybrid'
      ? '/predict-hyperspectral-hybrid'
      : '/predict-hyperspectral'

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(
        `${API_BASE_URL}${endpoint}?row=${row}&col=${col}`,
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
            : `Classification failed (${response.status}).`
        )
      }

      if (
        !data?.predicted_class_name ||
        !Number.isFinite(data.confidence) ||
        data.confidence < 0 ||
        data.confidence > 1 ||
        !Array.isArray(data.input_shape)
      ) {
        throw new Error('Invalid prediction response.')
      }

      setResult({
        ...data,
        row,
        col,
        modelLabel: model === 'hybrid'
          ? 'Hybrid 3D-CNN + DeiT'
          : 'Hyperspectral 3D-CNN',
      })
    } catch (err) {
      if (err.name === 'AbortError') return

      setError(
        err instanceof TypeError
          ? 'Unable to connect to the hyperspectral API.'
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
    <section className="prediction-container hyperspectral-panel">
      <div className="prediction-upload-card">
        <h2>Hyperspectral Crop Classification</h2>

        <p>
          Classify a selected pixel using a 204-band
          Salinas-compatible hyperspectral cube.
        </p>

        <input
          type="file"
          accept=".mat"
          onChange={handleFileChange}
          disabled={loading}
          aria-label="Select hyperspectral MATLAB file"
        />

        {file && (
          <p>
            {file.name} — {(file.size / 1024 / 1024).toFixed(2)} MB
          </p>
        )}

        <div className="hyperspectral-fields">
          <label>
            Classification Model
            <select
              value={model}
              disabled={loading}
              onChange={(e) => {
                setModel(e.target.value)
                setResult(null)
                setError('')
              }}
            >
              <option value="3dcnn">Hyperspectral 3D-CNN</option>
              <option value="hybrid">Hybrid 3D-CNN + DeiT</option>
            </select>
          </label>

          <div className="hyperspectral-coordinates">
            <label>
              Pixel Row
              <input
                type="number"
                min="0"
                step="1"
                value={row}
                disabled={loading}
                onChange={(e) => {
                  setRow(e.target.value)
                  setResult(null)
                  setError('')
                }}
              />
            </label>

            <label>
              Pixel Column
              <input
                type="number"
                min="0"
                step="1"
                value={col}
                disabled={loading}
                onChange={(e) => {
                  setCol(e.target.value)
                  setResult(null)
                  setError('')
                }}
              />
            </label>
          </div>
        </div>

        <button
          type="button"
          disabled={!file || loading}
          onClick={handlePredict}
        >
          {loading && <span className="prediction-spinner" />}
          {loading ? 'Classifying...' : 'Classify Pixel'}
        </button>

        {error && (
          <p className="prediction-error" role="alert">
            {error}
          </p>
        )}

        <p className="forecast-note">
          Coordinates are zero-based pixel indices, not GPS
          coordinates. This model classifies crop and land-cover
          categories, not crop diseases.
        </p>
      </div>

      <div className="prediction-result-card" aria-live="polite">
        <h2>Hyperspectral Classification Result</h2>

        {!result && (
          <p>Upload a cube and classify a pixel to view results.</p>
        )}

        {result && (
          <>
            <h3>{result.predicted_class_name}</h3>

            <div className="probability-row">
              <span>Model Confidence</span>
              <strong>
                {(result.confidence * 100).toFixed(2)}%
              </strong>
            </div>

            <div className="probability-track">
              <div
                className="probability-fill"
                style={{ width: `${result.confidence * 100}%` }}
              />
            </div>

            <p>Class ID: {result.dataset_class_id}</p>
            <p>Model: {result.modelLabel}</p>
            <p>Class taxonomy: {result.dataset}</p>
            <p>Input shape: {result.input_shape.join(' × ')}</p>
            <p>Spectral bands: {result.input_shape[2]}</p>
            <p>Pixel: Row {result.row}, Column {result.col}</p>
            <p>Filename: {result.filename}</p>

            <p className="forecast-note">
              Confidence is not model accuracy. Synthetic inputs
              do not establish real agricultural predictions.
              Disease forecasting is not provided by this model.
            </p>
          </>
        )}
      </div>
    </section>
  )
}

export default HyperspectralPrediction