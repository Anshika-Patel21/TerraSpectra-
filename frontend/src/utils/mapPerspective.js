// Camera presets change perspective without resetting the monitored location.
const TOP_DOWN_PITCH = 0
const TILTED_PITCH = 55

export function getMapPerspective(pitch) {
  return pitch > 0.5 ? 'tilted' : 'top-down'
}

export function getPerspectiveCameraOptions(perspective) {
  if (perspective !== 'top-down' && perspective !== 'tilted') {
    throw new RangeError('Unsupported map perspective')
  }

  return {
    pitch: perspective === 'tilted' ? TILTED_PITCH : TOP_DOWN_PITCH,
    duration: 500,
  }
}
