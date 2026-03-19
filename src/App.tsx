/** Main App Component */
import React from 'react';
import { useSimStore } from './stores/simStore';
import { useSimWS } from './hooks/useSimWS';
import { ControlPanel } from './components/ControlPanel';
import { KPICards } from './components/KPICards';

const App: React.FC = () => {
  const { connected, startSimulation, stopSimulation, error } = useSimWS();
  const { running, alarms, selectedUnit, setSelectedUnit } = useSimStore();

  return (
    <div className="app" style={{
      minHeight: '100vh',
      background: 'var(--bg)',
      color: 'var(--text)',
      fontFamily: 'Barlow'
    }}>
      {/* Header */}
      <header style={{
        background: 'var(--bg-panel)',
        borderBottom: '2px solid var(--hot)',
        padding: '16px 24px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <div>
          <h1 style={{
            fontSize: '24px',
            fontFamily: 'Barlow Condensed',
            fontWeight: 900,
            margin: 0,
            color: 'var(--hot)'
          }}>
            ChemRAG Refinery Simulator
          </h1>
          <p style={{
            fontSize: '12px',
            color: 'var(--muted)',
            margin: '4px 0 0 0',
            fontFamily: 'Share Tech Mono'
          }}>
            AI-Powered Digital Twin • India-First • BS-VI Compliant
          </p>
        </div>
        
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          {/* Connection Status */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            fontSize: '12px',
            fontFamily: 'Share Tech Mono'
          }}>
            <div style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              background: connected ? '#22c55e' : '#ef4444',
              animation: connected ? 'pulse 2s infinite' : 'none'
            }} />
            {connected ? 'CONNECTED' : 'DISCONNECTED'}
          </div>
          
          {/* Simulation Status */}
          <div style={{
            padding: '8px 16px',
            background: running ? 'var(--hot)' : 'var(--bg-surface)',
            color: running ? '#000' : 'var(--text)',
            borderRadius: '4px',
            fontSize: '12px',
            fontFamily: 'Share Tech Mono',
            fontWeight: 700
          }}>
            {running ? '● LIVE' : '○ STOPPED'}
          </div>
          
          {/* Control Buttons */}
          <button
            onClick={running ? stopSimulation : startSimulation}
            disabled={!connected}
            style={{
              padding: '8px 20px',
              background: running ? '#ef4444' : '#22c55e',
              color: '#fff',
              border: 'none',
              borderRadius: '4px',
              fontSize: '14px',
              fontFamily: 'Barlow Condensed',
              fontWeight: 700,
              cursor: connected ? 'pointer' : 'not-allowed',
              opacity: connected ? 1 : 0.5
            }}
          >
            {running ? 'STOP' : 'START'}
          </button>
        </div>
      </header>

      {/* Alarm Banner */}
      {alarms.length > 0 && (
        <div style={{
          background: alarms.some(a => a.severity === 'critical') ? '#7f1d1d' : '#7c2d12',
          padding: '12px 24px',
          borderBottom: '1px solid #ef4444',
          animation: 'flash 1s infinite'
        }}>
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            color: '#fef2f2',
            fontFamily: 'Share Tech Mono',
            fontSize: '14px'
          }}>
            <span style={{ fontSize: '20px' }}>⚠️</span>
            <strong>ALARM:</strong>
            <span>{alarms[alarms.length - 1].message}</span>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main style={{
        display: 'grid',
        gridTemplateColumns: '350px 1fr',
        gap: '20px',
        padding: '20px',
        minHeight: 'calc(100vh - 140px)'
      }}>
        {/* Left Sidebar - Control Panel */}
        <aside>
          <ControlPanel />
        </aside>

        {/* Main Dashboard Area */}
        <section style={{
          display: 'flex',
          flexDirection: 'column',
          gap: '20px'
        }}>
          {/* KPI Cards */}
          <KPICards />

          {/* Placeholder for Flowsheet/3D View */}
          <div style={{
            flex: 1,
            background: 'var(--bg-panel)',
            borderRadius: '4px',
            border: '1px solid var(--border)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            minHeight: '400px'
          }}>
            <div style={{ textAlign: 'center' }}>
              <h2 style={{
                fontSize: '20px',
                fontFamily: 'Barlow Condensed',
                color: 'var(--muted)',
                marginBottom: '8px'
              }}>
                Plant Visualization
              </h2>
              <p style={{
                fontSize: '14px',
                color: 'var(--muted)'
              }}>
                {selectedUnit 
                  ? `Selected Unit: ${selectedUnit.toUpperCase()}`
                  : 'Select a unit to view details'}
              </p>
              <div style={{
                marginTop: '20px',
                padding: '20px',
                background: 'var(--bg-surface)',
                borderRadius: '4px',
                border: '1px dashed var(--border)'
              }}>
                <p style={{ fontSize: '12px', color: 'var(--muted)', fontFamily: 'Share Tech Mono' }}>
                  [3D Plant View - Three.js Canvas]
                </p>
                <p style={{ fontSize: '12px', color: 'var(--muted)', fontFamily: 'Share Tech Mono', marginTop: '8px' }}>
                  [Animated P&ID Flowsheet - SVG]
                </p>
                <p style={{ fontSize: '12px', color: 'var(--muted)', fontFamily: 'Share Tech Mono', marginTop: '8px' }}>
                  [Yield Charts - Recharts]
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer / Playback Controls */}
      <footer style={{
        background: 'var(--bg-panel)',
        borderTop: '1px solid var(--border)',
        padding: '12px 24px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <div style={{
          display: 'flex',
          gap: '12px',
          fontFamily: 'Share Tech Mono',
          fontSize: '12px',
          color: 'var(--muted)'
        }}>
          <span>Tick: 0</span>
          <span>|</span>
          <span>Speed: 1x</span>
        </div>
        
        <div style={{ display: 'flex', gap: '8px' }}>
          <button style={{
            padding: '6px 12px',
            background: 'var(--bg-surface)',
            border: '1px solid var(--border)',
            color: 'var(--text)',
            borderRadius: '4px',
            fontFamily: 'Share Tech Mono',
            fontSize: '12px',
            cursor: 'pointer'
          }}>
            ⏮ Reset
          </button>
          <button style={{
            padding: '6px 12px',
            background: 'var(--bg-surface)',
            border: '1px solid var(--border)',
            color: 'var(--text)',
            borderRadius: '4px',
            fontFamily: 'Share Tech Mono',
            fontSize: '12px',
            cursor: 'pointer'
          }}>
            ⏪ 0.5x
          </button>
          <button style={{
            padding: '6px 12px',
            background: running ? 'var(--hot)' : 'var(--bg-surface)',
            border: '1px solid var(--border)',
            color: running ? '#000' : 'var(--text)',
            borderRadius: '4px',
            fontFamily: 'Share Tech Mono',
            fontSize: '12px',
            cursor: 'pointer'
          }}>
            ▶ 1x
          </button>
          <button style={{
            padding: '6px 12px',
            background: 'var(--bg-surface)',
            border: '1px solid var(--border)',
            color: 'var(--text)',
            borderRadius: '4px',
            fontFamily: 'Share Tech Mono',
            fontSize: '12px',
            cursor: 'pointer'
          }}>
            ⏩ 2x
          </button>
          <button style={{
            padding: '6px 12px',
            background: 'var(--bg-surface)',
            border: '1px solid var(--border)',
            color: 'var(--text)',
            borderRadius: '4px',
            fontFamily: 'Share Tech Mono',
            fontSize: '12px',
            cursor: 'pointer'
          }}>
            📷 Snapshot
          </button>
        </div>
        
        <div style={{
          fontFamily: 'Share Tech Mono',
          fontSize: '12px',
          color: 'var(--muted)'
        }}>
          v2.0.0
        </div>
      </footer>

      {/* Global Styles */}
      <style>{`
        :root {
          --bg: #0a0c10;
          --bg-surface: #0f1218;
          --bg-panel: #1a2030;
          --border: #2a3548;
          --hot: #f59e0b;
          --cold: #38bdf8;
          --h2: #34d399;
          --danger: #f87171;
          --warning: #fb923c;
          --text: #e2e8f0;
          --muted: #64748b;
        }
        
        * {
          box-sizing: border-box;
          margin: 0;
          padding: 0;
        }
        
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
        
        @keyframes flash {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.7; }
        }
      `}</style>
    </div>
  );
};

export default App;
