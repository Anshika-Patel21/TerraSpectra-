export function getRasterMapError(raster) {
  if (!raster) {
    return 'No raster metadata available.'
  }

  if (!raster.has_georeferencing) {
    return 'This raster has no georeferencing information.'
  }

  if (raster.crs !== 'EPSG:4326') {
    return 'Map visualization currently requires EPSG:4326.'
  }

  const b = raster.bounds

  if (!b || ![b.left, b.right, b.bottom, b.top].every(Number.isFinite)) {
    return 'Raster geographic boundaries are missing or invalid.'
  }

  if (
    b.left < -180 || b.right > 180 ||
    b.bottom < -85 || b.top > 85 ||
    b.left >= b.right || b.bottom >= b.top
  ) {
    return 'Raster boundaries are outside the supported map extent or incorrectly ordered.'
  }

  return ''
}

export function canViewRaster(raster) {
  return getRasterMapError(raster) === ''
}
