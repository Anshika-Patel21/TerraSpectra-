import { canViewRaster, getRasterMapError } from '../utils/rasterValidation'
import { useState } from 'react'
import SpectralProfile from './SpectralProfile'
import SpectralComparison from './SpectralComparison'

function HistoricalTimeline({ records, onViewMap }) {
  const [position, setPosition] = useState(null)

  if (!records.length) {
    return (
      <section className="prediction-result-card">
        <h2>No inspection records yet</h2>
        <p>Inspect a raster in AI Disease Detection to begin recording history.</p>
      </section>
    )
  }

  const index = Math.min(position ?? records.length - 1, records.length - 1)
  const record = records[index]

  return (
    <section className="anomaly-section">
      <div className="section-heading">
        <div>
          <h2>Historical Raster Timeline</h2>
          <p>Explore previously inspected raster datasets</p>
        </div>
        <span className="demo-label">LOCAL INSPECTION HISTORY</span>
      </div>

      <div className="prediction-result-card">
        <h3>Inspection {index + 1} of {records.length}</h3>

        <input
          type="range"
          min="0"
          max={records.length - 1}
          step="1"
          value={index}
          disabled={records.length < 2}
          onChange={event => setPosition(Number(event.target.value))}
          aria-label="Historical inspection timeline"
          style={{ width: '100%', accentColor: '#22c55e', margin: '20px 0' }}
        />

        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <span>Earliest inspection</span>
          <span>Latest inspection</span>
        </div>

        <h2 style={{ marginTop: '24px' }}>{record.filename}</h2>
        <p>Inspected: {new Date(record.inspectedAt).toLocaleString()}</p>

        <div className="anomaly-summary">
          <div className="anomaly-summary-card">
            <p>Spectral Bands</p>
            <h3>{record.band_count}</h3>
          </div>

          <div className="anomaly-summary-card">
            <p>Raster Dimensions</p>
            <h3>{record.width} x {record.height}</h3>
          </div>

          <div className="anomaly-summary-card">
            <p>Coordinate System</p>
            <h3>{record.crs || 'Unavailable'}</h3>
          </div>
        </div>

        {!canViewRaster(record) && <p>{getRasterMapError(record)}</p>}
        {canViewRaster(record) && (
          <button
            type="button"
            onClick={() => onViewMap(record)}
            style={{
              background: '#16a34a',
              color: 'white',
              padding: '12px 20px',
              border: 0,
              borderRadius: '8px',
              cursor: 'pointer'
            }}
          >
            View Historical Raster on GIS Map
          </button>
        )}

        <p className="forecast-note">
          Dates represent inspection times, not satellite acquisition
          dates. Records are stored locally in this browser and do not
          establish historical disease progression.
        </p>
      </div>

      <SpectralProfile
        profile={record.spectral_profile}
        sampling={record.spectral_sampling}
      />
      <SpectralComparison key={index} records={records} currentIndex={index} />
    </section>
  )
}

export default HistoricalTimeline
