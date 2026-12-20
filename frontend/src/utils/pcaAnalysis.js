export const PCA_UPLOAD_LIMIT = 150 * 1024 * 1024

export function validatePcaInput(file, components) {
  if (!file || !/\.mat$/i.test(file.name)) return 'Choose a MATLAB (.mat) hyperspectral cube.'
  if (file.size <= 0 || file.size > PCA_UPLOAD_LIMIT) return 'File must be non-empty and at most 150 MiB.'
  if (!/^\d+$/.test(String(components)) || Number(components) < 1 || Number(components) > 204) {
    return 'Choose an integer from 1 to 204 principal components.'
  }
  return ''
}

export function parsePcaResult(data, requestedComponents) {
  const validShape = shape => Array.isArray(shape) && shape.length === 3 &&
    shape.every(value => Number.isSafeInteger(value) && value > 0)
  const original = data?.original_shape
  const reduced = data?.reduced_shape
  const variance = data?.explained_variance
  const ratios = variance?.explained_variance_ratio
  const total = variance?.total_explained_variance
  if (!validShape(original) || !validShape(reduced) ||
      original[0] !== reduced[0] || original[1] !== reduced[1] ||
      original[2] !== data.original_bands || reduced[2] !== data.reduced_components ||
      reduced[2] !== Number(requestedComponents) || reduced[2] > original[2] ||
      !Array.isArray(ratios) || ratios.length !== reduced[2] ||
      !ratios.every(value => Number.isFinite(value) && value >= 0 && value <= 1) ||
      !Number.isFinite(total) || total < 0 || total > 1.0001 ||
      Math.abs(ratios.reduce((sum, value) => sum + value, 0) - total) > 0.0001) {
    throw new Error('Invalid PCA response. Check that the backend returned valid shapes and variance ratios.')
  }
  let cumulative = 0
  return {
    original,
    reduced,
    retainedPercent: Math.min(100, total * 100),
    reductionPercent: (1 - reduced[2] / original[2]) * 100,
    components: ratios.map((ratio, index) => {
      cumulative += ratio
      return { number: index + 1, percent: ratio * 100, cumulative: Math.min(cumulative * 100, 100) }
    }),
  }
}
