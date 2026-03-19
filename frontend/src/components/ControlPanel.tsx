import React from 'react'
import { useSimStore } from '../stores/simStore'

const ControlPanel: React.FC = () => {
  const { 
    feedRate, setFeedRate, 
    crudeType, setCrudeType,
    furnaceTemp, setFurnaceTemp,
    refluxRatio, setRefluxRatio,
  } = useSimStore()

  const crudes = [
    { id: 'arab_light', name: 'Arab Light' },
    { id: 'arab_heavy', name: 'Arab Heavy' },
    { id: 'bombay_high', name: 'Bombay High (India)' },
    { id: 'ravva', name: 'Ravva (India)' },
    { id: 'mangala', name: 'Mangala (India)' },
    { id: 'urals', name: 'Russian Urals' },
    { id: 'espo', name: 'Russian ESPO' },
    { id: 'bonny_light', name: 'Nigerian Bonny Light' },
    { id: 'basra_light', name: 'Iraqi Basra Light' },
    { id: 'maya', name: 'Mexican Maya' },
  ]

  return (
    <div style={{ padding: '16px' }}>
      <h2 style={{ 
        fontSize: '16px', 
        fontWeight: 600,
        marginBottom: '16px',
        color: 'var(--text)',
        borderBottom: '1px solid var(--border)',
        paddingBottom: '8px',
      }}>
        Operating Controls
      </h2>

      {/* Crude Selection */}
      <div style={{ marginBottom: '20px' }}>
        <label style={{ 
          display: 'block', 
          fontSize: '12px', 
          color: 'var(--muted)',
          marginBottom: '8px',
          fontFamily: 'Share Tech Mono, monospace',
        }}>
          CRUDE TYPE
        </label>
        <select
          value={crudeType}
          onChange={(e) => setCrudeType(e.target.value)}
          style={{
            width: '100%',
            padding: '10px',
            background: 'var(--bg-surface)',
            border: '1px solid var(--border)',
            borderRadius: '4px',
            color: 'var(--text)',
            fontSize: '14px',
            cursor: 'pointer',
          }}
        >
          {crudes.map((crude) => (
            <option key={crude.id} value={crude.id}>
              {crude.name}
            </option>
          ))}
        </select>
      </div>

      {/* Feed Rate */}
      <div style={{ marginBottom: '20px' }}>
        <label style={{ 
          display: 'block', 
          fontSize: '12px', 
          color: 'var(--muted)',
          marginBottom: '8px',
          fontFamily: 'Share Tech Mono, monospace',
        }}>
          FEED RATE: {feedRate.toFixed(1)} t/h
        </label>
        <input
          type="range"
          min="50"
          max="200"
          step="1"
          value={feedRate}
          onChange={(e) => setFeedRate(parseFloat(e.target.value))}
          style={{
            width: '100%',
            accentColor: 'var(--hot)',
          }}
        />
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between',
          fontSize: '10px',
          color: 'var(--muted)',
          marginTop: '4px',
        }}>
          <span>50</span>
          <span>200</span>
        </div>
      </div>

      {/* Furnace Temperature */}
      <div style={{ marginBottom: '20px' }}>
        <label style={{ 
          display: 'block', 
          fontSize: '12px', 
          color: 'var(--muted)',
          marginBottom: '8px',
          fontFamily: 'Share Tech Mono, monospace',
        }}>
          FURNACE TEMP: {furnaceTemp.toFixed(0)}°C
        </label>
        <input
          type="range"
          min="320"
          max="400"
          step="1"
          value={furnaceTemp}
          onChange={(e) => setFurnaceTemp(parseFloat(e.target.value))}
          style={{
            width: '100%',
            accentColor: 'var(--hot)',
          }}
        />
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between',
          fontSize: '10px',
          color: 'var(--muted)',
          marginTop: '4px',
        }}>
          <span>320°C</span>
          <span>400°C</span>
        </div>
      </div>

      {/* Reflux Ratio */}
      <div style={{ marginBottom: '20px' }}>
        <label style={{ 
          display: 'block', 
          fontSize: '12px', 
          color: 'var(--muted)',
          marginBottom: '8px',
          fontFamily: 'Share Tech Mono, monospace',
        }}>
          REFLUX RATIO: {refluxRatio.toFixed(2)}
        </label>
        <input
          type="range"
          min="0.5"
          max="5.0"
          step="0.1"
          value={refluxRatio}
          onChange={(e) => setRefluxRatio(parseFloat(e.target.value))}
          style={{
            width: '100%',
            accentColor: 'var(--cold)',
          }}
        />
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between',
          fontSize: '10px',
          color: 'var(--muted)',
          marginTop: '4px',
        }}>
          <span>0.5</span>
          <span>5.0</span>
        </div>
      </div>

      {/* Info Box */}
      <div style={{
        marginTop: '24px',
        padding: '12px',
        background: 'var(--bg-surface)',
        border: '1px solid var(--border)',
        borderRadius: '4px',
      }}>
        <p style={{ 
          fontSize: '11px', 
          color: 'var(--muted)',
          lineHeight: 1.6,
        }}>
          Adjust operating parameters to optimize refinery performance. 
          Changes will affect product yields, energy consumption, and margins.
        </p>
      </div>
    </div>
  )
}

export default ControlPanel
