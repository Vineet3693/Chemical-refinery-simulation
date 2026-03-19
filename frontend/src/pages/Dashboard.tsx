import React, { useState } from 'react'
import { useSimStore } from '../stores/simStore'
import { useUIStore } from '../stores/uiStore'
import ControlPanel from '../components/ControlPanel'
import Flowsheet from '../components/Flowsheet'
import KPICards from '../components/KPICards'
import YieldChart from '../components/YieldChart'
import TrendChart from '../components/TrendChart'
import AlarmConsole from '../components/AlarmConsole'
import UnitDetailPanel from '../components/UnitDetailPanel'

const Dashboard: React.FC = () => {
  const { kpis, runSimulation, liveMode, toggleLiveMode } = useSimStore()
  const { setSelectedUnit, selectedUnit } = useUIStore()
  const [isRunning, setIsRunning] = useState(false)

  const handleRunSimulation = async () => {
    setIsRunning(true)
    await runSimulation()
    setIsRunning(false)
  }

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: '280px 1fr 350px',
      gridTemplateRows: '60px 1fr 200px',
      gap: '8px',
      width: '100vw',
      height: '100vh',
      padding: '8px',
      background: 'var(--bg)',
    }}>
      {/* Header */}
      <header style={{
        gridColumn: '1 / -1',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 20px',
        background: 'var(--bg-panel)',
        border: '1px solid var(--border)',
        borderRadius: '4px',
      }}>
        <div>
          <h1 style={{ 
            fontSize: '24px', 
            fontWeight: 700,
            fontFamily: 'Barlow Condensed, sans-serif',
            color: 'var(--text)',
          }}>
            ChemRAG Refinery Simulator
          </h1>
          <p style={{ fontSize: '12px', color: 'var(--muted)' }}>
            Digital Twin - BS-VI Compliance Mode
          </p>
        </div>
        
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <button
            onClick={handleRunSimulation}
            disabled={isRunning}
            style={{
              padding: '10px 24px',
              background: isRunning ? 'var(--muted)' : 'var(--hot)',
              color: '#000',
              border: 'none',
              borderRadius: '4px',
              fontWeight: 600,
              cursor: isRunning ? 'not-allowed' : 'pointer',
            }}
          >
            {isRunning ? 'Running...' : 'Run Simulation'}
          </button>
          
          <button
            onClick={toggleLiveMode}
            style={{
              padding: '10px 24px',
              background: liveMode ? 'var(--h2)' : 'var(--bg-surface)',
              color: liveMode ? '#000' : 'var(--text)',
              border: `1px solid ${liveMode ? 'var(--h2)' : 'var(--border)'}`,
              borderRadius: '4px',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {liveMode ? '● Live Mode' : '○ Live Mode'}
          </button>
        </div>
      </header>

      {/* Left Sidebar - Control Panel */}
      <aside style={{
        gridRow: '2 / 3',
        background: 'var(--bg-panel)',
        border: '1px solid var(--border)',
        borderRadius: '4px',
        overflow: 'auto',
      }}>
        <ControlPanel />
      </aside>

      {/* Center - Flowsheet */}
      <main style={{
        gridRow: '2 / 3',
        background: 'var(--bg-surface)',
        border: '1px solid var(--border)',
        borderRadius: '4px',
        position: 'relative',
        overflow: 'hidden',
      }}>
        <Flowsheet onUnitClick={(unitId) => setSelectedUnit(unitId)} />
        
        {selectedUnit && (
          <UnitDetailPanel 
            unitId={selectedUnit}
            onClose={() => setSelectedUnit(null)}
          />
        )}
      </main>

      {/* Right Sidebar - KPIs & Charts */}
      <aside style={{
        gridRow: '2 / 3',
        display: 'flex',
        flexDirection: 'column',
        gap: '8px',
        overflow: 'auto',
      }}>
        <KPICards />
        <div style={{
          flex: 1,
          background: 'var(--bg-panel)',
          border: '1px solid var(--border)',
          borderRadius: '4px',
          padding: '12px',
          minHeight: 0,
        }}>
          <YieldChart />
        </div>
      </aside>

      {/* Bottom - Trend Chart & Alarms */}
      <section style={{
        gridColumn: '1 / -1',
        gridRow: '3 / 4',
        display: 'grid',
        gridTemplateColumns: '1fr 400px',
        gap: '8px',
      }}>
        <div style={{
          background: 'var(--bg-panel)',
          border: '1px solid var(--border)',
          borderRadius: '4px',
          padding: '12px',
          overflow: 'auto',
        }}>
          <TrendChart />
        </div>
        
        <div style={{
          background: 'var(--bg-panel)',
          border: '1px solid var(--border)',
          borderRadius: '4px',
          overflow: 'auto',
        }}>
          <AlarmConsole />
        </div>
      </section>
    </div>
  )
}

export default Dashboard
