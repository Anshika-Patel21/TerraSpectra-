// Band numbers are indices, not wavelengths. Comparing means is exploratory.
export function compareSpectralProfiles(current, reference) {
  if (!current || !reference) return { error: 'Select two inspections.' }
  if (!Number.isInteger(current.band_count) || current.band_count < 1 ||
      current.band_count !== reference.band_count) {
    return { error: 'The two inspections must have the same number of bands.' }
  }
  const means = record => new Map(
    (Array.isArray(record.spectral_profile) ? record.spectral_profile : [])
      .filter(item => Number.isInteger(item.band) && item.band >= 1 &&
        item.band <= record.band_count && Number.isFinite(item.mean))
      .map(item => [item.band, item.mean])
  )
  const currentMeans = means(current)
  const referenceMeans = means(reference)
  const points = [...currentMeans.keys()].filter(band => referenceMeans.has(band))
    .sort((a, b) => a - b).map(band => {
      const selected = currentMeans.get(band)
      const baseline = referenceMeans.get(band)
      return { band, selected, baseline, delta: selected - baseline }
    })
  if (points.length === 0 || points.some(point => !Number.isFinite(point.delta))) {
    return { error: 'No comparable finite band means are available.' }
  }
  const largest = points.reduce((best, point) => Math.abs(point.delta) > Math.abs(best.delta) ? point : best)
  const sameGrid = Boolean(current.has_georeferencing && reference.has_georeferencing &&
    current.crs && current.crs === reference.crs &&
    current.width === reference.width && current.height === reference.height &&
    ['left', 'bottom', 'right', 'top'].every(key =>
      Number.isFinite(current.bounds?.[key]) && current.bounds[key] === reference.bounds?.[key]) &&
    ['x', 'y'].every(key =>
      Number.isFinite(current.resolution?.[key]) && current.resolution[key] === reference.resolution?.[key]))
  return {
    points,
    largest,
    meanAbsoluteDelta: points.reduce((sum, point) => sum + Math.abs(point.delta) / points.length, 0),
    sameGrid,
    bandCount: current.band_count,
  }
}

// Avoid drawing connecting lines across missing bands.
export function groupConsecutiveBands(points) {
  const groups = []
  for (const point of points) {
    const last = groups.at(-1)
    if (!last || point.band !== last.at(-1).band + 1) groups.push([point])
    else last.push(point)
  }
  return groups
}
