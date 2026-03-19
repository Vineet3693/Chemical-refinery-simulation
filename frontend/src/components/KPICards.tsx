import React from 'react'
import { useSimStore } from '../stores/simStore'

const KPICards: React.FC = () => {
  const { kpis } = useSimStore()

  const cards = [
    { 
      label: 'TOTAL FEED', 
      value: `${kpis.totalFeed.toFixed(1)}`, 
      unit: 't/h',
      color: 'var(--hot)',
      accent: 'border-accent-hot',
    },
    { 
      label: 'GROSS MARGIN', 
      value: `$${kpis.grossMargin.toFixed(2)}`, 
      unit: '/bbl',
      color: kpis.grossMargin >= 0 ? 'var(--h2)' : 'var(--danger)',
      accent: kpis.grossMargin >= 0 ? 'border-accent-h2' : 'border-accent-danger',
    },
    { 
      label: 'NET MARGIN', 
      value: `$${kpis.netMargin.toFixed(2)}`, 
      unit: '/bbl',
      color: kpis.netMargin >= 0 ? 'var(--h2)' : 'var(--danger)',
      accent: kpis.netMargin >= 0 ? 'border-accent-h2' : 'border-accent-danger',
    },
    { 
      label: 'H₂ BALANCE', 
      value: `${kpis.h2Balance.toFixed(1)}`, 
      unit: 't/d',
      color: kpis.h2Balance >= 0 ? 'var(--cold)' : 'var(--warning)',
      accent: kpis.h2Balance >= 0 ? 'border-accent-cold' : '',
    },
    { 
      label: 'CO₂ EMISSIONS', 
      value: `${kpis.co2Emissions.toFixed(0)}`, 
      unit: 't/d',
      color: 'var(--muted)',
      accent: '',
    },
    { 
      label: 'ENERGY INTENSITY', 
      value: `${kpis.energyIntensity.toFixed(1)}`, 
      unit: 'MBTU/bbl',
      color: 'var(--cold)',
      accent: 'border-accent-cold',
    },
    { 
      label: 'UTILIZATION', 
      value: `${kpis.utilization.toFixed(1)}`, 
      unit: '%',
      color: 'var(--hot)',
      accent: 'border-accent-hot',
    },
    { 
      label: 'TOTAL PRODUCTS', 
      value: `${kpis.totalProducts.toFixed(1)}`, 
      unit: 't/h',
      color: 'var(--h2)',
      accent: 'border-accent-h2',
    },
  ]

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(4, 1fr)',
      gap: '8px',
      padding: '8px',
    }}>
      {cards.map((card, idx) => (
        <div
          key={idx}
          className={card.accent}
          style={{
            background: 'var(--bg-panel)',
            border: '1px solid var(--border)',
            borderRadius: '4px',
            padding: '12px',
            position: 'relative',
            overflow: 'hidden',
          }}
        >
          <div style={{
            fontSize: '10px',
            color: 'var(--muted)',
            fontFamily: 'Share Tech Mono, monospace',
            marginBottom: '6px',
            letterSpacing: '0.5px',
          }}>
            {card.label}
          </div>
          
          <div style={{
            display: 'flex',
            alignItems: 'baseline',
            gap: '4px',
          }}>
            <span style={{
              fontSize: '24px',
              fontWeight: 700,
              fontFamily: 'Barlow Condensed, sans-serif',
              color: card.color,
            }}>
              {card.value}
            </span>
            <span style={{
              fontSize: '12px',
              color: 'var(--muted)',
            }}>
              {card.unit}
            </span>
          </div>
          
          {/* Pulse indicator */}
          <div style={{
            position: 'absolute',
            top: '8px',
            right: '8px',
            width: '6px',
            height: '6px',
            borderRadius: '50%',
            background: card.color,
            opacity: 0.6,
            animation: 'pulse 2s infinite',
          }} />
        </div>
      ))}
    </div>
  )
}

export default KPICards
