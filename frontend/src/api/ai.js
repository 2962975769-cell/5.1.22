import request from './index'

export function getLatestSafetyScore(vehicleId) {
  return request({
    url: '/ai/safety-scores/vehicle_latest/',
    method: 'get',
    params: { vehicle_id: vehicleId }
  })
}

export function getSafetyScoreTrend(vehicleId, days = 30) {
  return request({
    url: '/ai/safety-scores/trend/',
    method: 'get',
    params: { vehicle_id: vehicleId, days }
  })
}

export function calculateSafetyScore(data) {
  return request({
    url: '/ai/safety-scores/calculate/',
    method: 'post',
    data
  })
}

export function getEnergySuggestions(vehicleId) {
  return request({
    url: '/ai/energy-suggestions/vehicle_suggestions/',
    method: 'get',
    params: { vehicle_id: vehicleId }
  })
}

export function applyEnergySuggestion(id) {
  return request({
    url: `/ai/energy-suggestions/${id}/apply_suggestion/`,
    method: 'post'
  })
}

export function generateEnergySuggestions(vehicleId) {
  return request({
    url: '/ai/energy-suggestions/generate_suggestions/',
    method: 'post',
    data: { vehicle_id: vehicleId }
  })
}

export function analyzeDrivingPattern(data) {
  return request({
    url: '/ai/driving-patterns/analyze_pattern/',
    method: 'post',
    data
  })
}

export function getAIReport(vehicleId, reportType = 'weekly') {
  return request({
    url: '/ai/reports/generate_report/',
    method: 'post',
    data: { vehicle_id: vehicleId, report_type: reportType }
  })
}

export function getReports(params) {
  return request({
    url: '/ai/reports/',
    method: 'get',
    params
  })
}

export function getDriverRanking() {
  return request({
    url: '/ai/reports/driver_ranking/',
    method: 'get'
  })
}
