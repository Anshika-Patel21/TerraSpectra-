import test from 'node:test'
import assert from 'node:assert/strict'
import { compareSpectralProfiles, groupConsecutiveBands } from '../src/utils/spectralComparison.js'

const record = means => ({
  band_count: 4, width: 8, height: 8, crs: 'EPSG:4326', has_georeferencing: true,
  bounds: { left: 1, right: 2, bottom: 3, top: 4 }, resolution: { x: .125, y: .125 },
  spectral_profile: means.map((mean, i) => ({ band: i + 1, mean })),
})

test('compares only finite matching bands, calculates change and detects missing bands', () => {
  const result = compareSpectralProfiles(record([.5, null, .7, .8]), record([.2, .3, .7, .1]))
  assert.deepEqual(result.points.map(p => p.band), [1, 3, 4])
  assert.equal(result.largest.band, 4)
  assert.ok(Math.abs(result.meanAbsoluteDelta - 1 / 3) < 1e-8)
  assert.deepEqual(groupConsecutiveBands(result.points).map(group => group.map(p => p.band)), [[1], [3, 4]])
  assert.equal(result.sameGrid, true)
})
test('different or unavailable grids are flagged, not treated as matching', () => {
  const a = record([1, 2, 3, 4])
  assert.equal(compareSpectralProfiles(a, { ...a, width: 9 }).sameGrid, false)
  assert.equal(compareSpectralProfiles(a, { ...a, has_georeferencing: false }).sameGrid, false)
})
test('rejects different band counts and unavailable profiles', () => {
  const a = record([1, 2, 3, 4])
  assert.match(compareSpectralProfiles(a, { ...a, band_count: 3 }).error, /same number/)
  assert.match(compareSpectralProfiles(a, { ...a, spectral_profile: [] }).error, /No comparable/)
})
