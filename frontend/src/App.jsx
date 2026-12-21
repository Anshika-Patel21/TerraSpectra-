import './App.css'
import './components/ImagePrediction.css'
import './components/SpectralAnalysis.css'
import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import FarmSummary from './components/FarmSummary'
import ChemicalAnomalies from './components/ChemicalAnomalies'
import Sidebar from './components/Sidebar'
import Header from './components/Header'
import MetricCard from './components/MetricCard'
import RiskAnalytics from './components/RiskAnalytics'
import RiskChart from './components/RiskChart'
import PredictionOverview from './components/PredictionOverview'
import ForecastChart from './components/ForecastChart'
import ZonePrediction from './components/ZonePrediction'

import {
  farmSummary,
  getHighRiskPercentage,
} from './data/riskData'

import { farmZones } from './data/farmZones'

const HeatmapMap = lazy(() => import('./components/HeatmapMap'))
const ImagePrediction = lazy(() => import('./components/ImagePrediction'))
const HyperspectralPrediction = lazy(() => import('./components/HyperspectralPrediction'))
const RasterUpload = lazy(() => import('./components/RasterUpload'))
const PcaAnalysis = lazy(() => import('./components/PcaAnalysis'))
const HistoricalTimeline = lazy(() => import('./components/HistoricalTimeline'))

