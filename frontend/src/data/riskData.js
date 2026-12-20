import { farmZones } from './farmZones'

const zones = farmZones.features

export const riskData = [
  {
    id: 1,
    label: 'Low Risk',
    zones: zones.filter(
      (zone) => zone.properties.risk === 'Low'
    ).length,
    color: '#4ade80',
    className: 'low',
  },
  {
    id: 2,
    label: 'Medium Risk',
    zones: zones.filter(
      (zone) => zone.properties.risk === 'Medium'
    ).length,
    color: '#facc15',
    className: 'medium',
  },
  {
    id: 3,
    label: 'High Risk',
    zones: zones.filter(
      (zone) => zone.properties.risk === 'High'
    ).length,
    color: '#fb7185',
    className: 'high',
  },
]

export const farmSummary = {
  totalArea: zones.reduce(
    (sum, zone) => sum + zone.properties.area,
    0
  ),

  highRiskArea: zones
    .filter((zone) => zone.properties.risk === 'High')
    .reduce((sum, zone) => sum + zone.properties.area, 0),

  monitoredZones: zones.length,

  dataType: 'SYNTHETIC DEMO DATA',
}

export const getHighRiskPercentage = () => {
  if (!farmSummary.totalArea) return '0.0'

  return (
    (farmSummary.highRiskArea / farmSummary.totalArea) * 100
  ).toFixed(1)
}