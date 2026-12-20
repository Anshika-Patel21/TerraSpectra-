export const TERRAIN_SOURCE = 'terraspectra-elevation'
export const TERRAIN_POLYGONS = 'terraspectra-terrain-polygons'
export const TERRAIN_FILL = 'terraspectra-terrain-fill'
export const TERRAIN_LINE = 'terraspectra-terrain-line'

const riskStyles = {
  Low: '#4ade80',
  Medium: '#facc15',
  High: '#fb7185',
}

export function terrainSource(tiles = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png') {
  return {
    type: 'raster-dem',
    tiles: [tiles],
    encoding: 'terrarium',
    tileSize: 256,
    maxzoom: 15,
    attribution: '<a href="https://github.com/tilezen/joerd/blob/master/docs/attribution.md" target="_blank" rel="noopener noreferrer">Terrain: Mapzen / Tilezen and elevation data contributors</a>',
  }
}

// Reuse exactly the same geometry and metadata as Deck.gl. MapLibre native
// fill/line layers are draped over the elevation mesh rather than floating
// at zero elevation as a separate Deck.gl canvas would.
export function terrainFeatures(mode, pixels, tiles, uploaded) {
  const items = mode === 'risk' ? pixels : mode === 'raster'
    ? tiles.map(tile => ({ polygon: tile.geometry.coordinates[0], properties: tile.properties }))
    : uploaded
  return {
    type: 'FeatureCollection',
    features: items.map(item => {
      const properties = mode === 'risk' ? {
        id: item.id, zoneId: item.zoneId, zoneName: item.zoneName, risk: item.risk, riskScore: item.riskScore,
        fill: riskStyles[item.risk] ?? '#94a3b8', opacity: 0.64, line: '#ffffff', lineWidth: 1,
      } : {
        ...item.properties,
        fill: mode === 'raster' ? '#3b82f6' : '#0ea5e9',
        opacity: mode === 'raster' ? 0.25 : 0.33,
        line: mode === 'raster' ? '#2563eb' : '#0ea5e9',
        lineWidth: mode === 'raster' ? 2 : 3,
      }
      return { type: 'Feature', properties, geometry: { type: 'Polygon', coordinates: [item.polygon] } }
    }),
  }
}

export function applyTerrain(map, data, tiles) {
  if (!map.getSource(TERRAIN_SOURCE)) map.addSource(TERRAIN_SOURCE, terrainSource(tiles))
  const source = map.getSource(TERRAIN_POLYGONS)
  if (source) source.setData(data)
  else map.addSource(TERRAIN_POLYGONS, { type: 'geojson', data })
  if (!map.getLayer(TERRAIN_FILL)) {
    map.addLayer({
      id: TERRAIN_FILL, type: 'fill', source: TERRAIN_POLYGONS,
      paint: { 'fill-color': ['get', 'fill'], 'fill-opacity': ['get', 'opacity'] },
    })
  }
  if (!map.getLayer(TERRAIN_LINE)) {
    map.addLayer({
      id: TERRAIN_LINE, type: 'line', source: TERRAIN_POLYGONS,
      paint: { 'line-color': ['get', 'line'], 'line-width': ['get', 'lineWidth'] },
    })
  }
  if (map.getTerrain()?.source !== TERRAIN_SOURCE) map.setTerrain({ source: TERRAIN_SOURCE, exaggeration: 1 })
}

export function removeTerrain(map) {
  if (map.getTerrain()?.source === TERRAIN_SOURCE) map.setTerrain(null)
  if (map.getLayer(TERRAIN_LINE)) map.removeLayer(TERRAIN_LINE)
  if (map.getLayer(TERRAIN_FILL)) map.removeLayer(TERRAIN_FILL)
  if (map.getSource(TERRAIN_POLYGONS)) map.removeSource(TERRAIN_POLYGONS)
  if (map.getSource(TERRAIN_SOURCE)) map.removeSource(TERRAIN_SOURCE)
}
