import request from './index'

export function getCategories() {
  return request({
    url: '/community/categories/',
    method: 'get'
  })
}

export function getEvents(params) {
  return request({
    url: '/community/events/',
    method: 'get',
    params
  })
}

export function getUpcomingEvents() {
  return request({
    url: '/community/events/upcoming/',
    method: 'get'
  })
}

export function getFeaturedEvents() {
  return request({
    url: '/community/events/featured/',
    method: 'get'
  })
}

export function getMyEvents() {
  return request({
    url: '/community/events/my_events/',
    method: 'get'
  })
}

export function getEventDetail(id) {
  return request({
    url: `/community/events/${id}/`,
    method: 'get'
  })
}

export function createEvent(data) {
  return request({
    url: '/community/events/',
    method: 'post',
    data
  })
}

export function updateEvent(id, data) {
  return request({
    url: `/community/events/${id}/`,
    method: 'put',
    data
  })
}

export function deleteEvent(id) {
  return request({
    url: `/community/events/${id}/`,
    method: 'delete'
  })
}

export function registerEvent(id, data) {
  return request({
    url: `/community/events/${id}/register/`,
    method: 'post',
    data
  })
}

export function cancelEventRegistration(id) {
  return request({
    url: `/community/events/${id}/cancel_registration/`,
    method: 'post'
  })
}

export function likeEvent(id) {
  return request({
    url: `/community/events/${id}/like/`,
    method: 'post'
  })
}

export function favoriteEvent(id) {
  return request({
    url: `/community/events/${id}/favorite/`,
    method: 'post'
  })
}

export function getEventStats(id) {
  return request({
    url: `/community/events/${id}/stats/`,
    method: 'get'
  })
}

export function getMyRegistrations(status) {
  const params = status ? { status } : {}
  return request({
    url: '/community/registrations/my_registrations/',
    method: 'get',
    params
  })
}

export function checkInRegistration(id) {
  return request({
    url: `/community/registrations/${id}/check_in/`,
    method: 'post'
  })
}

export function rateEvent(id, data) {
  return request({
    url: `/community/registrations/${id}/rate/`,
    method: 'post',
    data
  })
}

export function getEventComments(eventId) {
  return request({
    url: '/community/event-comments/event_comments/',
    method: 'get',
    params: { event_id: eventId }
  })
}

export function createEventComment(data) {
  return request({
    url: '/community/event-comments/',
    method: 'post',
    data
  })
}

export function replyEventComment(id, data) {
  return request({
    url: `/community/event-comments/${id}/reply/`,
    method: 'post',
    data
  })
}

export function likeEventComment(id) {
  return request({
    url: `/community/event-comments/${id}/like/`,
    method: 'post'
  })
}

export function getPosts(params) {
  return request({
    url: '/community/posts/',
    method: 'get',
    params
  })
}

export function getMyPosts() {
  return request({
    url: '/community/posts/my_posts/',
    method: 'get'
  })
}

export function getFeaturedPosts() {
  return request({
    url: '/community/posts/featured/',
    method: 'get'
  })
}

export function getHotPosts(days = 7) {
  return request({
    url: '/community/posts/hot/',
    method: 'get',
    params: { days }
  })
}

export function getPostDetail(id) {
  return request({
    url: `/community/posts/${id}/`,
    method: 'get'
  })
}

export function createPost(data) {
  return request({
    url: '/community/posts/',
    method: 'post',
    data
  })
}

export function updatePost(id, data) {
  return request({
    url: `/community/posts/${id}/`,
    method: 'put',
    data
  })
}

export function deletePost(id) {
  return request({
    url: `/community/posts/${id}/`,
    method: 'delete'
  })
}

export function likePost(id) {
  return request({
    url: `/community/posts/${id}/like/`,
    method: 'post'
  })
}

export function viewPost(id) {
  return request({
    url: `/community/posts/${id}/view/`,
    method: 'post'
  })
}

export function getPostComments(postId) {
  return request({
    url: '/community/post-comments/post_comments/',
    method: 'get',
    params: { post_id: postId }
  })
}

export function createPostComment(data) {
  return request({
    url: '/community/post-comments/',
    method: 'post',
    data
  })
}

export function replyPostComment(id, data) {
  return request({
    url: `/community/post-comments/${id}/reply/`,
    method: 'post',
    data
  })
}

export function likePostComment(id) {
  return request({
    url: `/community/post-comments/${id}/like/`,
    method: 'post'
  })
}
