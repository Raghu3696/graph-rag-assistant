// components/ChatInterface.jsx
import { useState, useRef, useEffect } from 'react'
import { Send, Square, Trash2, Sliders, ChevronDown, ChevronUp, Brain, FileText, Zap } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { clsx } from 'clsx'
import { useChat } from '../hooks/useChat'
import UseCaseSelector from './UseCaseSelector'

function ConfidenceBadge({ value }) {
  if (value == null) return null
  const pct  = Math.round(value * 100)
  const color = pct >= 80 ? 'text-green-400 bg-green-950/50 border-green-800' :
                pct >= 50 ? 'text-yellow-400 bg-yellow-950/50 border-yellow-800' :
                            'text-red-400 bg-red-950/50 border-red-800'
  return (
    <span className={clsx('tag border ml-2', color)}>
      {pct}% confidence
    </span>
  )
}

function InsightPanel({ insights, reasoning }) {
  const [open, setOpen] = useState(false)
  if (!insights?.length && !reasoning) return null
  return (
    <div className="mt-2 border border-gray-700/60 rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-2 px-3 py-2 bg-gray-800/40 text-xs text-gray-400 hover:text-gray-300 transition-colors"
      >
        <Brain size={12} />
        <span className="font-medium">Reasoning</span>
        {open ? <ChevronUp size={12} className="ml-auto" /> : <ChevronDown size={12} className="ml-auto" />}
      </button>
      {open && (
        <div className="px-3 py-2 space-y-2 text-xs">
          {insights?.length > 0 && (
            <ul className="space-y-1">
              {insights.map((ins, i) => (
                <li key={i} className="flex gap-2 text-gray-300">
                  <span className="text-brand-400 shrink-0">•</span>{ins}
                </li>
              ))}
            </ul>
          )}
          {reasoning && <p className="text-gray-500 italic border-t border-gray-700 pt-2 mt-2">{reasoning}</p>}
        </div>
      )}
    </div>
  )
}

function SourceList({ sources }) {
  if (!sources?.length) return null
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {sources.map((src, i) => {
        const name = typeof src === 'string' ? src : src.name
        const isGraph = name === 'knowledge_graph'
        return (
          <span key={i} className={clsx('tag border text-xs',
            isGraph ? 'bg-purple-950/40 border-purple-800 text-purple-300' :
                      'bg-gray-800/60 border-gray-700 text-gray-400'
          )}>
            {isGraph ? '🕸' : <FileText size={10} className="inline mr-1" />}
            {isGraph ? 'Knowledge Graph' : name}
          </span>
        )
      })}
    </div>
  )
}

function Message({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={clsx('flex gap-3', isUser && 'flex-row-reverse')}>
      <div className={clsx('w-7 h-7 rounded-full flex items-center justify-center text-xs shrink-0 mt-0.5',
        isUser ? 'bg-brand-500 text-white' : 'bg-gray-700 text-gray-200'
      )}>
        {isUser ? 'U' : '🤖'}
      </div>
      <div className={clsx('max-w-[80%] space-y-1', isUser && 'items-end flex flex-col')}>
        <div className={clsx('px-4 py-3 rounded-2xl text-sm',
          isUser ? 'bg-brand-500 text-white rounded-tr-sm' :
                   'bg-gray-800 text-gray-200 rounded-tl-sm'
        )}>
          {msg.status && (
            <p className="text-gray-400 text-xs flex items-center gap-1.5 mb-1">
              <Zap size={10} className="animate-pulse text-brand-400" />{msg.status}
            </p>
          )}
          {msg.content ? (
            <div className="prose-dark">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
            </div>
          ) : !msg.status ? (
            <span className="text-gray-500 italic text-xs">Empty response</span>
          ) : null}
          {msg.streaming && !msg.status && (
            <span className="inline-block w-1.5 h-4 bg-brand-400 animate-pulse rounded-sm ml-0.5 align-middle" />
          )}
        </div>
        {!isUser && (
          <>
            <div className="flex items-center gap-1 px-1">
              <ConfidenceBadge value={msg.confidence} />
            </div>
            <InsightPanel insights={msg.insights} reasoning={msg.reasoning} />
            <SourceList sources={msg.sources} />
          </>
        )}
      </div>
    </div>
  )
}

export default function ChatInterface() {
  const [input, setInput]       = useState('')
  const [useCase, setUseCase]   = useState('general')
  const [topK, setTopK]         = useState(5)
  const [useGraph, setUseGraph] = useState(true)
  const [stream, setStream]     = useState(true)
  const [showSettings, setShowSettings] = useState(false)
  const bottomRef = useRef()
  const { messages, isLoading, sendMessage, clearHistory, abort } = useChat()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = () => {
    if (!input.trim() || isLoading) return
    sendMessage({ query: input.trim(), useCase, topK, useGraph, stream })
    setInput('')
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Use-case bar */}
      <div className="px-4 py-3 border-b border-gray-800">
        <UseCaseSelector value={useCase} onChange={setUseCase} />
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-5">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center text-gray-600 space-y-3 pt-16">
            <Brain size={40} className="text-gray-700" />
            <p className="text-lg font-medium text-gray-500">Ask anything about your documents</p>
            <p className="text-sm max-w-sm">Upload files first, then ask questions. The AI will search your documents and the knowledge graph to answer.</p>
          </div>
        )}
        {messages.map(msg => <Message key={msg.id} msg={msg} />)}
        <div ref={bottomRef} />
      </div>

      {/* Settings panel */}
      {showSettings && (
        <div className="border-t border-gray-800 px-4 py-3 bg-gray-900/50 flex flex-wrap gap-4 text-sm">
          <label className="flex items-center gap-2 text-gray-400">
            Top-K results:
            <input type="range" min={1} max={20} value={topK} onChange={e => setTopK(+e.target.value)} className="w-24 accent-brand-500" />
            <span className="text-gray-300 w-4">{topK}</span>
          </label>
          <label className="flex items-center gap-2 text-gray-400 cursor-pointer">
            <input type="checkbox" checked={useGraph} onChange={e => setUseGraph(e.target.checked)} />
            Use knowledge graph
          </label>
          <label className="flex items-center gap-2 text-gray-400 cursor-pointer">
            <input type="checkbox" checked={stream} onChange={e => setStream(e.target.checked)} />
            Stream response
          </label>
        </div>
      )}

      {/* Input */}
      <div className="border-t border-gray-800 p-4 space-y-2">
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="Ask about your documents…"
            rows={1}
            className="input-field flex-1 resize-none min-h-[42px] max-h-32"
            style={{ height: 'auto' }}
            onInput={e => { e.target.style.height = 'auto'; e.target.style.height = e.target.scrollHeight + 'px' }}
          />
          <div className="flex flex-col gap-1.5">
            {isLoading ? (
              <button onClick={abort} className="btn-primary !bg-red-600 hover:!bg-red-700 p-2.5">
                <Square size={16} />
              </button>
            ) : (
              <button onClick={handleSend} disabled={!input.trim()} className="btn-primary p-2.5">
                <Send size={16} />
              </button>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setShowSettings(s => !s)} className="text-gray-600 hover:text-gray-400 transition-colors">
            <Sliders size={14} />
          </button>
          {messages.length > 0 && (
            <button onClick={clearHistory} className="text-gray-600 hover:text-red-400 transition-colors">
              <Trash2 size={14} />
            </button>
          )}
          <span className="text-gray-700 text-xs ml-auto">Enter to send · Shift+Enter for newline</span>
        </div>
      </div>
    </div>
  )
}
