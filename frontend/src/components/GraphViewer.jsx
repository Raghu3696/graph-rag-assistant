// components/GraphViewer.jsx
import { useState, useEffect, useRef, useCallback } from 'react'
import { Search, RefreshCw, ZoomIn, ZoomOut, Info } from 'lucide-react'
import { getGraphData, getGraphStats, searchGraphEntities } from '../utils/api'

const NODE_COLORS = {
  ORG:        '#6366f1', TECH:       '#22d3ee', CONCEPT:    '#f59e0b',
  PERSON:     '#34d399', REGULATION: '#f87171', SERVICE:    '#a78bfa',
  METRIC:     '#fb923c', OTHER:      '#94a3b8',
}

function Legend() {
  return (
    <div className="flex flex-wrap gap-2 text-xs">
      {Object.entries(NODE_COLORS).map(([type, color]) => (
        <span key={type} className="flex items-center gap-1 text-gray-400">
          <span className="w-2 h-2 rounded-full inline-block" style={{ background: color }} />
          {type}
        </span>
      ))}
    </div>
  )
}

export default function GraphViewer() {
  const [nodes, setNodes]     = useState([])
  const [edges, setEdges]     = useState([])
  const [stats, setStats]     = useState(null)
  const [selected, setSelected] = useState(null)
  const [query, setQuery]     = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError]     = useState(null)
  const [zoom, setZoom]       = useState(1)
  const [pan, setPan]         = useState({ x: 0, y: 0 })
  const svgRef  = useRef()
  const dragRef = useRef(null)

  const loadGraph = useCallback(async () => {
    setLoading(true); setError(null)
    try {
      const [data, st] = await Promise.all([getGraphData(null, 120), getGraphStats()])
      layoutNodes(data.nodes || [], data.edges || [])
      setStats(st)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  const layoutNodes = (rawNodes, rawEdges) => {
    // Simple force-directed-ish layout: radial + random jitter
    const w = 800, h = 600, cx = w / 2, cy = h / 2
    const placed = rawNodes.map((n, i) => {
      const angle = (i / rawNodes.length) * 2 * Math.PI
      const r = 100 + Math.random() * 180
      return { ...n, x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) }
    })
    setNodes(placed)
    setEdges(rawEdges)
  }

  useEffect(() => { loadGraph() }, [loadGraph])

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!query.trim()) return
    setLoading(true)
    try {
      const res = await searchGraphEntities(query.trim(), 20)
      const found = res.entities || []
      if (found.length === 0) { setError('No entities found'); return }
      layoutNodes(found.map(n => ({ ...n, id: n.name })), [])
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  // SVG drag / pan
  const onMouseDown = (e) => {
    if (e.target === svgRef.current || e.target.tagName === 'line') {
      dragRef.current = { x: e.clientX - pan.x, y: e.clientY - pan.y }
    }
  }
  const onMouseMove = (e) => {
    if (!dragRef.current) return
    setPan({ x: e.clientX - dragRef.current.x, y: e.clientY - dragRef.current.y })
  }
  const onMouseUp = () => { dragRef.current = null }

  const nodeById = Object.fromEntries(nodes.map(n => [n.id, n]))

  return (
    <div className="flex flex-col h-full gap-3">
      {/* Toolbar */}
      <div className="flex flex-wrap gap-3 items-center">
        <form onSubmit={handleSearch} className="flex gap-2 flex-1">
          <input
            value={query} onChange={e => setQuery(e.target.value)}
            placeholder="Search entities…"
            className="input-field flex-1"
          />
          <button type="submit" className="btn-primary px-3"><Search size={15} /></button>
        </form>
        <button onClick={loadGraph} className="btn-ghost px-3" title="Reload">
          <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
        </button>
        <button onClick={() => setZoom(z => Math.min(z + 0.2, 3))} className="btn-ghost px-3"><ZoomIn size={15} /></button>
        <button onClick={() => setZoom(z => Math.max(z - 0.2, 0.3))} className="btn-ghost px-3"><ZoomOut size={15} /></button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="flex gap-4 text-xs text-gray-500">
          <span>🔵 {stats.entities ?? 0} entities</span>
          <span>🔗 {stats.relationships ?? 0} relationships</span>
        </div>
      )}

      {error && <p className="text-red-400 text-sm">{error}</p>}

      {/* Canvas */}
      <div className="relative flex-1 card overflow-hidden">
        {loading && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-900/70 z-10 rounded-xl">
            <RefreshCw size={28} className="animate-spin text-brand-400" />
          </div>
        )}
        {nodes.length === 0 && !loading && (
          <div className="absolute inset-0 flex flex-col items-center justify-center text-gray-600 gap-2">
            <Info size={32} />
            <p>No graph data yet. Upload documents to build the knowledge graph.</p>
          </div>
        )}
        <svg
          ref={svgRef}
          className="w-full h-full cursor-grab active:cursor-grabbing"
          onMouseDown={onMouseDown} onMouseMove={onMouseMove} onMouseUp={onMouseUp} onMouseLeave={onMouseUp}
        >
          <g transform={`translate(${pan.x},${pan.y}) scale(${zoom})`}>
            {/* Edges */}
            {edges.map((e, i) => {
              const s = nodeById[e.source], t = nodeById[e.target]
              if (!s || !t) return null
              return (
                <g key={i}>
                  <line x1={s.x} y1={s.y} x2={t.x} y2={t.y} stroke="#374151" strokeWidth={1.5} />
                  <text x={(s.x + t.x) / 2} y={(s.y + t.y) / 2} fill="#6b7280" fontSize={8} textAnchor="middle">
                    {e.label}
                  </text>
                </g>
              )
            })}
            {/* Nodes */}
            {nodes.map(n => {
              const color = NODE_COLORS[n.type] ?? NODE_COLORS.OTHER
              const isSelected = selected?.id === n.id
              return (
                <g key={n.id} className="cursor-pointer" onClick={() => setSelected(n === selected ? null : n)}>
                  <circle cx={n.x} cy={n.y} r={isSelected ? 18 : 12}
                    fill={color} fillOpacity={0.85}
                    stroke={isSelected ? '#fff' : color} strokeWidth={isSelected ? 2 : 0}
                    style={{ filter: isSelected ? 'drop-shadow(0 0 6px ' + color + ')' : undefined }}
                  />
                  <text x={n.x} y={n.y + 22} textAnchor="middle" fill="#e5e7eb" fontSize={9}>
                    {(n.name || '').slice(0, 18)}
                  </text>
                </g>
              )
            })}
          </g>
        </svg>
      </div>

      {/* Selected entity detail */}
      {selected && (
        <div className="card p-3 text-sm space-y-1">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full" style={{ background: NODE_COLORS[selected.type] ?? NODE_COLORS.OTHER }} />
            <span className="font-semibold text-gray-200">{selected.name}</span>
            <span className="tag bg-gray-800 text-gray-400 border border-gray-700 ml-1">{selected.type}</span>
          </div>
          {selected.description && <p className="text-gray-400 text-xs">{selected.description}</p>}
        </div>
      )}

      <Legend />
    </div>
  )
}
