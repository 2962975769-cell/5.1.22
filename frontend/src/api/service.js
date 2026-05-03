import request from './index'

export function getServiceTypes() {
  return request({
    url: '/services/types/',
    method: 'get'
  })
}

export function getServiceOrders(params) {
  return request({
    url: '/services/orders/',
    method: 'get',
    params
  })
}

export function getMyOrders(role, status) {
  const params = { role, status }
  return request({
    url: '/services/orders/my_orders/',
    method: 'get',
    params
  })
}

export function getActiveOrders() {
  return request({
    url: '/services/orders/active_orders/',
    method: 'get'
  })
}

export function createServiceOrder(data) {
  return request({
    url: '/services/orders/',
    method: 'post',
    data
  })
}

export function estimatePrice(data) {
  return request({
    url: '/services/orders/estimate_price/',
    method: 'post',
    data
  })
}

export function cancelServiceOrder(id, reason) {
  return request({
    url: `/services/orders/${id}/cancel/`,
    method: 'post',
    data: { reason }
  })
}

export function acceptServiceOrder(id) {
  return request({
    url: `/services/orders/${id}/accept/`,
    method: 'post'
  })
}

export function startServiceOrder(id) {
  return request({
    url: `/services/orders/${id}/start/`,
    method: 'post'
  })
}

export function completeServiceOrder(id) {
  return request({
    url: `/services/orders/${id}/complete/`,
    method: 'post'
  })
}

export function rateServiceOrder(id, data) {
  return request({
    url: `/services/orders/${id}/rate/`,
    method: 'post',
    data
  })
}

export function getPendingMatches() {
  return request({
    url: '/services/matches/pending_matches/',
    method: 'get'
  })
}

export function acceptMatch(id) {
  return request({
    url: `/services/matches/${id}/accept_match/`,
    method: 'post'
  })
}

export function rejectMatch(id) {
  return request({
    url: `/services/matches/${id}/reject_match/`,
    method: 'post'
  })
}

export function getNearbyProviders(data) {
  return request({
    url: '/services/providers/nearby_providers/',
    method: 'get',
    params: data
  })
}

export function updateProviderStatus(status) {
  return request({
    url: '/services/providers/update_status/',
    method: 'post',
    data: { status }
  })
}

export function updateProviderLocation(data) {
  return request({
    url: '/services/providers/update_location/',
    method: 'post',
    data
  })
}

export function getProviderAvailability() {
  return request({
    url: '/services/providers/',
    method: 'get'
  })
}
