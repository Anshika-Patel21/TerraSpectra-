// The Salinas model predicts crop/land-cover categories, not disease or risk.
export const CROP_CLASSES = Object.freeze([
  [1, 'Brocoli Green Weeds 1', '#2dd4bf'],
  [2, 'Brocoli Green Weeds 2', '#0f766e'],
  [3, 'Fallow', '#c084fc'],
  [4, 'Fallow Rough Plow', '#7c3aed'],
  [5, 'Fallow Smooth', '#a78bfa'],
  [6, 'Stubble', '#eab308'],
  [7, 'Celery', '#38bdf8'],
  [8, 'Grapes Untrained', '#2563eb'],
  [9, 'Soil Vineyard Develop', '#a16207'],
  [10, 'Corn Senesced Green Weeds', '#fb923c'],
  [11, 'Lettuce Romaine 4wk', '#f472b6'],
  [12, 'Lettuce Romaine 5wk', '#db2777'],
  [13, 'Lettuce Romaine 6wk', '#f9a8d4'],
  [14, 'Lettuce Romaine 7wk', '#be185d'],
  [15, 'Vineyard Untrained', '#64748b'],
  [16, 'Vineyard Vertical Trellis', '#f1f5f9'],
].map(([id, name, color]) => Object.freeze({ id, name, color })))

export const MAX_CLASSIFICATION_PIXELS = 262144
export const CLASSIFICATION_SOURCE = 'terraspectra-crop-classification'
export const CLASSIFICATION_LAYER = 'terraspectra-crop-classification-layer'

export function getClassificationInputError(metadata) {
  if (!metadata) return 'Inspect the raster first.'
  if (metadata.band_count !== 204) return 'Crop classification requires exactly 204 spectral bands.'
  if (![metadata.width, metadata.height].every(n => Number.isInteger(n) && n >= 5)) {
    return 'The hybrid model requires a raster at least 5 × 5 pixels for reflection padding.'
  }
  if (metadata.width * metadata.height > MAX_CLASSIFICATION_PIXELS) {
    return 'This interactive workflow supports up to 262,144 pixels. Use a smaller raster.'
  }
  return ''
}

// Class zero is reserved for nodata. Reject malformed or non-model values.
export function summarizeClasses(pixels, width, height) {
  if (pixels.length !== width * height) throw new Error('Unexpected classification raster size.')
  const counts = new Uint32Array(17)
  for (const value of pixels) {
    if (!Number.isInteger(value) || value < 0 || value > 16) {
      throw new Error('The result contains an invalid Salinas class ID.')
    }
    counts[value]++
  }
  return {
    classified: pixels.length - counts[0],
    unclassified: counts[0],
    classes: CROP_CLASSES.filter(({ id }) => counts[id] > 0)
      .map(item => ({ ...item, count: counts[item.id], percentage: counts[item.id] / pixels.length * 100 })),
  }
}

export function cropRgba(pixels) {
  const palette = CROP_CLASSES.map(({ color }) => [
    parseInt(color.slice(1, 3), 16), parseInt(color.slice(3, 5), 16),
    parseInt(color.slice(5, 7), 16), 255,
  ])
  const rgba = new Uint8ClampedArray(pixels.length * 4)
  for (let i = 0; i < pixels.length; i++) {
    if (pixels[i] !== 0) rgba.set(palette[pixels[i] - 1], i * 4)
  }
  return rgba
}

export function getClassificationMapError(metadata) {
  if (!metadata?.has_georeferencing || metadata.crs !== 'EPSG:4326') {
    return 'GIS overlay currently requires a georeferenced EPSG:4326 raster. Preview and download remain available.'
  }
  const b = metadata.bounds
  if (!b || ![b.left, b.right, b.bottom, b.top].every(Number.isFinite) ||
    b.left < -180 || b.right > 180 || b.bottom < -85 || b.top > 85 ||
    b.left >= b.right || b.bottom >= b.top) return 'The raster bounds are outside the supported map extent.'
  const t = metadata.transform
  if (!Array.isArray(t) || t.length !== 6 || !t.every(Number.isFinite) ||
    t[0] <= 0 || t[4] >= 0 || Math.abs(t[1]) > 1e-12 || Math.abs(t[3]) > 1e-12) {
    return 'GIS overlay currently requires an unrotated, north-up raster.'
  }
  return ''
}

