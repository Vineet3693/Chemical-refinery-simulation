import React, { useState, useEffect } from 'react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

const TrendChart: React.FC = () => {
  // Generate sample trend data
  const [data, setData] = useState<any[]>([])

  useEffect(() => {
    // Initialize with some historical data points
    const initialData = Array.from({ length: 60 }, (_, i) => ({
      time: i,
      margin: 8.5 + Math.sin(i * 0.1) * 0.5 + Math.random() * 0.3,
      yield_total: 94 + Math.cos(i * 0.08) * 0.3 + Math.random() * 0.2,
      energy: 45 + Math.sin(i * 0.15) * 2 + Math.random() * 0.5,
    }))
    setData(initialData)
  }, [])

  return (
    <div style={{ width: '100%', height: '100%' }}>
      <div style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center',
        marginBottom: '12px',
      }}>
        <h3 style={{
          fontSize: '12px',
          fontWeight: 600,
          color: 'var(--text)',
          fontFamily: 'Barlow, sans-serif',
        }}>
          TREND HISTORY (60 MINUTES)
        </h3>
        
        <div style={{ display: 'flex', gap: '8px' }}>
          <span style={{ fontSize: '10px', color: 'var(--hot)' }}>● Margin</span>
          <span style={{ fontSize: '10px', color: 'var(--h2)' }}>● Yield</span>
          <span style={{ fontSize: '10px', color: 'var(--cold)' }}>● Energy</span>
        </div>
      </div>
      
      <ResponsiveContainer width="100%" height={140}>
        <LineChart data={data} margin={{ top: 5, right: 20, left: 40, bottom: 20 }}>
          <XAxis 
            dataKey="time"
            tick={{ fill: 'var(--muted)', fontSize: 9 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(value) => `${value}m`}
          />
          <YAxis 
            yAxisId="left"
            tick={{ fill: 'var(--muted)', fontSize: 9 }}
            axisLine={{ stroke: 'var(--border)' }}
            domain={['auto', 'auto']}
          />
          <YAxis 
            yAxisId="right"
            orientation="right"
            tick={{ fill: 'var(--muted)', fontSize: 9 }}
            axisLine={false}
            domain={['auto', 'auto']}
          />
          <Tooltip
            contentStyle={{
              background: 'var(--bg-panel)',
              border: '1px solid var(--border)',
              borderRadius: '4px',
              fontSize: '11px',
            }}
            labelFormatter={(value) => `${value} min ago`}
          />
          <Line 
            yAxisId="left"
            type="monotone" 
            dataKey="margin" 
            stroke="#f59e0b" 
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
          <Line 
            yAxisId="left"
            type="monotone" 
            dataKey="yield_total" 
            stroke="#34d399" 
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
          <Line 
            yAxisId="right"
            type="monotone" 
            dataKey="energy" 
            stroke="#38bdf8" 
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export default TrendChart
