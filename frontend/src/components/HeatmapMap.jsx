import { canViewRaster } from '../utils/rasterValidation'
import { getMapPerspective, getPerspectiveCameraOptions } from '../utils/mapPerspective'

import './HeatmapMap.css'

import { useEffect, useRef, useState } from 'react'
import {
  Map,
  NavigationControl,
  setWorkerUrl,
} from 'maplibre-gl'

import { MapLibreOverlay } from '@deck.gl/maplibre'
import { PolygonLayer } from '@deck.gl/layers'

import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'

import { heatmapData } from '../data/heatmapData'
import { farmZones } from '../data/farmZones'
import rasterTiles from '../data/rasterTiles.json'

import 'maplibre-gl/dist/maplibre-gl.css'

setWorkerUrl(maplibreWorkerUrl)

const streetStyle = 'https://tiles.openfreemap.org/styles/liberty'

const satelliteStyle = {
  version: 8,
  sources: {
    satellite: {
      type: 'raster',
      tiles: [
        'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
      ],
      tileSize: 256,
      maxzoom: 19,
      attribution: 'Imagery © Esri and its imagery providers',
    },
  },
  layers: [
    {
      id: 'satellite-imagery',
      type: 'raster',
      source: 'satellite',
    },
  ],
}

const riskColors = {
  Low: [74, 222, 128, 170],
  Medium: [250, 204, 21, 180],
  High: [251, 113, 133, 190],
}

