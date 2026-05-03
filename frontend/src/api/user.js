import request from './index'

export function login(data) {
  return request({
    url: '/token/',
    method: 'post',
    data
  })
}

export function register(data) {
  return request({
    url: '/users/register/',
    method: 'post',
    data
  })
}

export function getUserInfo() {
  return request({
    url: '/users/me/',
    method: 'get'
  })
}

export function updateUserInfo(data) {
  return request({
    url: '/users/me/',
    method: 'put',
    data
  })
}

export function getCreditHistory() {
  return request({
    url: '/users/me/credit_history/',
    method: 'get'
  })
}

export function getDriverProfile() {
  return request({
    url: '/users/drivers/',
    method: 'get'
  })
}

export function updateDriverStatus(status) {
  return request({
    url: '/users/drivers/update_status/',
    method: 'post',
    data: { status }
  })
}

export function updateDriverLocation(data) {
  return request({
    url: '/users/drivers/update_location/',
    method: 'post',
    data
  })
}

export function getAvailableDrivers() {
  return request({
    url: '/users/drivers/available_drivers/',
    method: 'get'
  })
}
