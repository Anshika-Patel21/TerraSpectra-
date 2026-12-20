function SpectralProfile({ profile, sampling }) {
  if (!Array.isArray(profile) || profile.length === 0) {
    return null
  }

  const valid = profile.filter(
    item => Number.isFinite(item.mean)
  )

  if (valid.length === 0) {
    return <p>No valid spectral samples available.</p>
  }

  const average = valid.reduce(
    (sum, item) => sum + item.mean, 0
  ) / valid.length

  const deviation = Math.sqrt(
    valid.reduce(
      (sum, item) => sum + (item.mean - average) ** 2, 0
    ) / valid.length
  )

  const anomalies = deviation > 0
    ? valid.filter(
        item => Math.abs(item.mean - average) / deviation > 3
      )
    : []

  const min = Math.min(...valid.map(item => item.mean))
  const max = Math.max(...valid.map(item => item.mean))
  const range = max - min || 1

  const x = band =>
    65 + ((band - 1) / Math.max(profile.length - 1, 1)) * 690

  const y = value =>
    max === min ? 130 : 230 - ((value - min) / range) * 200

  const points = valid.map(
    item => `${x(item.band)},${y(item.mean)}`
  ).join(' ')

  return (
    <section className="prediction-result-card"
      style={{ gridColumn: '1 / -1' }}>

      <h2>Spectral Profile Analysis</h2>

      <p>Sampled mean pixel values across spectral bands</p>

      <div className="anomaly-summary">
        <div className="anomaly-summary-card">
          <p>Total Bands</p>
          <h3>{profile.length}</h3>
        </div>

        <div className="anomaly-summary-card">
          <p>Mean-Value Outlier Bands</p>
          <h3>{anomalies.length}</h3>
        </div>

        <div className="anomaly-summary-card">
          <p>Sampling Resolution</p>
          <h3>{sampling?.width} x {sampling?.height}</h3>
        </div>
      </div>

      <svg
        viewBox="0 0 800 290"
        width="100%"
        role="img"
        aria-label="Mean pixel value by spectral band"
      >
        {[0, 1, 2, 3, 4].map(i => (
          <g key={i}>
            <line
              x1="65" x2="755"
              y1={30 + i * 50}
              y2={30 + i * 50}
              stroke="currentColor"
              opacity="0.15"
            />
            <text
              x="57"
              y={34 + i * 50}
              fill="currentColor"
              textAnchor="end"
              fontSize="12"
            >
              {(max - (max - min) * i / 4).toPrecision(4)}
            </text>
          </g>
        ))}

        <polyline
          points={points}
          fill="none"
          stroke="#22c55e"
          strokeWidth="2"
        />

        {anomalies.map(item => (
          <circle
            key={item.band}
            cx={x(item.band)}
            cy={y(item.mean)}
            r="5"
            fill="#ef4444"
          >
            <title>
              Band {item.band}: {item.mean.toPrecision(5)}
            </title>
          </circle>
        ))}

        <text x="65" y="252" fill="currentColor" fontSize="12">
          1
        </text>

        <text x="755" y="252" fill="currentColor"
          textAnchor="end" fontSize="12">
          {profile.length}
        </text>

        <text x="410" y="278" fill="currentColor"
          textAnchor="middle" fontSize="14">
          Spectral Band
        </text>
      </svg>

      <h3>Statistical Spectral Indicators</h3>

      <p>
        {anomalies.length > 0
          ? `Outlier bands: ${anomalies.map(item => item.band).join(', ')}`
          : 'No band-mean outliers detected by the selected threshold.'}
      </p>

      <p className="forecast-note">
        Exploratory analysis using a 3-standard-deviation
        threshold across band means. These statistical
        outliers are not validated chemical anomalies,
        crop stress or disease predictions.
      </p>
    </section>
  )
}

export default SpectralProfile
