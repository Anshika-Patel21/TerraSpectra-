import { farmZones } from './farmZones'
import { farmSummary } from './riskData'

const zones = farmZones.features

const riskDistribution = ['Low', 'Medium', 'High'].map((risk) => {
  const matchingZones = zones.filter(
    (zone) => zone.properties.risk === risk
  )

  return {
    risk,
    zones: matchingZones.length,
    area: matchingZones.reduce(
      (sum, zone) => sum + zone.properties.area,
      0
    ),
  }
})

const lowRiskArea = riskDistribution.find(
  (item) => item.risk === 'Low'
).area

export const farmAnalytics = {
  dataType: 'SYNTHETIC DEMO DATA',

  totalArea: farmSummary.totalArea,

  lowRiskArea,

  mediumHighRiskArea: farmSummary.totalArea - lowRiskArea,

  riskDistribution,
}
