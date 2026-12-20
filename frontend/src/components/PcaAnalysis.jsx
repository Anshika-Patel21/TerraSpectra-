import { useEffect, useRef, useState } from 'react'
import { parsePcaResult, validatePcaInput } from '../utils/pcaAnalysis'
import './ImagePrediction.css'
import './HyperspectralPrediction.css'
import './SpectralAnalysis.css'

const apiBase = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '')

function VarianceChart({ components }) {
  const width = 720
  const height = 200
  const step = width / components.length
  const x = index => 55 + (index + 0.5) * step
  const y = percent => 220 - percent * height / 100
  return (
    <>
      <div className="analysis-chart-legend">
        <span><i className="analysis-key-blue" /> Individual variance</span>
        <span><i className="analysis-key-green" /> Cumulative variance</span>
      </div>
      <svg viewBox="0 0 800 275" width="100%" role="img" aria-label="Individual and cumulative explained variance by principal component">
        {[0, 25, 50, 75, 100].map(percent => (
          <g key={percent}>
            <line x1="55" x2="775" y1={y(percent)} y2={y(percent)} stroke="currentColor" opacity=".2" />
            <text x="48" y={y(percent) + 4} textAnchor="end" fontSize="12" fill="currentColor">{percent}%</text>
          </g>
        ))}
        {components.map((item, index) => (
          <rect key={item.number} x={x(index) - step * .38} y={y(item.percent)} width={step * .76}
            height={220 - y(item.percent)} fill="#3b82f6">
            <title>{`PC ${item.number}: ${item.percent.toFixed(3)}% individual; ${item.cumulative.toFixed(3)}% cumulative`}</title>
          </rect>
        ))}
        <polyline points={components.map((item, index) => `${x(index)},${y(item.cumulative)}`).join(' ')}
          fill="none" stroke="#22c55e" strokeWidth="2.5" />
        {components.length === 1 && <circle cx={x(0)} cy={y(components[0].cumulative)} r="4" fill="#22c55e" />}
        <text x="55" y="244" fontSize="12" fill="currentColor">1</text>
        <text x="775" y="244" textAnchor="end" fontSize="12" fill="currentColor">{components.length}</text>
        <text x="415" y="265" textAnchor="middle" fontSize="14" fill="currentColor">Principal component</text>
      </svg>
    </>
  )
}

export default function PcaAnalysis() {
  const [file, setFile] = useState(null)
  const [components, setComponents] = useState('30')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const requestRef = useRef(null)
  useEffect(() => () => requestRef.current?.abort(), [])

  function changeFile(event) {
    const selected = event.target.files[0] ?? null
    setResult(null)
    setError('')
    const invalid = selected ? validatePcaInput(selected, 1) : ''
    if (invalid) {
      setFile(null)
      event.target.value = ''
      setError(invalid)
      return
    }
    setFile(selected)
  }

  async function analyze(event) {
    event.preventDefault()
    if (requestRef.current) return
    setResult(null)
    const invalid = validatePcaInput(file, components)
    setError(invalid)
    if (invalid) return
    const controller = new AbortController()
    requestRef.current = controller
    setLoading(true)
    const body = new FormData()
    body.append('file', file)
    try {
      const response = await fetch(`${apiBase}/reduce-hyperspectral-pca?n_components=${Number(components)}`,
        { method: 'POST', body, signal: controller.signal })
      const data = await response.json().catch(() => null)
      if (!response.ok) {
        throw new Error(response.status === 404
          ? 'PCA API is unavailable. Run the latest integrated backend from main.'
          : typeof data?.detail === 'string' ? data.detail : `PCA analysis failed (${response.status}).`)
      }
      setResult({ ...parsePcaResult(data, components), filename: file.name })
    } catch (err) {
      if (err.name !== 'AbortError') setError(err instanceof TypeError ? 'Unable to connect to the PCA API.' : err.message)
    } finally {
      if (requestRef.current === controller) {
        requestRef.current = null
        if (!controller.signal.aborted) setLoading(false)
      }
    }
  }

  return (
    <section className="prediction-container spectral-analysis">
      <form className="prediction-upload-card" onSubmit={analyze}>
        <h2>Hyperspectral PCA Analysis</h2>
        <p>Reduce spectral dimensions and inspect how much variance is retained.</p>
        <input type="file" accept=".mat" aria-label="PCA hyperspectral MATLAB file" onChange={changeFile} disabled={loading} />
        {file && <p>{file.name} · {(file.size / 1048576).toFixed(2)} MiB</p>}
        <div className="hyperspectral-fields">
          <label>Principal components (1–204)
            <input type="number" min="1" max="204" step="1" required value={components} disabled={loading}
              onChange={event => { setComponents(event.target.value); setResult(null); setError('') }} />
          </label>
        </div>
        <button type="submit" disabled={!file || loading}>{loading ? 'Analyzing PCA…' : 'Run PCA Analysis'}</button>
        {error && <p className="prediction-error" role="alert">{error}</p>}
        <p className="forecast-note">PCA is exploratory dimensionality reduction. The existing classifiers still require their original 204-band inputs.</p>
      </form>
      <div className="prediction-result-card" aria-live="polite">
        <h2>PCA Results</h2>
        {result ? (
          <>
            <p className="analysis-filename">{result.filename}</p>
            <dl className="analysis-metrics">
              <div><dt>Original shape</dt><dd>{result.original.join(' × ')}</dd></div>
              <div><dt>Reduced shape</dt><dd>{result.reduced.join(' × ')}</dd></div>
              <div><dt>Variance retained</dt><dd>{result.retainedPercent.toFixed(2)}%</dd></div>
              <div><dt>Band reduction</dt><dd>{result.reductionPercent.toFixed(2)}%</dd></div>
            </dl>
            <VarianceChart components={result.components} />
            <details className="analysis-details">
              <summary>Component variance values</summary>
              <div className="analysis-table-wrap"><table><thead><tr><th>PC</th><th>Individual</th><th>Cumulative</th></tr></thead>
                <tbody>{result.components.map(item => <tr key={item.number}><td>{item.number}</td><td>{item.percent.toFixed(3)}%</td><td>{item.cumulative.toFixed(3)}%</td></tr>)}</tbody>
              </table></div>
            </details>
            <p className="forecast-note">These values describe variance in this cube, not disease accuracy. The API returns summary statistics, not a reduced raster download.</p>
          </>
        ) : <p>{loading ? 'Waiting for the backend to finish PCA.' : 'Upload a compatible cube to see its dimensionality reduction results.'}</p>}
      </div>
    </section>
  )
}
