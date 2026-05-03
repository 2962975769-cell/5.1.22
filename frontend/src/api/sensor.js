import request from './index'

export function getSensorOverview() {
  return request({
    url: '/sensors/overview/overview/',
    method: 'get'
  })
}

export function getVehicleSensorOverview(vehicleId) {
  return request({
    url: `/sensors/overview/${vehicleId}/vehicle_overview/`,
    method: 'get'
  })
}

export function getLatestSensorData(vehicleId) {
  return request({
    url: '/sensors/data/vehicle_latest/',
    method: 'get',
    params: { vehicle_id: vehicleId }
  })
}

export function getSensorHistory(vehicleId, hours = 24) {
  return request({
    url: '/sensors/data/vehicle_history/',
    method: 'get',
    params: { vehicle_id: vehicleId, hours }
  })
}

export function getLatestTirePressure(vehicleId) {
  return request({
    url: '/sensors/tire-pressure/vehicle_latest/',
    method: 'get',
    params: { vehicle_id: vehicleId }
  })
}

export function getTirePressureAlerts() {
  return request({
    url: '/sensors/tire-pressure/alerts/',
    method: 'get'
  })
}

export function getLatestBatteryStatus(vehicleId) {
  return request({
    url: '/sensors/battery/vehicle_latest/',
    method: 'get',
    params: { vehicle_id: vehicleId }
  })
}

export function getBatteryStats(vehicleId, days = 7) {
  return request({
    url: '/sensors/battery/vehicle_stats/',
    method: 'get',
    params: { vehicle_id: vehicleId, days }
  })
}

export function getDrivingBehaviorHistory(vehicleId, days = 30) {
  return request({
    url: '/sensors/driving-behavior/vehicle_history/',
    method: 'get',
    params: { vehicle_id: vehicleId, days }
  })
}

export function getIotDevices() {
  return request({
    url: '/sensors/devices/',
    method: 'get'
  })
}

export function createIotDevice(data) {
  return request({
    url: '/sensors/devices/',
    method: 'post',
    data
  })
}

export function sendDeviceHeartbeat(deviceId) {
  return request({
    url: `/sensors/devices/${deviceId}/heartbeat/`,
    method: 'post'
  })
}
