import React from 'react'
import { useAlarmStore } from '../stores/alarmStore'

const AlarmConsole: React.FC = () => {
  const { activeAlarms, acknowledgeAlarm, clearAlarm } = useAlarmStore()

  // Sample alarms for demo
  const sampleAlarms = [
    {
      id: '1',
      unitId: 'furnace',
      severity: 'warning' as const,
      message: 'Furnace outlet temp approaching limit',
      timestamp: Date.now() - 120000,
      acknowledged: false,
    },
    {
      id: '2',
      unitId: 'cdu',
      severity: 'alarm' as const,
      message: 'Column pressure high',
      timestamp: Date.now() - 300000,
      acknowledged: true,
    },
  ]

  const alarms = activeAlarms.length > 0 ? activeAlarms : sampleAlarms

  const getSeverityColor = (severity: string) => {
    return severity === 'alarm' ? 'var(--danger)' : 'var(--warning)'
  }

  const formatTime = (timestamp: number) => {
    const date = new Date(timestamp)
    return date.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })
  }

  return (
    <div style={{ 
      display: 'flex', 
      flexDirection: 'column', 
      height: '100%',
      overflow: 'hidden',
    }}>
      <div style={{
        padding: '12px',
        borderBottom: '1px solid var(--border)',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <h3 style={{
          fontSize: '12px',
          fontWeight: 600,
          color: 'var(--text)',
          fontFamily: 'Barlow, sans-serif',
        }}>
          ALARM CONSOLE
          {alarms.length > 0 && (
            <span style={{
              marginLeft: '8px',
              padding: '2px 8px',
              background: 'var(--danger)',
              color: '#000',
              borderRadius: '10px',
              fontSize: '10px',
              fontWeight: 700,
            }}>
              {alarms.length}
            </span>
          )}
        </h3>
        
        <button
          onClick={() => {}}
          style={{
            padding: '4px 12px',
            background: 'transparent',
            border: '1px solid var(--border)',
            color: 'var(--muted)',
            borderRadius: '4px',
            fontSize: '10px',
            cursor: 'pointer',
          }}
        >
          ACK ALL
        </button>
      </div>

      <div style={{
        flex: 1,
        overflow: 'auto',
        padding: '8px',
      }}>
        {alarms.length === 0 ? (
          <div style={{
            textAlign: 'center',
            padding: '40px 20px',
            color: 'var(--muted)',
          }}>
            <div style={{ fontSize: '24px', marginBottom: '8px' }}>✓</div>
            <div style={{ fontSize: '12px' }}>No Active Alarms</div>
            <div style={{ fontSize: '10px', marginTop: '4px' }}>All systems normal</div>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {alarms.map((alarm) => (
              <div
                key={alarm.id}
                style={{
                  padding: '10px',
                  background: alarm.severity === 'alarm' 
                    ? 'rgba(248, 113, 113, 0.1)' 
                    : 'rgba(251, 146, 60, 0.1)',
                  border: `1px solid ${getSeverityColor(alarm.severity)}`,
                  borderLeft: `4px solid ${getSeverityColor(alarm.severity)}`,
                  borderRadius: '4px',
                  animation: alarm.acknowledged ? 'none' : 'pulse 2s infinite',
                }}
              >
                <div style={{ 
                  display: 'flex', 
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  marginBottom: '6px',
                }}>
                  <span style={{
                    fontSize: '10px',
                    fontWeight: 700,
                    color: getSeverityColor(alarm.severity),
                    textTransform: 'uppercase',
                  }}>
                    {alarm.severity}
                  </span>
                  <span style={{
                    fontSize: '9px',
                    color: 'var(--muted)',
                    fontFamily: 'Share Tech Mono, monospace',
                  }}>
                    {formatTime(alarm.timestamp)}
                  </span>
                </div>
                
                <div style={{
                  fontSize: '11px',
                  color: 'var(--text)',
                  marginBottom: '8px',
                  lineHeight: 1.4,
                }}>
                  {alarm.message}
                </div>
                
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}>
                  <span style={{
                    fontSize: '9px',
                    color: 'var(--muted)',
                    fontFamily: 'Share Tech Mono, monospace',
                    textTransform: 'uppercase',
                  }}>
                    {alarm.unitId.toUpperCase()}
                  </span>
                  
                  <div style={{ display: 'flex', gap: '4px' }}>
                    {!alarm.acknowledged && (
                      <button
                        onClick={() => acknowledgeAlarm(alarm.id)}
                        style={{
                          padding: '3px 8px',
                          background: 'transparent',
                          border: '1px solid var(--border)',
                          color: 'var(--text)',
                          borderRadius: '3px',
                          fontSize: '9px',
                          cursor: 'pointer',
                        }}
                      >
                        ACK
                      </button>
                    )}
                    <button
                      onClick={() => clearAlarm(alarm.id)}
                      style={{
                        padding: '3px 8px',
                        background: 'transparent',
                        border: '1px solid var(--border)',
                        color: 'var(--muted)',
                        borderRadius: '3px',
                        fontSize: '9px',
                        cursor: 'pointer',
                      }}
                    >
                      ✕
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default AlarmConsole
