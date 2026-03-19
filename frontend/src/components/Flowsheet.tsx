import React from 'react'
import { useSimStore } from '../stores/simStore'

interface FlowsheetProps {
  onUnitClick: (unitId: string) => void
}

const Flowsheet: React.FC<FlowsheetProps> = ({ onUnitClick }) => {
  const { unitResults } = useSimStore()

  // Simplified P&ID layout with unit positions
  const units = [
    { id: 'desalter', name: 'Desalter', x: 100, y: 80 },
    { id: 'preheat', name: 'Preheat Train', x: 200, y: 80 },
    { id: 'furnace', name: 'Furnace', x: 320, y: 80 },
    { id: 'cdu', name: 'CDU', x: 450, y: 100, height: 120 },
    { id: 'vdu', name: 'VDU', x: 600, y: 120, height: 100 },
    { id: 'fcc', name: 'FCC', x: 450, y: 280 },
    { id: 'hcu', name: 'HCU', x: 600, y: 280 },
    { id: 'reformer', name: 'Reformer', x: 300, y: 280 },
    { id: 'isom', name: 'Isomerization', x: 150, y: 280 },
    { id: 'gas_plant', name: 'Gas Plant', x: 450, y: 40 },
    { id: 'amine', name: 'Amine', x: 700, y: 80 },
    { id: 'sru', name: 'SRU', x: 800, y: 80 },
  ]

  // Stream connections
  const streams = [
    { from: 'desalter', to: 'preheat' },
    { from: 'preheat', to: 'furnace' },
    { from: 'furnace', to: 'cdu' },
    { from: 'cdu', to: 'vdu' },
    { from: 'cdu', to: 'fcc' },
    { from: 'cdu', to: 'gas_plant' },
    { from: 'vdu', to: 'hcu' },
    { from: 'cdu', to: 'reformer' },
    { from: 'cdu', to: 'isom' },
    { from: 'fcc', to: 'gas_plant' },
    { from: 'gas_plant', to: 'amine' },
    { from: 'amine', to: 'sru' },
  ]

  return (
    <svg
      width="100%"
      height="100%"
      viewBox="0 0 950 400"
      style={{ background: 'var(--bg-surface)' }}
      preserveAspectRatio="xMidYMid meet"
    >
      {/* Title */}
      <text
        x="20"
        y="30"
        fill="var(--muted)"
        fontSize="14"
        fontFamily="Share Tech Mono, monospace"
      >
        SIMPLIFIED REFNERY FLOWSHEET
      </text>

      {/* Draw streams first (behind units) */}
      {streams.map((stream, idx) => {
        const fromUnit = units.find(u => u.id === stream.from)
        const toUnit = units.find(u => u.id === stream.to)
        if (!fromUnit || !toUnit) return null

        return (
          <line
            key={idx}
            x1={fromUnit.x + 40}
            y1={fromUnit.y + 20}
            x2={toUnit.x - 40}
            y2={toUnit.y + 20}
            stroke="var(--hot)"
            strokeWidth="2"
            strokeDasharray="5,5"
            opacity="0.6"
          >
            <animate
              attributeName="stroke-dashoffset"
              from="10"
              to="0"
              dur="1s"
              repeatCount="indefinite"
            />
          </line>
        )
      })}

      {/* Draw units */}
      {units.map((unit) => (
        <g
          key={unit.id}
          onClick={() => onUnitClick(unit.id)}
          style={{ cursor: 'pointer' }}
        >
          {/* Unit shape */}
          {unit.height ? (
            // Column/tower units
            <rect
              x={unit.x - 30}
              y={unit.y - unit.height / 2}
              width="60"
              height={unit.height}
              fill="var(--bg-panel)"
              stroke="var(--border)"
              strokeWidth="2"
              rx="4"
            />
          ) : (
            // Standard units
            <rect
              x={unit.x - 40}
              y={unit.y - 20}
              width="80"
              height="40"
              fill="var(--bg-panel)"
              stroke="var(--border)"
              strokeWidth="2"
              rx="4"
            />
          )}
          
          {/* Unit label */}
          <text
            x={unit.x}
            y={unit.y + 5}
            textAnchor="middle"
            fill="var(--text)"
            fontSize="11"
            fontWeight="600"
            fontFamily="Barlow, sans-serif"
          >
            {unit.name}
          </text>
          
          {/* Status indicator */}
          <circle
            cx={unit.x + 30}
            cy={unit.y - 10}
            r="4"
            fill="var(--h2)"
            opacity="0.8"
          />
        </g>
      ))}

      {/* Product outputs */}
      <g transform="translate(850, 50)">
        <text x="0" y="0" fill="var(--muted)" fontSize="10" fontFamily="Share Tech Mono, monospace">
          PRODUCTS:
        </text>
        <text x="0" y="18" fill="var(--hot)" fontSize="10">• LPG</text>
        <text x="0" y="34" fill="var(--cold)" fontSize="10">• Naphtha</text>
        <text x="0" y="50" fill="#34d399" fontSize="10">• Jet Fuel</text>
        <text x="0" y="66" fill="#fb923c" fontSize="10">• Diesel</text>
        <text x="0" y="82" fill="#a855f7" fontSize="10">• Fuel Oil</text>
      </g>
    </svg>
  )
}

export default Flowsheet