function HeatmapMap({
  riskFilter,
  onZoneSelect,
  mapMode = 'risk',
  onMapModeChange,
  uploadedRaster,
}) {
  const mapContainer = useRef(null)
  const mapRef = useRef(null)
  const overlayRef = useRef(null)

  const [mapReady, setMapReady] = useState(false)
  const [basemap, setBasemap] = useState('street')
  const [perspective, setPerspective] = useState('top-down')
  const [hoveredPixel, setHoveredPixel] = useState(null)

  useEffect(() => {
    if (!mapContainer.current) return

    const map = new Map({
      container: mapContainer.current,
      style: streetStyle,
      center: [79.957, 23.185],
      zoom: 12.5,
      pitch: 0,
      bearing: 0,
      antialias: true,
    })

    mapRef.current = map

    map.addControl(new NavigationControl(), 'top-right')

    // Keep the controls in sync when users tilt the map manually.
    map.on('pitchend', () => {
      setPerspective(getMapPerspective(map.getPitch()))
    })

    map.on('load', () => {
      const overlay = new MapLibreOverlay({
        interleaved: false,
        layers: [],
      })

      overlayRef.current = overlay
      map.addControl(overlay)
      setMapReady(true)
    })

    return () => {
      map.remove()
      mapRef.current = null
      overlayRef.current = null
    }
  }, [])

  useEffect(() => {
    if (!mapReady || !overlayRef.current) return

    const visiblePixels = heatmapData.filter((pixel) => {
      return riskFilter === 'All' || pixel.risk === riskFilter
    })

    const heatmapLayer = new PolygonLayer({
      id: 'farm-heatmap-layer',
      data: visiblePixels,
      getPolygon: (pixel) => pixel.polygon,
      getFillColor: (pixel) => riskColors[pixel.risk],
      getLineColor: [255, 255, 255, 180],
      getLineWidth: 1,
      lineWidthUnits: 'pixels',
      filled: true,
      stroked: true,
      pickable: true,
      autoHighlight: true,
      highlightColor: [255, 255, 255, 100],
    })

    const rasterLayer = new PolygonLayer({
      id: 'raster-validation-layer',
      data: rasterTiles.features,
      getPolygon: (feature) => feature.geometry.coordinates[0],
      getFillColor: [59, 130, 246, 65],
      getLineColor: [37, 99, 235, 255],
      getLineWidth: 2,
      lineWidthUnits: 'pixels',
      filled: true,
      stroked: true,
      pickable: true,
      autoHighlight: true,
      highlightColor: [96, 165, 250, 150],
    })

    const bounds = uploadedRaster?.bounds

    const validBounds = canViewRaster(uploadedRaster)

    const uploadedLayer = new PolygonLayer({
      id: 'uploaded-raster-layer',
      data: validBounds ? [{
        polygon: [
          [bounds.left, bounds.bottom],
          [bounds.right, bounds.bottom],
          [bounds.right, bounds.top],
          [bounds.left, bounds.top],
          [bounds.left, bounds.bottom],
        ],
        properties: {
          id: uploadedRaster.filename,
          width: uploadedRaster.width,
          height: uploadedRaster.height,
          crs: uploadedRaster.crs,
          bandCount: uploadedRaster.band_count,
        },
      }] : [],
      getPolygon: item => item.polygon,
      getFillColor: [14, 165, 233, 85],
      getLineColor: [14, 165, 233, 255],
      getLineWidth: 3,
      lineWidthUnits: 'pixels',
      filled: true,
      stroked: true,
      pickable: true,
      autoHighlight: true,
    })

    overlayRef.current.setProps({
      layers: [
        mapMode === 'uploaded' ? uploadedLayer : mapMode === 'raster' ? rasterLayer : heatmapLayer,
      ],

      onHover: (info) => {
        if (info.object) {
          setHoveredPixel({
            ...info.object,
            x: info.x,
            y: info.y,
            mode: mapMode,
          })
        } else {
          setHoveredPixel(null)
        }
      },

      onClick: (info) => {
        if (!info.object || mapMode !== 'risk') return

        const selectedFeature = farmZones.features.find(
          (feature) =>
            feature.properties.id === info.object.zoneId
        )

        if (selectedFeature) {
          onZoneSelect?.(selectedFeature.properties)
        }
      },
    })
  }, [mapReady, riskFilter, onZoneSelect, mapMode, uploadedRaster])

  useEffect(() => {
    if (!mapReady || !mapRef.current) return

    if (mapMode === 'uploaded') {
      const b = uploadedRaster?.bounds
      if (canViewRaster(uploadedRaster)) {
        mapRef.current.fitBounds(
          [[b.left, b.bottom], [b.right, b.top]],
          { padding: 50, duration: 800, maxZoom: 18, pitch: mapRef.current.getPitch(), bearing: mapRef.current.getBearing() }
        )
      }
    } else if (mapMode === 'raster') {
      mapRef.current.fitBounds(
        [[79.95, 23.18], [79.96, 23.19]],
        { padding: 50, duration: 800, pitch: mapRef.current.getPitch(), bearing: mapRef.current.getBearing() }
      )
    } else {
      mapRef.current.flyTo({
        center: [79.957, 23.185],
        zoom: 12.5,
        duration: 800,
      })
    }
  }, [mapReady, mapMode, uploadedRaster])

  const bounds = uploadedRaster?.bounds
  const radians = Math.PI / 180

  const coverageAcres = canViewRaster(uploadedRaster)
      ? (6371008.8 ** 2 *
          Math.abs((bounds.right - bounds.left) * radians) *
          Math.abs(
            Math.sin(bounds.top * radians) -
            Math.sin(bounds.bottom * radians)
          )) / 4046.8564224
      : null

  const handleBasemapChange = (nextBasemap) => {
    if (!mapReady || !mapRef.current || nextBasemap === basemap) return

    setHoveredPixel(null)
    mapRef.current.setStyle(
      nextBasemap === 'satellite' ? satelliteStyle : streetStyle
    )
    setBasemap(nextBasemap)
  }

  const handlePerspectiveChange = (nextPerspective) => {
    if (!mapReady || !mapRef.current) return

    // Tilt only the camera; retain the current center, zoom and overlays.
    setHoveredPixel(null)
    mapRef.current.easeTo(getPerspectiveCameraOptions(nextPerspective))
  }

  const handleModeChange = (mode) => {
    setHoveredPixel(null)
    onMapModeChange?.(mode)
  }

  return (
    <div className="heatmap-wrapper">
      <div className="heatmap-heading">
        <div>
          <h3>
            {mapMode === 'uploaded'
              ? 'Uploaded Raster Coverage'
              : mapMode === 'raster'
              ? 'Geospatial Raster Validation'
              : 'Farm Risk Heatmap'}
          </h3>

          <p>
            {mapMode === 'uploaded'
              ? 'Uploaded raster boundary - metadata only'
              : mapMode === 'raster'
              ? `${rasterTiles.features.length} extracted GeoTIFF tile boundaries — EPSG:4326`
              : 'Pixel-level risk distribution — DEMO DATA'}
          </p>
        </div>

        <div className="heatmap-mode-controls">
          <button
            type="button"
            className="heatmap-mode-button"
            aria-pressed={mapMode === 'risk'}
            onClick={() => handleModeChange('risk')}
          >
            Risk Heatmap
          </button>

          <button
            type="button"
            className="heatmap-mode-button"
            aria-pressed={mapMode === 'raster'}
            onClick={() => handleModeChange('raster')}
          >
            Raster Validation
          </button>

          <button
            type="button"
            className="heatmap-mode-button"
            aria-pressed={mapMode === 'uploaded'}
            disabled={!uploadedRaster}
            onClick={() => handleModeChange('uploaded')}
          >
            Uploaded Raster
          </button>
        </div>
      </div>

      <div className="heatmap-mode-controls"
        style={{ marginBottom: '12px', alignItems: 'center' }}>
        <span>Basemap:</span>

        <button
          type="button"
          className="heatmap-mode-button"
          aria-pressed={basemap === 'street'}
          disabled={!mapReady}
          onClick={() => handleBasemapChange('street')}
        >
          Street Map
        </button>

        <button
          type="button"
          className="heatmap-mode-button"
          aria-pressed={basemap === 'satellite'}
          disabled={!mapReady}
          onClick={() => handleBasemapChange('satellite')}
        >
          Satellite Map
        </button>
      </div>

      <div className="heatmap-mode-controls"
        role="group"
        aria-label="Map perspective"
        style={{ marginBottom: '12px', alignItems: 'center' }}>
        <span>Perspective:</span>
        <button
          type="button"
          className="heatmap-mode-button"
          aria-pressed={perspective === 'top-down'}
          disabled={!mapReady}
          onClick={() => handlePerspectiveChange('top-down')}
        >
          2D View
        </button>
        <button
          type="button"
          className="heatmap-mode-button"
          aria-pressed={perspective === 'tilted'}
          disabled={!mapReady}
          onClick={() => handlePerspectiveChange('tilted')}
          title="Tilt the map camera to 55 degrees; terrain elevation is not rendered"
        >
          3D Perspective
        </button>
      </div>

      <div className="heatmap-map-container">
        <div ref={mapContainer} className="heatmap-map" />

        {hoveredPixel && hoveredPixel.mode === mapMode && (
          <div
            className="heatmap-tooltip"
            style={{
              left: hoveredPixel.x + 12,
              top: hoveredPixel.y + 12,
            }}
          >
            {mapMode !== 'risk' ? (
              <>
                <strong>{hoveredPixel.properties?.id}</strong>
                <span>
                  Size: {hoveredPixel.properties?.width} ×{' '}
                  {hoveredPixel.properties?.height} pixels
                </span>
                <span>CRS: {hoveredPixel.properties?.crs}</span>
                <span>Bands: {hoveredPixel.properties?.bandCount}</span>
              </>
            ) : (
              <>
                <strong>{hoveredPixel.id}</strong>
                <span>{hoveredPixel.zoneName}</span>
                <span>Risk: {hoveredPixel.risk}</span>
                <span>Risk Score: {hoveredPixel.riskScore}%</span>
              </>
            )}
          </div>
        )}
      </div>

      <div className="heatmap-legend">
        {mapMode !== 'risk' ? (
          <>
            <span>
              <i style={{ background: '#2563eb' }} />
              Extracted Raster Boundary
            </span>
            <span>
              {mapMode === 'uploaded' ? uploadedRaster?.filename + ' | ' + uploadedRaster?.band_count + ' Bands' : rasterTiles.features.length + ' Tiles | WGS 84 | 3 Bands'}
            </span>
            {mapMode === 'uploaded' && coverageAcres !== null && (
              <span>
                Estimated bounding-box area: {coverageAcres.toFixed(2)} acres
              </span>
            )}
            <span>Boundary visualization - not disease predictions</span>
          </>
        ) : (
          <>
            <span><i className="legend-low" /> Low Risk</span>
            <span><i className="legend-medium" /> Medium Risk</span>
            <span><i className="legend-high" /> High Risk</span>
          </>
        )}
      </div>
    </div>
  )
}

export default HeatmapMap
