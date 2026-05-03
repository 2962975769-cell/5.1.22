import request from './index'

export function getEmergencyContacts() {
  return request({
    url: '/emergency/contacts/',
    method: 'get'
  })
}

export function createEmergencyContact(data) {
  return request({
    url: '/emergency/contacts/',
    method: 'post',
    data
  })
}

export function updateEmergencyContact(id, data) {
  return request({
    url: `/emergency/contacts/${id}/`,
    method: 'put',
    data
  })
}

export function deleteEmergencyContact(id) {
  return request({
    url: `/emergency/contacts/${id}/`,
    method: 'delete'
  })
}

export function getPrimaryContact() {
  return request({
    url: '/emergency/contacts/primary/',
    method: 'get'
  })
}

export function setPrimaryContact(id) {
  return request({
    url: `/emergency/contacts/${id}/set_primary/`,
    method: 'post'
  })
}

export function triggerSOS(data) {
  return request({
    url: '/emergency/alerts/trigger_sos/',
    method: 'post',
    data
  })
}

export function getActiveAlerts() {
  return request({
    url: '/emergency/alerts/active_alerts/',
    method: 'get'
  })
}

export function getAlertHistory(days = 30) {
  return request({
    url: '/emergency/alerts/alert_history/',
    method: 'get',
    params: { days }
  })
}

export function acknowledgeAlert(id) {
  return request({
    url: `/emergency/alerts/${id}/acknowledge/`,
    method: 'post'
  })
}

export function updateAlertLocation(id, data) {
  return request({
    url: `/emergency/alerts/${id}/update_location/`,
    method: 'post',
    data
  })
}

export function resolveAlert(id, data) {
  return request({
    url: `/emergency/alerts/${id}/resolve/`,
    method: 'post',
    data
  })
}

export function getNearbyEmergencyServices(latitude, longitude) {
  return request({
    url: '/emergency/alerts/nearby_services/',
    method: 'get',
    params: { latitude, longitude }
  })
}

export function getAlertOverview() {
  return request({
    url: '/emergency/alerts/overview/',
    method: 'get'
  })
}

export function createRescueDispatch(data) {
  return request({
    url: '/emergency/dispatches/create_dispatch/',
    method: 'post',
    data
  })
}

export function updateDispatchStatus(id, status) {
  return request({
    url: `/emergency/dispatches/${id}/update_status/`,
    method: 'post',
    data: { status }
  })
}

export function getAlertLocationHistory(alertId) {
  return request({
    url: '/emergency/locations/alert_locations/',
    method: 'get',
    params: { alert_id: alertId }
  })
}

export function getSOSButtons() {
  return request({
    url: '/emergency/sos-buttons/',
    method: 'get'
  })
}

export function sendSOSSignal(id, data) {
  return request({
    url: `/emergency/sos-buttons/${id}/signal/`,
    method: 'post',
    data
  })
}
