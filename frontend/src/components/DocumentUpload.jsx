// components/DocumentUpload.jsx
import { useState, useRef, useCallback } from 'react'
import { Upload, FileText, CheckCircle, AlertCircle, Loader, X } from 'lucide-react'
import { clsx } from 'clsx'
import { uploadDocument } from '../utils/api'
import { USE_CASES } from './UseCaseSelector'

function FileRow({ entry, onRemove }) {
  const { file, status, result, error } = entry
  const icons = {
    pending:   <FileText size={15} className="text-gray-500 mt-0.5" />,
    uploading: <Loader   size={15} className="text-brand-400 animate-spin mt-0.5" />,
    success:   <CheckCircle size={15} className="text-green-400 mt-0.5" />,
    error:     <AlertCircle size={15} className="text-red-400 mt-0.5" />,
  }
  return (
    <div className={clsx('flex items-start gap-3 p-3 rounded-lg border text-sm',
      status === 'success'  && 'bg-green-950/30 border-green-900/40',
      status === 'error'    && 'bg-red-950/30 border-red-900/40',
      status === 'uploading'&& 'bg-brand-500/10 border-brand-500/30',
      status === 'pending'  && 'bg-gray-800/40 border-gray-700/40',
    )}>
      {icons[status]}
      <div className="flex-1 min-w-0">
        <p className="font-medium text-gray-200 truncate">{file.name}</p>
        <p className="text-gray-600 text-xs">{(file.size / 1024).toFixed(1)} KB</p>
        {result && (
          <p className="text-green-400 text-xs mt-0.5">
            ✓ {result.chunks_created} chunks · {result.vectors_stored} vectors
            {result.graph_entities > 0 && ` · ${result.graph_entities} graph entities`}
          </p>
        )}
        {error && <p className="text-red-400 text-xs mt-0.5">✗ {error}</p>}
      </div>
      {status === 'pending' && (
        <button onClick={onRemove} className="text-gray-600 hover:text-gray-400 shrink-0">
          <X size={14} />
        </button>
      )}
    </div>
  )
}

export default function DocumentUpload({ onUploadComplete }) {
  const [files, setFiles] = useState([])
  const [useCase, setUseCase]     = useState('general')
  const [buildGraph, setBuildGraph] = useState(true)
  const [dragging, setDragging]   = useState(false)
  const inputRef = useRef()

  const addFiles = useCallback((rawFiles) => {
    const entries = Array.from(rawFiles).map(f => ({
      id: `${f.name}-${Date.now()}`, file: f, status: 'pending', result: null, error: null,
    }))
    setFiles(prev => [...prev, ...entries])
  }, [])

  const handleDrop = (e) => { e.preventDefault(); setDragging(false); addFiles(e.dataTransfer.files) }

  const uploadAll = async () => {
    const pending = files.filter(f => f.status === 'pending')
    for (const entry of pending) {
      setFiles(prev => prev.map(f => f.id === entry.id ? { ...f, status: 'uploading' } : f))
      try {
        const result = await uploadDocument(entry.file, useCase, buildGraph)
        setFiles(prev => prev.map(f => f.id === entry.id ? { ...f, status: 'success', result } : f))
        onUploadComplete?.(result)
      } catch (err) {
        setFiles(prev => prev.map(f => f.id === entry.id ? { ...f, status: 'error', error: err.message } : f))
      }
    }
  }

  const pendingCount = files.filter(f => f.status === 'pending').length

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        onDrop={handleDrop}
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onClick={() => inputRef.current?.click()}
        className={clsx(
          'border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all',
          dragging ? 'border-brand-500 bg-brand-500/10' : 'border-gray-700 hover:border-gray-500 hover:bg-gray-800/20'
        )}
      >
        <Upload size={28} className="mx-auto mb-3 text-gray-500" />
        <p className="text-gray-300 font-medium">Drop files here or click to browse</p>
        <p className="text-gray-600 text-xs mt-1">PDF · TXT · Markdown · DOCX · Max 50 MB</p>
        <input
          ref={inputRef} type="file" multiple
          accept=".pdf,.txt,.md,.markdown,.docx"
          className="hidden"
          onChange={e => addFiles(e.target.files)}
        />
      </div>

      {/* Options */}
      <div className="flex flex-wrap gap-4 items-center">
        <div className="flex items-center gap-2">
          <span className="text-sm text-gray-400">Use case:</span>
          <select value={useCase} onChange={e => setUseCase(e.target.value)} className="input-field py-1 text-xs">
            {USE_CASES.map(uc => <option key={uc.id} value={uc.id}>{uc.icon} {uc.label}</option>)}
          </select>
        </div>
        <label className="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
          <input type="checkbox" checked={buildGraph} onChange={e => setBuildGraph(e.target.checked)} />
          Build knowledge graph
        </label>
      </div>

      {/* File list */}
      {files.length > 0 && (
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {files.map(entry => (
            <FileRow key={entry.id} entry={entry} onRemove={() => setFiles(p => p.filter(f => f.id !== entry.id))} />
          ))}
        </div>
      )}

      {/* Actions */}
      <div className="flex gap-3">
        <button onClick={uploadAll} disabled={!pendingCount} className="btn-primary flex-1">
          {pendingCount > 0 ? `Upload ${pendingCount} file${pendingCount > 1 ? 's' : ''}` : 'All files processed'}
        </button>
        {files.length > 0 && (
          <button onClick={() => setFiles([])} className="btn-ghost">Clear</button>
        )}
      </div>
    </div>
  )
}