function App() {
  const [riskFilter, setRiskFilter] = useState(() => {
  return localStorage.getItem('terraSpectraRiskFilter') || 'All'
})
useEffect(() => {
  localStorage.setItem('terraSpectraRiskFilter', riskFilter)
}, [riskFilter])
  const [selectedZone, setSelectedZone] = useState(null)
  const [activeTab, setActiveTab] = useState('Overview')
  const [mapMode, setMapMode] = useState('risk')
  const [uploadedRaster, setUploadedRaster] = useState(null)
  const [classifiedRaster, setClassifiedRaster] = useState(null)

  const [rasterHistory, setRasterHistory] = useState(() => {
    try {
      const saved = JSON.parse(
        localStorage.getItem('terraSpectraRasterHistory') || '[]'
      )
      return Array.isArray(saved) ? saved : []
    } catch {
      return []
    }
  })

  useEffect(() => {
    try {
      localStorage.setItem(
        'terraSpectraRasterHistory',
        JSON.stringify(rasterHistory)
      )
    } catch (error) {
      console.warn('Unable to persist raster history:', error)
    }
  }, [rasterHistory])

  const [theme, setTheme] = useState(() => {
  return localStorage.getItem('terraSpectraTheme') || 'dark'
})

useEffect(() => {
  localStorage.setItem('terraSpectraTheme', theme)
}, [theme])
  const filteredZones = useMemo(() => {
    if (riskFilter === 'All') {
      return farmZones
    }

    return {
      ...farmZones,
      features: farmZones.features.filter(
        (feature) => feature.properties.risk === riskFilter
      ),
    }
  }, [riskFilter])

  const handleRiskFilterChange = (risk) => {
  setRiskFilter(risk)

  if (
    selectedZone &&
    risk !== 'All' &&
    selectedZone.risk !== risk
  ) {
    setSelectedZone(null)
  }
}

  return (
    <div className={`dashboard ${theme}`}>
      <Sidebar
         activeTab={activeTab}
         onNavigate={setActiveTab}
      />

      <div className="main-area">
        <Header />

        <main className="content">
        <Suspense fallback={<p className="analysis-loading" role="status">Loading dashboard section…</p>}>
          {activeTab === 'Overview' && (
  <>
          <div className="page-heading">
            <div>
              <h1>Welcome to TerraSpectra</h1>
              <p>Hyperspectral Crop Monitoring & Risk Analysis</p>
            </div>

             <span className="demo-label">SAMPLE MAP</span>
          </div>

          <div className="metrics-grid">
            <MetricCard
              title="Total Monitored Area"
              value={farmSummary.totalArea.toLocaleString()}
              unit="acres"
              description="Illustrative farm area"
            />

            <MetricCard
              title="High-Risk Area"
              value={farmSummary.highRiskArea}
              unit="acres"
              description={`${getHighRiskPercentage()}% of monitored area · Synthetic risk estimate`}
              variant="high-risk"
            />

            <MetricCard
              title="Monitored Zones"
              value={farmSummary.monitoredZones}
              unit="zones"
              description="Sample monitoring zones"
            />
          </div>
<FarmSummary />
          <section className="map-section">
            <div className="section-heading">
              <div>
                <h2>{mapMode === 'classification' ? 'Crop Classification Overview' : mapMode === 'uploaded' ? 'Uploaded Raster Overview' : mapMode === 'raster' ? 'Raster Validation Overview' : 'Geospatial Risk Overview'}</h2>
                <p>{mapMode === 'classification' ? 'Model-predicted crop and land-cover categories' : mapMode === 'uploaded' ? 'Uploaded raster boundary visualization' : mapMode === 'raster' ? 'Geospatial tile boundary validation' : 'Sample crop risk visualization'}</p>
              </div>

              <span className="demo-label">{mapMode === 'classification' ? 'MODEL CLASSIFICATION' : mapMode === 'uploaded' ? 'UPLOADED DATA' : mapMode === 'raster' ? 'VALIDATION' : 'DEMO DATA'}</span>
            </div>

            {mapMode === 'risk' && (
<div className="risk-filter-controls">
              <span>Filter risk:</span>

              {['All', 'Low', 'Medium', 'High'].map((risk) => (
                <button
                  key={risk}
                  className={riskFilter === risk ? 'active' : ''}
                  onClick={() => handleRiskFilterChange(risk)}
                >
                  {risk}
                </button>
              ))}
            </div>
)}

            <Suspense fallback={<p className="analysis-loading" role="status">Loading GIS map…</p>}>
            <HeatmapMap
              riskFilter={riskFilter}
              onZoneSelect={setSelectedZone}
              mapMode={mapMode}
              onMapModeChange={setMapMode}
              uploadedRaster={uploadedRaster}
              classifiedRaster={classifiedRaster}
            />
            </Suspense>
          </section>

          <RiskAnalytics />

          <RiskChart />
          <ChemicalAnomalies />
          <PredictionOverview zones={filteredZones} />

          <ForecastChart zones={filteredZones} />

          {mapMode === 'risk' && (
<ZonePrediction selectedZone={selectedZone} />
)}
          </>
)}

{activeTab === 'GIS Map' && (
  <>
    <div className="page-heading">
      <div>
        <h1>{mapMode === 'classification' ? 'Geospatial Crop Classification' : mapMode === 'uploaded' ? 'Uploaded Raster Coverage' : mapMode === 'raster' ? 'Raster Tile Validation' : 'Geospatial Risk Map'}</h1>
        <p>{mapMode === 'classification' ? 'Explore predicted Salinas crop classes at their raster locations' : mapMode === 'uploaded' ? 'Explore uploaded raster boundaries and coverage' : mapMode === 'raster' ? 'Inspect geospatial tile alignment and boundaries' : 'Explore sample crop risk across farm zones'}</p>
      </div>
      <span className="demo-label">{mapMode === 'classification' ? 'MODEL CLASSIFICATION' : mapMode === 'uploaded' ? 'UPLOADED DATA' : mapMode === 'raster' ? 'VALIDATION' : 'DEMO DATA'}</span>
    </div>

    {mapMode === 'risk' && (
<div className="risk-filter-controls">
      <span>Filter risk:</span>
      {['All', 'Low', 'Medium', 'High'].map((risk) => (
        <button
          key={risk}
          className={riskFilter === risk ? 'active' : ''}
          onClick={() => handleRiskFilterChange(risk)}
        >
          {risk}
        </button>
      ))}
    </div>
)}

    <Suspense fallback={<p className="analysis-loading" role="status">Loading GIS map…</p>}>
            <HeatmapMap
      riskFilter={riskFilter}
      onZoneSelect={setSelectedZone}
              mapMode={mapMode}
              onMapModeChange={setMapMode}
              uploadedRaster={uploadedRaster}
              classifiedRaster={classifiedRaster}
    />
    </Suspense>

    {mapMode === 'risk' && (
<ZonePrediction selectedZone={selectedZone} />
)}
  </>
)}

{activeTab === 'Analytics' && (
  <>
    <div className="page-heading">
      <div>
        <h1>Farm Analytics</h1>
        <p>Risk distribution and spectral anomaly indicators</p>
      </div>
      <span className="demo-label">SAMPLE MAP</span>
    </div>

    <FarmSummary />
    <RiskAnalytics />
    <RiskChart />
    <ChemicalAnomalies />
    <PredictionOverview zones={filteredZones} />
    <ForecastChart zones={filteredZones} />
  </>
)}
{activeTab === 'AI Disease Detection' && (
  <>
    <div className="page-heading">
      <div>
        <h1>AI Disease Detection</h1>
        <p>Upload a crop image for AI-powered disease classification</p>
      </div>
    </div>

    <ImagePrediction />
<HyperspectralPrediction />
    <PcaAnalysis />
    <RasterUpload
      onClassification={(result) => {
        setClassifiedRaster(result)
        if (result.mapError) {
          setMapMode(previous => previous === 'classification' ? 'risk' : previous)
        }
      }}
      onViewClassification={(result) => {
        if (result.mapError) return
        setClassifiedRaster(result)
        setMapMode('classification')
        setActiveTab('GIS Map')
      }}
      onInspection={(record) => {
        setRasterHistory(previous => [...previous, record].slice(-20))
      }}
      onViewMap={(raster) => {
        setUploadedRaster(raster)
        setMapMode('uploaded')
        setActiveTab('GIS Map')
      }}
    />
  </>
)}
{activeTab === 'Historical Data' && (
  <>
    <div className="page-heading">
      <div>
        <h1>Historical Data</h1>
        <p>Review previous raster inspections and spectral profiles</p>
      </div>
    </div>

    <HistoricalTimeline
      records={rasterHistory}
      onViewMap={(raster) => {
        setUploadedRaster(raster)
        setMapMode('uploaded')
        setActiveTab('GIS Map')
      }}
    />
  </>
)}


{activeTab === 'Settings' && (
  <>
    <div className="page-heading">
      <div>
        <h1>Settings</h1>
        <p>Manage your dashboard preferences and configuration</p>
      </div>
      <span className="demo-label">CONFIGURATION</span>
    </div>

    <div className="settings-grid">

      <section className="settings-card">
        <h2>Map Preferences</h2>
        <p className="settings-description">
          Configure your GIS map behaviour
        </p>

        <div className="settings-row">
          <div>
            <h3>Default Risk Filter</h3>
            <p>Choose your preferred risk category</p>
          </div>

          <select
            value={riskFilter}
            onChange={(e) => {
              setRiskFilter(e.target.value)
              setSelectedZone(null)
            }}
          >
            <option value="All">All Risks</option>
            <option value="Low">Low</option>
            <option value="Medium">Medium</option>
            <option value="High">High</option>
          </select>
        </div>

        <div className="settings-row">
          <div>
            <h3>Reset Map</h3>
            <p>Clear selected zones and risk filters</p>
          </div>

          <button
            className="settings-button"
            onClick={() => {
              setRiskFilter('All')
              setSelectedZone(null)
            }}
          >
            Reset Filters
          </button>
        </div>
      </section>

      <section className="settings-card">
        <h2>Display Preferences</h2>
        <p className="settings-description">
          Current dashboard display configuration
        </p>

        <div className="settings-row">
          <div>
            <h3>Dashboard Theme</h3>
            <p>Current application appearance</p>
            <select
  value={theme}
  onChange={(e) => setTheme(e.target.value)}
>
  <option value="dark">Dark Mode</option>
  <option value="light">Light Mode</option>
</select>
          </div>
          <span className="settings-status">
  {theme === 'dark' ? 'Dark Mode' : 'Light Mode'}
</span>
        </div>

       <div className="settings-row">
  <div>
    <h3>Data Labels</h3>
    <p>Synthetic data indicators remain visible for transparency</p>
  </div>

  <span className="settings-status">
    Always Visible
  </span>
</div>
      </section>

      <section className="settings-card">
        <h2>About TerraSpectra</h2>
        <p className="settings-description">
          Application information
        </p>

        <div className="settings-row">
          <h3>Application</h3>
          <span>TerraSpectra</span>
        </div>

        <div className="settings-row">
          <h3>Version</h3>
          <span>Development</span>
        </div>

        <div className="settings-row">
          <h3>Data Mode</h3>
          <span className="demo-label">SAMPLE MAP</span>
        </div>
      </section>

    </div>
  </>
)}

</Suspense>
</main>
</div>
</div>
)
}

export default App