export function matchBounds(expected, actual) {
  return actual.length === 4 && [expected.left, expected.bottom, expected.right, expected.top]
    .every((v, i) => Number.isFinite(actual[i]) && Math.abs(v - actual[i]) < 1e-8)
}

export function classificationCoordinates(bounds) {
  return [[bounds.left, bounds.top], [bounds.right, bounds.top],
    [bounds.right, bounds.bottom], [bounds.left, bounds.bottom]]
}

export function classificationAt(result, longitude, latitude) {
  if (!result?.bounds || !Number.isFinite(longitude) || !Number.isFinite(latitude)) return null
  const b = result.bounds
  if (longitude < b.left || longitude >= b.right || latitude > b.top || latitude <= b.bottom) return null
  const column = Math.floor((longitude - b.left) / (b.right - b.left) * result.width)
  const row = Math.floor((b.top - latitude) / (b.top - b.bottom) * result.height)
  const id = result.pixels[row * result.width + column]
  if (id == null) return null
  return { row, column, id, name: id === 0 ? 'No classification' : CROP_CLASSES[id - 1]?.name }
}

export function removeClassificationLayer(map) {
  if (map.getLayer(CLASSIFICATION_LAYER)) map.removeLayer(CLASSIFICATION_LAYER)
  if (map.getSource(CLASSIFICATION_SOURCE)) map.removeSource(CLASSIFICATION_SOURCE)
}

export function applyClassificationLayer(map, result) {
  removeClassificationLayer(map)
  map.addSource(CLASSIFICATION_SOURCE, {
    type: 'image', url: result.preview, coordinates: classificationCoordinates(result.bounds),
  })
  map.addLayer({
    id: CLASSIFICATION_LAYER, type: 'raster', source: CLASSIFICATION_SOURCE,
    paint: { 'raster-opacity': 0.88, 'raster-resampling': 'nearest', 'raster-fade-duration': 0 },
  })
}

// Decode the actual TIFF returned by the API. No generated or sample classes.
export async function decodeClassification(blob, metadata) {
  if (blob.size === 0 || blob.size > 16 * 1024 * 1024) throw new Error('Invalid classification TIFF response size.')
  const { fromArrayBuffer } = await import('geotiff')
  const tiff = await fromArrayBuffer(await blob.arrayBuffer())
  const image = await tiff.getImage()
  const width = image.getWidth()
  const height = image.getHeight()
  if (width !== metadata.width || height !== metadata.height ||
    width * height > MAX_CLASSIFICATION_PIXELS || image.getSamplesPerPixel() !== 1) {
    throw new Error('Expected a single-band classification GeoTIFF matching the inspected raster.')
  }
  const mapError = getClassificationMapError(metadata)
  if (!mapError) {
    if (Number(image.getGeoKeys()?.GeographicTypeGeoKey) !== 4326 ||
      !matchBounds(metadata.bounds, image.getBoundingBox())) {
      throw new Error('Prediction GeoTIFF georeferencing does not match the input raster.')
    }
  }
  const values = await image.readRasters({ interleave: true })
  const summary = summarizeClasses(values, width, height)
  const pixels = Uint8Array.from(values)
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext('2d')
  if (!context) throw new Error('Unable to display the classification raster.')
  context.putImageData(new ImageData(cropRgba(pixels), width, height), 0, 0)
  return {
    ...summary, width, height, pixels, blob, mapError,
    bounds: mapError ? null : metadata.bounds,
    preview: canvas.toDataURL('image/png'),
    filename: metadata.filename.replace(/\.tiff?$/i, '') + '_prediction.tif',
  }
}

export function downloadClassification(result) {
  const url = URL.createObjectURL(result.blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = result.filename
  anchor.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
