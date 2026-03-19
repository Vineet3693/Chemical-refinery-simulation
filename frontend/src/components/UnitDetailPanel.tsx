import React from 'react'

interface UnitDetailPanelProps {
  unitId: string
  onClose: () => void
}

const UnitDetailPanel: React.FC<UnitDetailPanelProps> = ({ unitId, onClose }) => {
  const unitNames: Record<string, string> = {
    desalter: 'Electrostatic Desalter',
    preheat: 'Crude Preheat Train',
    furnace: 'Furnace',
    cdu: 'Crude Distillation Unit',
    vdu: 'Vacuum Distillation Unit',
    fcc: 'Fluid Catalytic Cracker',
    hcu: 'Hydrocracker',
    reformer: 'CCR Reformer',
    isom: 'Isomerization',
    gas_plant: 'Gas Plant',
    amine: 'Amine Treater',
    sru: 'Sulfur Recovery Unit',
  }

  const unitData: Record<string, any> = {
    cdu: {
      temperature: 365,
      pressure: 1.8,
      refluxRatio: 2.5,
      loading: 78,
      status: 'normal',
    },
    fcc: {
      riserTemp: 525,
      regeneratorTemp: 710,
      catalystRate: 450,
      loading: 82,
      status: 'normal',
    },
  }

  const data = unitData[unitId] || {
    temperature: 0,
    pressure: 0,
    loading: 0,
    status: 'unknown',
  }

  return (
    <div style={{
      position: 'absolute',
      top: '20px',
      right: '20px',
      width: '320px',
      background: 'var(--bg-panel)',
      border: '1px solid var(--border)',
      borderRadius: '8px',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      zIndex: 100,
      overflow: 'hidden',
    }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '16px',
        borderBottom: '1px solid var(--border)',
        background: 'var(--bg-surface)',
      }}>
        <div>
          <h2 style={{
            fontSize: '16px',
            fontWeight: 700,
            color: 'var(--text)',
            fontFamily: 'Barlow Condensed, sans-serif',
          }}>
            {unitNames[unitId] || unitId.toUpperCase()}
          </h2>
          <p style={{
            fontSize: '10px',
            color: 'var(--muted)',
            marginTop: '4px',
            fontFamily: 'Share Tech Mono, monospace',
          }}>
            UNIT ID: {unitId.toUpperCase()}
          </p>
        </div>
        
        <button
          onClick={onClose}
          style={{
            width: '28px',
            height: '28px',
            borderRadius: '50%',
            background: 'transparent',
            border: '1px solid var(--border)',
            color: 'var(--muted)',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          ✕
        </button>
      </div>

      {/* Content */}
      <div style={{ padding: '16px' }}>
        {/* Status indicator */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          marginBottom: '20px',
          padding: '8px 12px',
          background: data.status === 'normal' 
            ? 'rgba(52, 211, 153, 0.1)' 
            : 'rgba(251, 146, 60, 0.1)',
          borderRadius: '4px',
          border: `1px solid ${data.status === 'normal' ? 'var(--h2)' : 'var(--warning)'}`,
        }}>
          <div style={{
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            background: data.status === 'normal' ? 'var(--h2)' : 'var(--warning)',
            animation: 'pulse 2s infinite',
          }} />
          <span style={{
            fontSize: '11px',
            fontWeight: 600,
            color: data.status === 'normal' ? 'var(--h2)' : 'var(--warning)',
            textTransform: 'uppercase',
          }}>
            {data.status === 'normal' ? 'Operating Normal' : 'Warning'}
          </span>
        </div>

        {/* Operating parameters */}
        <div style={{ marginBottom: '20px' }}>
          <h3 style={{
            fontSize: '11px',
            fontWeight: 600,
            color: 'var(--muted)',
            marginBottom: '12px',
            textTransform: 'uppercase',
            letterSpacing: '0.5px',
          }}>
            Operating Parameters
          </h3>
          
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            {data.temperature > 0 && (
              <div>
                <div style={{ fontSize: '9px', color: 'var(--muted)', marginBottom: '4px' }}>
                  TEMPERATURE
                </div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: 'var(--hot)' }}>
                  {data.temperature.toFixed(0)}°C
                </div>
              </div>
            )}
            
            {data.pressure > 0 && (
              <div>
                <div style={{ fontSize: '9px', color: 'var(--muted)', marginBottom: '4px' }}>
                  PRESSURE
                </div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: 'var(--cold)' }}>
                  {data.pressure.toFixed(1)} bar
                </div>
              </div>
            )}
            
            {data.refluxRatio && (
              <div>
                <div style={{ fontSize: '9px', color: 'var(--muted)', marginBottom: '4px' }}>
                  REFLUX RATIO
                </div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: 'var(--text)' }}>
                  {data.refluxRatio.toFixed(2)}
                </div>
              </div>
            )}
            
            {data.catalystRate && (
              <div>
                <div style={{ fontSize: '9px', color: 'var(--muted)', marginBottom: '4px' }}>
                  CATALYST RATE
                </div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: 'var(--text)' }}>
                  {data.catalystRate} t/h
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Loading gauge */}
        {data.loading > 0 && (
          <div style={{ marginBottom: '20px' }}>
            <div style={{ 
              display: 'flex', 
              justifyContent: 'space-between',
              marginBottom: '8px',
            }}>
              <span style={{ fontSize: '9px', color: 'var(--muted)' }}>UNIT LOADING</span>
              <span style={{ fontSize: '9px', color: 'var(--text)' }}>{data.loading}%</span>
            </div>
            <div style={{
              height: '8px',
              background: 'var(--bg-surface)',
              borderRadius: '4px',
              overflow: 'hidden',
            }}>
              <div style={{
                width: `${data.loading}%`,
                height: '100%',
                background: data.loading > 90 
                  ? 'var(--danger)' 
                  : data.loading > 75 
                    ? 'var(--warning)' 
                    : 'var(--h2)',
                transition: 'width 0.3s ease',
              }} />
            </div>
          </div>
        )}

        {/* Actions */}
        <div style={{
          display: 'flex',
          gap: '8px',
          marginTop: '20px',
        }}>
          <button
            style={{
              flex: 1,
              padding: '10px',
              background: 'var(--hot)',
              color: '#000',
              border: 'none',
              borderRadius: '4px',
              fontWeight: 600,
              fontSize: '11px',
              cursor: 'pointer',
            }}
          >
            VIEW DETAILS
          </button>
          <button
            style={{
              flex: 1,
              padding: '10px',
              background: 'transparent',
              color: 'var(--text)',
              border: '1px solid var(--border)',
              borderRadius: '4px',
              fontWeight: 600,
              fontSize: '11px',
              cursor: 'pointer',
            }}
          >
            TRENDS
          </button>
        </div>
      </div>
    </div>
  )
}

export default UnitDetailPanel
