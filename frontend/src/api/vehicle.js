import request from './index'

export function getVehicleList(params) {
  return request({
    url: '/vehicles/',
    method: 'get',
    params
  })
}

export function getVehicleDetail(id) {
  return request({
    url: `/vehicles/${id}/`,
    method: 'get'
  })
}

export function createVehicle(data) {
  return request({
    url: '/vehicles/',
    method: 'post',
    data
  })
}

export function updateVehicle(id, data) {
  return request({
    url: `/vehicles/${id}/`,
    method: 'put',
    data
  })
}

export function deleteVehicle(id) {
  return request({
    url: `/vehicles/${id}/`,
    method: 'delete'
  })
}

export function getVehicleMaintenanceHistory(id) {
  return request({
    url: `/vehicles/${id}/maintenance_history/`,
    method: 'get'
  })
}

export function updateVehicleStatus(id, status) {
  return request({
    url: `/vehicles/${id}/update_status/`,
    method: 'post',
    data: { status }
  })
}

export function getMaintenanceRecords(params) {
  return request({
    url: '/vehicles/maintenance/',
    method: 'get',
    params
  })
}

export function createMaintenanceRecord(data) {
  return request({
    url: '/vehicles/maintenance/',
    method: 'post',
    data
  })
}

export function getUpcomingMaintenance() {
  return request({
    url: '/vehicles/maintenance/upcoming_maintenance/',
    method: 'get'
  })
}

export function getAvailableVehicles() {
  return request({
    url: '/vehicles/available/',
    method: 'get'
  })
}

export function getVehicleSharings(params) {
  return request({
    url: '/vehicles/sharing/',
    method: 'get',
    params
  })
}

export function createVehicleSharing(data) {
  return request({
    url: '/vehicles/sharing/',
    method: 'post',
    data
  })
}

export function getAvailableRides() {
  return request({
    url: '/vehicles/sharing/available_rides/',
    method: 'get'
  })
}

export function joinRide(id) {
  return request({
    url: `/vehicles/sharing/${id}/join_ride/`,
    method: 'post'
  })
}

export function cancelSharing(id) {
  return request({
    url: `/vehicles/sharing/${id}/cancel/`,
    method: 'post'
  })
}

export function completeSharing(id, data) {
  return request({
    url: `/vehicles/sharing/${id}/complete/`,
    method: 'post',
    data
  })
}

export function rateSharing(id, data) {
  return request({
    url: `/vehicles/sharing/${id}/rate/`,
    method: 'post',
    data
  })
}
