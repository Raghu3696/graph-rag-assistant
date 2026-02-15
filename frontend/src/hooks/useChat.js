// hooks/useChat.js — Chat state management hook
import { useState, useCallback, useRef } from 'react'
import { queryKnowledgeBase, streamQuery } from '../utils/api'

export function useChat() {
  const [messages, setMessages] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError]   = useState(null)
  const abortRef = useRef(false)

  const addMessage = useCallback((msg) => {
    setMessages(prev => [...prev, { id: Date.now() + Math.random(), ...msg }])
  }, [])

  const patchLast = useCallback((updater) => {
    setMessages(prev => {
      const copy = [...prev]
      const idx  = copy.map(m => m.role).lastIndexOf('assistant')
      if (idx >= 0) copy[idx] = { ...copy[idx], ...updater(copy[idx]) }
      return copy
    })
  }, [])

  const sendMessage = useCallback(async ({ query, useCase = 'general', topK = 5, useGraph = true, stream = false }) => {
    if (!query.trim() || isLoading) return
    setError(null)
    setIsLoading(true)
    abortRef.current = false

    addMessage({ role: 'user', content: query })
    addMessage({ role: 'assistant', content: '', streaming: true, status: 'Thinking…', sources: [], insights: [], confidence: null, reasoning: '' })

    try {
      if (stream) {
        for await (const event of streamQuery({ query, useCase, topK, useGraph })) {
          if (abortRef.current) break
          switch (event.type) {
            case 'status':
              patchLast(m => ({ ...m, status: event.message }))
              break
            case 'reasoning':
              patchLast(m => ({ ...m, insights: event.insights || [], confidence: event.confidence, status: 'Generating…' }))
              break
            case 'token':
              patchLast(m => ({ ...m, content: m.content + event.content, status: null }))
              break
            case 'done':
              patchLast(m => ({ ...m, streaming: false, sources: event.sources || [], confidence: event.confidence, status: null }))
              break
            case 'error':
              throw new Error(event.message)
          }
        }
      } else {
        patchLast(m => ({ ...m, status: 'Processing…' }))
        const result = await queryKnowledgeBase({ query, useCase, topK, useGraph })
        patchLast(() => ({
          role: 'assistant', content: result.answer, streaming: false, status: null,
          sources: result.sources || [], insights: result.key_insights || [],
          confidence: result.confidence, reasoning: result.reasoning,
        }))
      }
    } catch (err) {
      setError(err.message)
      patchLast(() => ({
        role: 'assistant', content: `⚠️ ${err.message}`, streaming: false, status: null,
        sources: [], insights: [], confidence: null, reasoning: '',
      }))
    } finally {
      setIsLoading(false)
    }
  }, [isLoading, addMessage, patchLast])

  const clearHistory = useCallback(() => { setMessages([]); setError(null) }, [])
  const abort        = useCallback(() => { abortRef.current = true; setIsLoading(false) }, [])

  return { messages, isLoading, error, sendMessage, clearHistory, abort }
}
