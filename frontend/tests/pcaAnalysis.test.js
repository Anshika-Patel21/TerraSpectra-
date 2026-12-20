import test from 'node:test'
import assert from 'node:assert/strict'
import { parsePcaResult, validatePcaInput, PCA_UPLOAD_LIMIT } from '../src/utils/pcaAnalysis.js'

const file = { name: 'Salinas_corrected.MAT', size: 100 }
const response = {
  original_shape: [512, 217, 204],
  reduced_shape: [512, 217, 3],
  original_bands: 204,
  reduced_components: 3,
  explained_variance: { explained_variance_ratio: [.8, .15, .03], total_explained_variance: .98 },
}

test('accepts valid PCA files and component counts; rejects malformed values', () => {
  assert.equal(validatePcaInput(file, '30'), '')
  for (const value of ['', '0', '-1', '1.5', '205', '1e2']) assert.notEqual(validatePcaInput(file, value), '')
  assert.notEqual(validatePcaInput({ ...file, size: 0 }, 30), '')
  assert.notEqual(validatePcaInput({ ...file, size: PCA_UPLOAD_LIMIT + 1 }, 30), '')
  assert.notEqual(validatePcaInput({ ...file, name: 'cube.tif' }, 30), '')
})
test('parses shape, dimensionality reduction, cumulative variance', () => {
  const result = parsePcaResult(response, 3)
  assert.equal(result.retainedPercent, 98)
  assert.equal(result.reduced[2], 3)
  assert.ok(result.reductionPercent > 98)
  assert.ok(Math.abs(result.components[2].cumulative - 98) < 1e-8)
})
test('rejects mismatched component counts, spatial size, invalid or inconsistent ratios', () => {
  assert.throws(() => parsePcaResult(response, 2), /Invalid PCA/)
  assert.throws(() => parsePcaResult({ ...response, reduced_shape: [1, 217, 3] }, 3), /Invalid PCA/)
  for (const ratios of [[.8], [.8, .2, -.01], [.8, .15, NaN], [.8, .15, .15]]) {
    assert.throws(() => parsePcaResult({ ...response, explained_variance: { ...response.explained_variance, explained_variance_ratio: ratios } }, 3), /Invalid PCA/)
  }
})
