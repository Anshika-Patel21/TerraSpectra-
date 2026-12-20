import assert from 'node:assert/strict'
import test from 'node:test'
import {
  getMapPerspective,
  getPerspectiveCameraOptions,
} from '../src/utils/mapPerspective.js'

test('top-down preset returns a flat map camera', () => {
  assert.deepEqual(getPerspectiveCameraOptions('top-down'), {
    pitch: 0,
    duration: 500,
  })
})

test('tilted preset stays within the supported camera pitch', () => {
  assert.deepEqual(getPerspectiveCameraOptions('tilted'), {
    pitch: 55,
    duration: 500,
  })
})

test('perspective controls reflect native map pitch changes', () => {
  assert.equal(getMapPerspective(0), 'top-down')
  assert.equal(getMapPerspective(0.2), 'top-down')
  assert.equal(getMapPerspective(55), 'tilted')
  assert.equal(getMapPerspective(20), 'tilted')
})

test('unknown perspective cannot produce camera options', () => {
  assert.throws(() => getPerspectiveCameraOptions('unknown'), RangeError)
})
