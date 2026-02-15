// utils/api.js — API client for all backend endpoints

const BASE = '/api'

// ── Query ────────────────────────────────────────────────────

export async function queryKnowledgeBase({ query, useCase = 'general', topK = 5, useGraph = true }) {
  const res = await fetch(`${BASE}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, use_case: useCase, top_k: topK, use_graph: useGraph, stream: false }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export async function* streamQuery({ query, useCase = 'general', topK = 5, useGraph = true }) {
  const res = await fetch(`${BASE}/query/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, use_case: useCase, top_k: topK, use_graph: useGraph, stream: true }),
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)

  const reader  = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop()           // keep incomplete line
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try { yield JSON.parse(line.slice(6)) } catch { /* skip malformed */ }
      }
    }
  }
}

// ── Documents ────────────────────────────────────────────────

export async function uploadDocument(file, useCase = 'general', buildGraph = true) {
  const form = new FormData()
  form.append('file', file)
  form.append('use_case', useCase)
  form.append('build_graph', String(buildGraph))

  const res = await fetch(`${BASE}/documents/upload`, { method: 'POST', body: form })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Upload failed' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

// ── Graph ────────────────────────────────────────────────────

export async function getGraphData(useCase = null, limit = 100) {
  const p = new URLSearchParams({ limit })
  if (useCase) p.set('use_case', useCase)
  const res = await fetch(`${BASE}/graph/data?${p}`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function searchGraphEntities(query, limit = 10) {
  const p = new URLSearchParams({ query, limit })
  const res = await fetch(`${BASE}/graph/entities?${p}`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function getGraphStats() {
  const res = await fetch(`${BASE}/graph/stats`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}
