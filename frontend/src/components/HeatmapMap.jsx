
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
}) {
  const mapContainer = useRef(null)
  const mapRef = useRef(null)
  const overlayRef = useRef(null)

  const [mapReady, setMapReady] = useState(false)
  const [hoveredPixel, setHoveredPixel] = useState(null)

  useEffect(() => {
    if (!mapContainer.current) return

    const map = new Map({
      container: mapContainer.current,
      style: 'https://tiles.openfreemap.org/styles/liberty',
      center: [79.957, 23.185],
      zoom: 12.5,
      pitch: 0,
      bearing: 0,
      antialias: true,
    })

    mapRef.current = map

    map.addControl(new NavigationControl(), 'top-right')

    map.on('load', () => {
      const overlay = new MapLibreOverlay({
        interleaved: true,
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

    overlayRef.current.setProps({
      layers: [
        mapMode === 'raster' ? rasterLayer : heatmapLayer,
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
        if (!info.object || mapMode === 'raster') return

        const selectedFeature = farmZones.features.find(
          (feature) =>
            feature.properties.id === info.object.zoneId
        )

        if (selectedFeature) {
          onZoneSelect?.(selectedFeature.properties)
        }
      },
    })
  }, [mapReady, riskFilter, onZoneSelect, mapMode])

  useEffect(() => {
    if (!mapReady || !mapRef.current) return

    if (mapMode === 'raster') {
      mapRef.current.fitBounds(
        [[79.95, 23.18], [79.96, 23.19]],
        { padding: 50, duration: 800 }
      )
    } else {
      mapRef.current.flyTo({
        center: [79.957, 23.185],
        zoom: 12.5,
        duration: 800,
      })
    }
  }, [mapReady, mapMode])

  const handleModeChange = (mode) => {
    setHoveredPixel(null)
    onMapModeChange?.(mode)
  }

  return (
    <div className="heatmap-wrapper">
      <div className="heatmap-heading">
        <div>
          <h3>
            {mapMode === 'raster'
              ? 'Geospatial Raster Validation'
              : 'Farm Risk Heatmap'}
          </h3>

          <p>
            {mapMode === 'raster'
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
        </div>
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
            {mapMode === 'raster' ? (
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
        {mapMode === 'raster' ? (
          <>
            <span>
              <i style={{ background: '#2563eb' }} />
              Extracted Raster Boundary
            </span>
            <span>
              {rasterTiles.features.length} Tiles | WGS 84 | 3 Bands
            </span>
            <span>Validation data — not disease predictions</span>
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

