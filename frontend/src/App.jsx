// App.jsx — Root component with tab navigation
import { useState } from 'react'
import { clsx } from 'clsx'
import ChatInterface  from './components/ChatInterface'
import DocumentUpload from './components/DocumentUpload'
import GraphViewer    from './components/GraphViewer'

const TABS = [
  { id: 'chat',     label: '💬 Chat' },
  { id: 'upload',   label: '📄 Documents' },
  { id: 'graph',    label: '🕸️ Graph' },
]

export default function App() {
  const [tab, setTab] = useState('chat')

  return (
    <div className="min-h-screen bg-gray-950 flex flex-col">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-2xl">🧠</span>
          <div>
            <h1 className="font-bold text-gray-100 leading-tight">RAG Knowledge Graph</h1>
            <p className="text-xs text-gray-500">Multi-agent AI · Vector + Graph retrieval</p>
          </div>
        </div>
        <nav className="flex gap-1 bg-gray-900 border border-gray-800 p-1 rounded-xl">
          {TABS.map(t => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={clsx(
                'px-4 py-1.5 rounded-lg text-sm font-medium transition-all',
                tab === t.id
                  ? 'bg-brand-500 text-white shadow-md'
                  : 'text-gray-400 hover:text-gray-200'
              )}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      {/* Content */}
      <main className="flex-1 overflow-hidden">
        <div className={clsx('h-full', tab !== 'chat' && 'hidden')}>
          <ChatInterface />
        </div>
        <div className={clsx('h-full overflow-auto p-6', tab !== 'upload' && 'hidden')}>
          <div className="max-w-2xl mx-auto">
            <h2 className="text-xl font-semibold text-gray-100 mb-1">Upload Documents</h2>
            <p className="text-gray-500 text-sm mb-6">
              Supported formats: PDF, TXT, Markdown, DOCX
            </p>
            <div className="card p-6">
              <DocumentUpload onUploadComplete={(r) => console.log('Uploaded:', r)} />
            </div>
          </div>
        </div>
        <div className={clsx('h-full flex flex-col p-6 gap-4', tab !== 'graph' && 'hidden')}>
          <div className="flex-shrink-0">
            <h2 className="text-xl font-semibold text-gray-100 mb-1">Knowledge Graph</h2>
            <p className="text-gray-500 text-sm">
              Entities and relationships extracted from your documents
            </p>
          </div>
          <div className="flex-1 min-h-0">
            <GraphViewer />
          </div>
        </div>
      </main>
    </div>
  )
}
