

import { useState, useRef, useEffect } from 'react'
import './ImagePrediction.css'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000'
).replace(/\/+$/, '')

function ImagePrediction() {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const fileInputRef = useRef(null)
  const requestRef = useRef(null)

  useEffect(() => {
    return () => {
      if (preview) {
        URL.revokeObjectURL(preview)
      }
    }
  }, [preview])

  useEffect(() => {
    return () => {
      requestRef.current?.abort()
    }
  }, [])

  const handleFileChange = (event) => {
    if (loading) return

    const selectedFile = event.target.files[0]

    if (!selectedFile) return

    setResult(null)
    setError('')

    if (!['image/jpeg', 'image/png'].includes(selectedFile.type)) {
      setFile(null)
      setPreview('')
      event.target.value = ''
      setError('Please select a JPG, JPEG or PNG image.')
      return
    }

    if (selectedFile.size === 0) {
      setFile(null)
      setPreview('')
      event.target.value = ''
      setError('The selected image is empty.')
      return
    }

    setFile(selectedFile)
    setPreview(URL.createObjectURL(selectedFile))
  }

  const handleRemoveImage = () => {
    if (loading) return

    setFile(null)
    setPreview('')
    setResult(null)
    setError('')

    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const handlePredict = async () => {
    if (loading) return

    if (!file) {
      setError('Please upload an image first.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    const controller = new AbortController()
    requestRef.current = controller

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(`${API_BASE_URL}/predict`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      })

      const data = await response.json().catch(() => null)

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === 'string'
            ? data.detail
            : `Prediction failed (${response.status}).`
        )
      }

      const validScore = (score) =>
        typeof score === 'number' &&
        Number.isFinite(score) &&
        score >= 0 &&
        score <= 1

      if (
        !data ||
        typeof data.predicted_disease !== 'string' ||
        !validScore(data.confidence) ||
        !data.probabilities ||
        typeof data.probabilities !== 'object' ||
        Array.isArray(data.probabilities) ||
        Object.keys(data.probabilities).length === 0 ||
        !Object.values(data.probabilities).every(validScore)
      ) {
        throw new Error('Invalid prediction response from the server.')
      }

      setResult(data)

    } catch (err) {
      if (err.name === 'AbortError') return

      setError(
        err instanceof TypeError
          ? 'Unable to connect to the prediction API. Please check whether the backend is running.'
          : err.message || 'Prediction failed.'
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
        <h2>Upload Grapevine Leaf Image</h2>

        <p>
          Select an RGB grapevine leaf image for AI-powered
          disease classification.
        </p>

        <input
          ref={fileInputRef}
          type="file"
          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
          onChange={handleFileChange}
          disabled={loading}
        />

        {preview && (
          <div className="prediction-preview">
            <img src={preview} alt="Selected grapevine leaf" />

            <button
              type="button"
              onClick={handleRemoveImage}
              disabled={loading}
            >
              Remove Image
            </button>
          </div>
        )}

        <button
          type="button"
          onClick={handlePredict}
          disabled={!file || loading}
        >
          {loading ? (
            <>
              <span className="prediction-spinner"></span>
              Analyzing Image...
            </>
          ) : (
            'Predict Disease'
          )}
        </button>

        {error && (
          <p className="prediction-error" role="alert">
            {error}
          </p>
        )}
      </div>

      {result && (
        <div className="prediction-result-card">
          <h2>Prediction Result</h2>

          <h3>{result.predicted_disease}</h3>

          <p>
            Confidence: {(result.confidence * 100).toFixed(2)}%
          </p>

          <h3>Class Probabilities</h3>

          {Object.entries(result.probabilities).map(([name, score]) => (
            <div className="probability-item" key={name}>
              <div className="probability-row">
                <span>{name}</span>
                <strong>{(score * 100).toFixed(2)}%</strong>
              </div>

              <div className="probability-track">
                <div
                  className="probability-fill"
                  style={{
                    width: `${score * 100}%`,
                  }}
                />
              </div>
            </div>
          ))}

          <p className="prediction-model">
            Model: {result.model_name || 'Not specified'}
          </p>

          <p className="forecast-note">
            This result is an RGB image classification,
            not a hyperspectral analysis or future disease forecast.
          </p>
        </div>
      )}
    </section>
  )
}

export default ImagePrediction
