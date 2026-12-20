import test from 'node:test'
import assert from 'node:assert/strict'
import { applyTerrain, removeTerrain, terrainFeatures, terrainSource, TERRAIN_SOURCE, TERRAIN_POLYGONS, TERRAIN_FILL, TERRAIN_LINE } from '../src/utils/mapTerrain.js'

const polygon = [[0,0],[1,0],[1,1],[0,1],[0,0]]
const pixel = { id: 'P1', zoneId: 2, zoneName: 'Zone B', risk: 'Medium', riskScore: 50, polygon }
const tile = { geometry: { coordinates: [polygon] }, properties: { id: 'tile1', width: 32, height: 32 } }
const uploaded = { polygon, properties: { id: 'image.tif', bandCount: 204 } }

test('terrain source uses a real Terrarium DEM and attribution', () => {
  const source = terrainSource()
  assert.equal(source.type, 'raster-dem')
  assert.equal(source.encoding, 'terrarium')
  assert.match(source.tiles[0], /elevation-tiles-prod\/terrarium/)
  assert.match(source.attribution, /Mapzen/)
  assert.equal(terrainSource('https://example.test/{z}/{x}/{y}.png').tiles[0], 'https://example.test/{z}/{x}/{y}.png')
})

test('preserves polygon coordinates and picking properties in all three modes', () => {
  for (const [mode, id] of [['risk', 'P1'], ['raster', 'tile1'], ['uploaded', 'image.tif']]) {
    const { features } = terrainFeatures(mode, [pixel], [tile], [uploaded])
    assert.equal(features.length, 1)
    assert.equal(features[0].properties.id, id)
    assert.deepEqual(features[0].geometry.coordinates, [polygon])
    if (mode === 'risk') assert.equal(features[0].properties.zoneId, 2)
    if (mode === 'uploaded') assert.equal(features[0].properties.bandCount, 204)
  }
  assert.deepEqual(terrainFeatures('uploaded', [], [], []).features, [])
})

test('terrain setup is idempotent, refreshes overlays, and removes cleanly', () => {
  const sources = new Map()
  const layers = new Map()
  let terrain = null
  let lastData
  const map = {
    getSource: id => sources.get(id),
    addSource: (id, spec) => sources.set(id, { ...spec, setData: data => { lastData = data } }),
    removeSource: id => sources.delete(id),
    getLayer: id => layers.get(id),
    addLayer: spec => layers.set(spec.id, spec),
    removeLayer: id => layers.delete(id),
    getTerrain: () => terrain,
    setTerrain: value => { terrain = value },
  }
  const data = terrainFeatures('risk', [pixel], [], [])
  applyTerrain(map, data)
  assert.equal(terrain.source, TERRAIN_SOURCE)
  assert.equal(sources.size, 2)
  assert.equal(layers.size, 2)
  assert.equal(layers.get(TERRAIN_FILL).source, TERRAIN_POLYGONS)
  assert.equal(layers.get(TERRAIN_LINE).source, TERRAIN_POLYGONS)
  const updated = terrainFeatures('uploaded', [], [], [uploaded])
  applyTerrain(map, updated)
  assert.deepEqual(lastData, updated)
  removeTerrain(map)
  assert.equal(terrain, null)
  assert.equal(sources.size, 0)
  assert.equal(layers.size, 0)
})
