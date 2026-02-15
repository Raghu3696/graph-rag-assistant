// components/UseCaseSelector.jsx
import { clsx } from 'clsx'

export const USE_CASES = [
  { id: 'general',    label: 'General',    icon: '🔍', desc: 'General Q&A' },
  { id: 'enterprise', label: 'Enterprise', icon: '🏢', desc: 'Internal docs & policies' },
  { id: 'cloud',      label: 'Cloud',      icon: '☁️',  desc: 'Architecture & cost' },
  { id: 'incident',   label: 'Incident',   icon: '🛡️', desc: 'Root cause analysis' },
  { id: 'policy',     label: 'Policy',     icon: '⚖️',  desc: 'Regulations & compliance' },
  { id: 'research',   label: 'Research',   icon: '🧬', desc: 'Paper synthesis' },
]

export default function UseCaseSelector({ value, onChange }) {
  return (
    <div className="flex flex-wrap gap-2">
      {USE_CASES.map(uc => (
        <button
          key={uc.id}
          onClick={() => onChange(uc.id)}
          title={uc.desc}
          className={clsx(
            'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-all',
            value === uc.id
              ? 'bg-brand-500 text-white shadow-lg shadow-brand-500/20'
              : 'bg-gray-800 text-gray-400 hover:bg-gray-700 hover:text-gray-200'
          )}
        >
          <span>{uc.icon}</span>
          <span>{uc.label}</span>
        </button>
      ))}
    </div>
  )
}
