import React from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const YieldChart: React.FC = () => {
  // Sample data - will be replaced with actual simulation results
  const data = [
    { name: 'LPG', yield: 3.2, color: '#f59e0b' },
    { name: 'Naphtha', yield: 18.5, color: '#38bdf8' },
    { name: 'Jet Fuel', yield: 14.2, color: '#34d399' },
    { name: 'Diesel', yield: 28.6, color: '#fb923c' },
    { name: 'VGO', yield: 22.1, color: '#a855f7' },
    { name: 'Residue', yield: 13.4, color: '#64748b' },
  ]

  return (
    <div style={{ width: '100%', height: '100%' }}>
      <h3 style={{
        fontSize: '12px',
        fontWeight: 600,
        color: 'var(--text)',
        marginBottom: '12px',
        fontFamily: 'Barlow, sans-serif',
      }}>
        PRODUCT YIELDS (wt%)
      </h3>
      
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} layout="vertical" margin={{ top: 5, right: 30, left: 60, bottom: 5 }}>
          <XAxis 
            type="number" 
            domain={[0, 35]}
            tick={{ fill: 'var(--muted)', fontSize: 10 }}
            axisLine={{ stroke: 'var(--border)' }}
          />
          <YAxis 
            type="category" 
            dataKey="name"
            tick={{ fill: 'var(--text)', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            width={60}
          />
          <Tooltip
            contentStyle={{
              background: 'var(--bg-panel)',
              border: '1px solid var(--border)',
              borderRadius: '4px',
              fontSize: '12px',
            }}
            labelStyle={{ color: 'var(--text)', fontWeight: 600 }}
            itemStyle={{ color: 'var(--text)' }}
          />
          <Bar dataKey="yield" radius={[0, 4, 4, 0]} barSize={20}>
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      
      {/* Summary stats */}
      <div style={{
        marginTop: '12px',
        padding: '8px',
        background: 'var(--bg-surface)',
        borderRadius: '4px',
        display: 'flex',
        justifyContent: 'space-between',
      }}>
        <div>
          <div style={{ fontSize: '9px', color: 'var(--muted)' }}>TOTAL LIQUIDS</div>
          <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--h2)' }}>94.5%</div>
        </div>
        <div>
          <div style={{ fontSize: '9px', color: 'var(--muted)' }}>GAS LOSS</div>
          <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--muted)' }}>5.5%</div>
        </div>
        <div>
          <div style={{ fontSize: '9px', color: 'var(--muted)' }}>LIGHT PRODUC TS</div>
          <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--hot)' }}>65.5%</div>
        </div>
      </div>
    </div>
  )
}

export default YieldChart
