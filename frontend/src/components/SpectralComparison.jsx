import { useState } from 'react'
import { compareSpectralProfiles, groupConsecutiveBands } from '../utils/spectralComparison'
import './SpectralAnalysis.css'

function ComparisonGraph({ comparison }) {
  const { points, bandCount } = comparison
  const values = points.flatMap(point => [point.selected, point.baseline])
  const min = Math.min(...values)
  const max = Math.max(...values)
  const x = band => 65 + ((band - 1) / Math.max(bandCount - 1, 1)) * 700
  const y = value => max === min ? 120 : 220 - (value - min) / (max - min) * 200
  const groups = groupConsecutiveBands(points)
  return (
    <svg viewBox="0 0 800 275" width="100%" role="img" aria-label="Selected and reference mean spectral values on a common scale">
      {[0, 1, 2, 3, 4].map(i => <g key={i}>
        <line x1="65" x2="765" y1={20 + i * 50} y2={20 + i * 50} stroke="currentColor" opacity=".2" />
        <text x="58" y={24 + i * 50} textAnchor="end" fill="currentColor" fontSize="12">{(max - (max - min) * i / 4).toPrecision(4)}</text>
      </g>)}
      {[['baseline', '#3b82f6'], ['selected', '#22c55e']].map(([key, color]) =>
        groups.map(group => group.length === 1
          ? <circle key={key + group[0].band} cx={x(group[0].band)} cy={y(group[0][key])} r="4" fill={color} />
          : <polyline key={key + group[0].band} points={group.map(item => `${x(item.band)},${y(item[key])}`).join(' ')}
              fill="none" stroke={color} strokeWidth="2" />))}
      <text x="65" y="245" fill="currentColor" fontSize="12">1</text>
      <text x="765" y="245" textAnchor="end" fill="currentColor" fontSize="12">{bandCount}</text>
      <text x="415" y="267" textAnchor="middle" fill="currentColor" fontSize="14">Spectral band index</text>
    </svg>
  )
}

export default function SpectralComparison({ records, currentIndex }) {
  const [referenceIndex, setReferenceIndex] = useState('')
  const options = records.map((record, index) => ({ record, index })).filter(item => item.index !== currentIndex)
  if (options.length === 0) return <p className="forecast-note">Inspect another raster to compare spectral profiles.</p>
  const reference = options.find(item => String(item.index) === referenceIndex)
  const comparison = reference ? compareSpectralProfiles(records[currentIndex], reference.record) : null
  return (
    <section className="prediction-result-card spectral-analysis">
      <h2>Historical Spectral Comparison</h2>
      <p>Compare sampled band means from the selected inspection with another inspection.</p>
      <label className="analysis-comparison-select">Reference inspection
        <select value={reference ? referenceIndex : ''} onChange={event => setReferenceIndex(event.target.value)}>
          <option value="">Select an inspection</option>
          {options.map(({ record, index }) => <option key={index} value={index}>{record.filename} · {new Date(record.inspectedAt).toLocaleString()}</option>)}
        </select>
      </label>
      {comparison?.error && <p role="alert">{comparison.error}</p>}
      {comparison && !comparison.error && (
        <>
          {!comparison.sameGrid && <p role="status">Spatial grids differ or georeferencing is unavailable; interpret this as an exploratory profile comparison only.</p>}
          <dl className="analysis-metrics">
            <div><dt>Matched bands</dt><dd>{comparison.points.length} / {comparison.bandCount}</dd></div>
            <div><dt>Mean absolute difference</dt><dd>{comparison.meanAbsoluteDelta.toPrecision(4)}</dd></div>
            <div><dt>Largest absolute difference</dt><dd>Band {comparison.largest.band}: {Math.abs(comparison.largest.delta).toPrecision(4)}</dd></div>
          </dl>
          <div className="analysis-chart-legend">
            <span><i className="analysis-key-green" /> Selected: {records[currentIndex].filename}</span>
            <span><i className="analysis-key-blue" /> Reference: {reference.record.filename}</span>
          </div>
          <ComparisonGraph comparison={comparison} />
          <details className="analysis-details">
            <summary>Compare values by band</summary>
            <div className="analysis-table-wrap"><table><thead><tr><th>Band</th><th>Selected</th><th>Reference</th><th>Difference</th></tr></thead>
              <tbody>{comparison.points.map(point => <tr key={point.band}><td>{point.band}</td><td>{point.selected.toPrecision(5)}</td><td>{point.baseline.toPrecision(5)}</td><td>{point.delta.toPrecision(5)}</td></tr>)}</tbody>
            </table></div>
          </details>
        </>
      )}
      <p className="forecast-note">Band indices do not establish matching wavelengths. Meaningful comparisons require compatible sensors, units, calibration and acquisition conditions. Inspection dates and differences do not demonstrate crop health progression.</p>
    </section>
  )
}
