import test from 'node:test'
import assert from 'node:assert/strict'
import {
  getClassificationInputError, getClassificationMapError, summarizeClasses, cropRgba,
  classificationAt, classificationCoordinates, matchBounds, applyClassificationLayer,
  removeClassificationLayer, CLASSIFICATION_LAYER, CLASSIFICATION_SOURCE,
} from '../src/utils/rasterClassification.js'

const bounds = { left: 79.95, bottom: 23.18, right: 79.96, top: 23.19 }
const metadata = { width: 10, height: 10, band_count: 204, has_georeferencing: true, crs: 'EPSG:4326',
  bounds, transform: [.001, 0, 79.95, 0, -.001, 23.19] }

test('allows only compatible, bounded full raster inputs', () => {
  assert.equal(getClassificationInputError(metadata), '')
  assert.match(getClassificationInputError({ ...metadata, band_count: 3 }), /204/)
  assert.match(getClassificationInputError({ ...metadata, width: 4 }), /5 × 5/)
  assert.match(getClassificationInputError({ ...metadata, width: 513, height: 513 }), /262,144/)
  assert.match(getClassificationInputError(null), /Inspect/)
})

test('requires valid north-up EPSG:4326 georeferencing for GIS only', () => {
  assert.equal(getClassificationMapError(metadata), '')
  assert.match(getClassificationMapError({ ...metadata, crs: 'EPSG:32643' }), /EPSG:4326/)
  assert.match(getClassificationMapError({ ...metadata, transform: [.001, .01, 79.95, 0, -.001, 23.19] }), /north-up/)
  assert.match(getClassificationMapError({ ...metadata, bounds: { ...bounds, right: 181 } }), /bounds/)
  assert.equal(matchBounds(bounds, [79.95, 23.18, 79.96, 23.19]), true)
  assert.equal(matchBounds(bounds, [79.94, 23.18, 79.96, 23.19]), false)
})

test('summarizes original class IDs, including transparent nodata', () => {
  const pixels = Uint8Array.of(0, 8, 8, 16)
  const result = summarizeClasses(pixels, 2, 2)
  assert.equal(result.classified, 3)
  assert.equal(result.unclassified, 1)
  assert.deepEqual(result.classes.map(({id, count, percentage}) => [id, count, percentage]), [[8, 2, 50], [16, 1, 25]])
  assert.deepEqual([...cropRgba(pixels).slice(0, 8)], [0, 0, 0, 0, 37, 99, 235, 255])
  assert.throws(() => summarizeClasses([17], 1, 1), /invalid/)
  assert.throws(() => summarizeClasses([1], 1, 2), /size/)
})

test('geographic picking respects north-up row ordering and excludes outside pixels', () => {
  const result = { bounds, width: 2, height: 2, pixels: Uint8Array.of(8, 1, 16, 0) }
  assert.deepEqual(classificationCoordinates(bounds), [[79.95,23.19],[79.96,23.19],[79.96,23.18],[79.95,23.18]])
  assert.equal(classificationAt(result, 79.952, 23.188).name, 'Grapes Untrained')
  assert.equal(classificationAt(result, 79.958, 23.182).id, 0)
  assert.equal(classificationAt(result, 79.9601, 23.19), null)
  assert.equal(classificationAt(result, 79.95, 23.18), null)
})

test('native raster layer preserves nearest-neighbor classes and cleans up on mode switches', () => {
  const sources = new Map(), layers = new Map()
  const map = {
    getSource: id => sources.get(id), getLayer: id => layers.get(id),
    addSource: (id, source) => sources.set(id, source),
    addLayer: spec => layers.set(spec.id, spec),
    removeLayer: id => layers.delete(id), removeSource: id => sources.delete(id),
  }
  applyClassificationLayer(map, { bounds, preview: 'data:image/png;base64,test' })
  assert.deepEqual(sources.get(CLASSIFICATION_SOURCE).coordinates, classificationCoordinates(bounds))
  assert.equal(layers.get(CLASSIFICATION_LAYER).paint['raster-resampling'], 'nearest')
  applyClassificationLayer(map, { bounds, preview: 'data:image/png;base64,next' })
  assert.equal(sources.size, 1)
  assert.equal(layers.size, 1)
  removeClassificationLayer(map)
  assert.equal(sources.size, 0)
  assert.equal(layers.size, 0)
})
