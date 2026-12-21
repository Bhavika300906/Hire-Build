import { BLUEPRINT_TABS, RUBRIC, SKILL_KEYWORDS } from '../data/mockData'

const API_BASE = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')
let memoryToken = null

export const storage = {
  get: (key, fallback) => {
    try { return JSON.parse(localStorage.getItem(key)) ?? fallback } catch { return fallback }
  },
  set: (key, value) => localStorage.setItem(key, JSON.stringify(value)),
  remove: key => localStorage.removeItem(key),
}

export const slugify = text => text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '')
const escapeRegex = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

export const extractSkills = text =>
  SKILL_KEYWORDS.filter(skill => new RegExp(`(^|[^a-z])${escapeRegex(skill)}([^a-z+]|$)`, 'i').test(text))

async function api(path, { method = 'GET', body, formData } = {}) {
  const headers = memoryToken ? { Authorization: `Bearer ${memoryToken}` } : {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: formData || (body !== undefined ? JSON.stringify(body) : undefined),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw Object.assign(new Error(data.error || 'Request failed.'), { status: res.status })
  return data
}

export const clearAuth = () => {
  memoryToken = null
  storage.remove('hb_token')
  storage.remove('hb_user')
}

export const saveAuth = ({ token, user }) => {
  // Keep auth token strictly in memory so any page refresh logs out to the login screen.
  storage.remove('hb_token')
  storage.remove('hb_user')
  memoryToken = token
  return { user }
}

export async function authenticate(mode, { name = '', email = '', password = '' }) {
  try {
    const data = await api(`/auth/${mode}`, { method: 'POST', body: { name: name.trim(), email: email.trim(), password } })
    return saveAuth(data)
  } catch (err) {
    return { error: err.message }
  }
}

export async function guestAuth() {
  try {
    return saveAuth(await api('/auth/guest', { method: 'POST' }))
  } catch (err) {
    return { error: err.message }
  }
}

export function parseResumeFile(file) {
  const formData = new FormData()
  formData.append('file', file)
  return api('/resume/parse?save=1', { method: 'POST', formData })
}

export const fetchProfile = () => api('/profile')
export const updateProfile = payload => api('/profile', { method: 'PUT', body: payload })
export const generateIdeas = form => api('/ideas/generate', { method: 'POST', body: form })
export const askIdeasChat = (message, ideas, form) => api('/ideas/chat', { method: 'POST', body: { message, ideas, form } })
export const loadSessions = () => api('/sessions')
export const createSession = (idea, form) => api('/sessions', { method: 'POST', body: { idea, form } })
export const deleteSession = id => api(`/sessions/${id}`, { method: 'DELETE' })
export const sendChat = (id, message) => api(`/sessions/${id}/chat`, { method: 'POST', body: { message } })

export const exportMarkdown = bp => [
  `# ${bp.title}`, '', `> ${bp.pitch}`, '', `**Alignment score:** ${bp.overall}/100`, '',
  ...RUBRIC.map(r => `- ${r.label}: ${bp.metrics[r.key]}/100`), '',
  ...BLUEPRINT_TABS.flatMap(tab => [`## ${tab.label}`, '', ...bp.sections[tab.id].map(i => `- ${i.label ? `**${i.label}:** ` : ''}${i.text}`), '']),
  '---', `_Blueprint generated with HireBuild${bp.author ? ` for ${bp.author}` : ''}._`,
].join('\n')

export function downloadFile(filename, text) {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }))
  const link = Object.assign(document.createElement('a'), { href: url, download: filename })
  link.click()
  URL.revokeObjectURL(url)
}
