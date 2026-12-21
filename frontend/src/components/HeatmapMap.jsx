import { canViewRaster } from '../utils/rasterValidation'
import { getMapPerspective, getPerspectiveCameraOptions } from '../utils/mapPerspective'
import { applyTerrain, removeTerrain, terrainFeatures, TERRAIN_FILL, TERRAIN_SOURCE } from '../utils/mapTerrain'
import { applyClassificationLayer, removeClassificationLayer, classificationAt, downloadClassification } from '../utils/rasterClassification'
import { ClassificationLegend } from './RasterClassificationResult'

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
  classifiedRaster,
}) {
  const mapContainer = useRef(null)
  const mapRef = useRef(null)
  const overlayRef = useRef(null)

  const [mapReady, setMapReady] = useState(false)
  const [styleReady, setStyleReady] = useState(false)
  const [terrainEnabled, setTerrainEnabled] = useState(false)
  const [terrainError, setTerrainError] = useState('')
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

    map.on('style.load', () => setStyleReady(true))
    map.on('error', event => {
      if (event.sourceId === TERRAIN_SOURCE || event.source?.id === TERRAIN_SOURCE) {
        setTerrainError('Elevation tiles could not be loaded. Showing the flat map instead.')
        setTerrainEnabled(false)
      }
    })

    map.on('load', () => {
      setStyleReady(true)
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
    if (!mapReady || !styleReady || !overlayRef.current || !mapRef.current) return
    const map = mapRef.current
    removeClassificationLayer(map)

    if (mapMode === 'classification' && classifiedRaster?.bounds) {
      overlayRef.current.setProps({ layers: [], onHover: null, onClick: null })
      if (terrainEnabled) {
        try {
          applyTerrain(map, { type: 'FeatureCollection', features: [] },
            import.meta.env.VITE_TERRAIN_TILE_URL || undefined)
        } catch {
          queueMicrotask(() => {
            if (mapRef.current === map) {
              setTerrainError('Terrain could not be initialized. Showing the flat map instead.')
              setTerrainEnabled(false)
            }
          })
        }
      } else removeTerrain(map)
      applyClassificationLayer(map, classifiedRaster)
      const hover = event => {
        const pixel = classificationAt(classifiedRaster, event.lngLat.lng, event.lngLat.lat)
        setHoveredPixel(pixel ? { ...pixel, mode: 'classification', x: event.point.x, y: event.point.y } : null)
      }
      const leave = () => setHoveredPixel(null)
      map.on('mousemove', hover)
      map.on('mouseout', leave)
      return () => {
        map.off('mousemove', hover)
        map.off('mouseout', leave)
      }
    }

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

    const uploadedData = validBounds ? [{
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
      }] : []

    const uploadedLayer = new PolygonLayer({
      id: 'uploaded-raster-layer',
      data: uploadedData,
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

    const selectRiskZone = (zoneId) => {
      if (mapMode !== 'risk') return
      const selectedFeature = farmZones.features.find(
        feature => feature.properties.id === zoneId
      )
      if (selectedFeature) onZoneSelect?.(selectedFeature.properties)
    }

    if (terrainEnabled) {
      try {
        applyTerrain(map, terrainFeatures(mapMode, visiblePixels, rasterTiles.features, uploadedData),
          import.meta.env.VITE_TERRAIN_TILE_URL || undefined)
        overlayRef.current.setProps({ layers: [], onHover: null, onClick: null })
        const featureAt = event => map.getLayer(TERRAIN_FILL)
          ? map.queryRenderedFeatures(event.point, { layers: [TERRAIN_FILL] })[0]
          : null
        const hover = event => {
          const properties = featureAt(event)?.properties
          setHoveredPixel(properties ? {
            ...(mapMode === 'risk' ? properties : { properties }),
            mode: mapMode, x: event.point.x, y: event.point.y,
          } : null)
        }
        const click = event => {
          const feature = featureAt(event)
          if (feature) selectRiskZone(feature.properties.zoneId)
        }
        const leave = () => setHoveredPixel(null)
        map.on('mousemove', hover)
        map.on('click', click)
        map.on('mouseout', leave)
        return () => {
          map.off('mousemove', hover)
          map.off('click', click)
          map.off('mouseout', leave)
        }
      } catch (error) {
        console.warn('Terrain initialization failed:', error)
        // Restore flat rendering on the next React update; do not hide the map.
        queueMicrotask(() => {
          if (mapRef.current === map) {
            setTerrainError('Terrain could not be initialized. Showing the flat map instead.')
            setTerrainEnabled(false)
          }
        })
      }
    }

    removeTerrain(map)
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

        selectRiskZone(info.object.zoneId)
      },
    })
  }, [mapReady, styleReady, terrainEnabled, riskFilter, onZoneSelect, mapMode, uploadedRaster, classifiedRaster])

  useEffect(() => {
    if (!mapReady || !mapRef.current) return

    if (mapMode === 'classification' && classifiedRaster?.bounds) {
      const b = classifiedRaster.bounds
      mapRef.current.fitBounds([[b.left, b.bottom], [b.right, b.top]],
        { padding: 50, duration: 800, maxZoom: 18, pitch: mapRef.current.getPitch(), bearing: mapRef.current.getBearing() })
    } else if (mapMode === 'uploaded') {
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
  }, [mapReady, mapMode, uploadedRaster, classifiedRaster])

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
    if (!mapReady || !styleReady || !mapRef.current || nextBasemap === basemap) return

    setHoveredPixel(null)
    setStyleReady(false)
    // A full style reload is needed to re-add the DEM and draped layers.
    mapRef.current.setStyle(
      nextBasemap === 'satellite' ? satelliteStyle : streetStyle,
      { diff: false }
    )
    setBasemap(nextBasemap)
  }

  const handlePerspectiveChange = (nextPerspective) => {
    if (!mapReady || !mapRef.current) return

    // Tilt only the camera; retain the current center, zoom and overlays.
    setHoveredPixel(null)
    mapRef.current.easeTo(getPerspectiveCameraOptions(nextPerspective))
  }

  const handleTerrainChange = () => {
    if (!mapReady || !styleReady || !mapRef.current) return
    setHoveredPixel(null)
    setTerrainError('')
    if (!terrainEnabled) mapRef.current.easeTo(getPerspectiveCameraOptions('tilted'))
    setTerrainEnabled(value => !value)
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
            {mapMode === 'classification' ? 'Crop Classification Map' : mapMode === 'uploaded'
              ? 'Uploaded Raster Coverage'
              : mapMode === 'raster'
              ? 'Geospatial Raster Validation'
              : 'Farm Risk Heatmap'}
          </h3>

          <p>
            {mapMode === 'classification' ? 'Predicted Salinas crop and land-cover classes — not disease risk' : mapMode === 'uploaded'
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
          <button type="button" className="heatmap-mode-button"
            aria-pressed={mapMode === 'classification'}
            disabled={!classifiedRaster?.bounds}
            onClick={() => handleModeChange('classification')}>
            Crop Classification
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
          disabled={!mapReady || !styleReady}
          onClick={() => handleBasemapChange('street')}
        >
          Street Map
        </button>

        <button
          type="button"
          className="heatmap-mode-button"
          aria-pressed={basemap === 'satellite'}
          disabled={!mapReady || !styleReady}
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
          disabled={!mapReady || !styleReady}
          onClick={() => handlePerspectiveChange('top-down')}
        >
          2D View
        </button>
        <button
          type="button"
          className="heatmap-mode-button"
          aria-pressed={perspective === 'tilted'}
          disabled={!mapReady || !styleReady}
          onClick={() => handlePerspectiveChange('tilted')}
          title="Tilt the map camera to 55 degrees; use the terrain control to enable elevation"
        >
          3D Perspective
        </button>
      </div>

      <div className="heatmap-mode-controls" role="group" aria-label="Terrain elevation"
        style={{ marginBottom: '12px', alignItems: 'center' }}>
        <button type="button" className="heatmap-mode-button" aria-pressed={terrainEnabled}
          disabled={!mapReady || !styleReady} onClick={handleTerrainChange}>
          {terrainEnabled ? 'Disable 3D Terrain' : 'Enable 3D Terrain'}
        </button>
        <span className="terrain-note">{terrainEnabled
          ? 'Elevation enabled · external DEM tiles required'
          : 'Optional real elevation mesh (not crop risk)'}</span>
      </div>
      {terrainError && <p className="terrain-note" role="status">{terrainError}</p>}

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
            {mapMode === 'classification' ? (
              <>
                <strong>{hoveredPixel.name}</strong>
                <span>Class: {hoveredPixel.id} · Row {hoveredPixel.row}, Column {hoveredPixel.column}</span>
              </>
            ) : mapMode !== 'risk' ? (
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

      {mapMode === 'classification' && classifiedRaster ? (
        <section className="classification-map-legend" aria-label="Crop classification map legend">
          <p>{classifiedRaster.filename} · {classifiedRaster.classified.toLocaleString()} classified pixels</p>
          <ClassificationLegend result={classifiedRaster} />
          <div className="crop-class-actions">
            <button type="button" onClick={() => downloadClassification(classifiedRaster)}>Download classification GeoTIFF</button>
          </div>
          <p className="terrain-note">Model-predicted classes, not validated crop health or disease forecasts.</p>
        </section>
      ) : <div className="heatmap-legend">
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
      </div>}
    </div>
  )
}

export default HeatmapMap
