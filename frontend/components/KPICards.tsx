/** KPI Cards Component - Display key performance indicators */
import React from 'react';
import { useSimStore } from '../../stores/simStore';

interface KPICardProps {
  title: string;
  value: number;
  unit: string;
  color?: string;
  trend?: 'up' | 'down' | 'neutral';
}

const KPICard: React.FC<KPICardProps> = ({ 
  title, 
  value, 
  unit, 
  color = '#38bdf8',
  trend = 'neutral' 
}) => {
  const trendColor = trend === 'up' ? '#22c55e' : trend === 'down' ? '#ef4444' : '#64748b';
  const trendArrow = trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→';
  
  return (
    <div className="kpi-card" style={{ 
      background: 'var(--bg-panel)',
      borderLeft: `3px solid ${color}`,
      padding: '16px',
      borderRadius: '4px',
      position: 'relative'
    }}>
      <div style={{ 
        fontSize: '10px', 
        color: 'var(--muted)', 
        fontFamily: 'Share Tech Mono',
        textTransform: 'uppercase',
        marginBottom: '8px'
      }}>
        {title}
      </div>
      <div style={{ 
        fontSize: '28px', 
        fontFamily: 'Barlow Condensed', 
        fontWeight: 900,
        color: 'var(--text)'
      }}>
        {value.toFixed(2)}
        <span style={{ 
          fontSize: '14px', 
          color: 'var(--muted)', 
          marginLeft: '4px',
          fontFamily: 'Share Tech Mono'
        }}>
          {unit}
        </span>
      </div>
      <div style={{
        position: 'absolute',
        top: '16px',
        right: '16px',
        color: trendColor,
        fontSize: '16px',
        fontFamily: 'Share Tech Mono'
      }}>
        {trendArrow}
      </div>
    </div>
  );
};

export const KPICards: React.FC = () => {
  const kpis = useSimStore((state) => state.kpis);
  const products = useSimStore((state) => state.products);
  
  return (
    <div className="kpi-grid" style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
      gap: '16px',
      padding: '16px'
    }}>
      <KPICard 
        title="Total Feed" 
        value={kpis.totalFeed} 
        unit="t/h" 
        color="#f59e0b"
      />
      <KPICard 
        title="Total Products" 
        value={kpis.totalProducts} 
        unit="t/h" 
        color="#22c55e"
      />
      <KPICard 
        title="Yield Efficiency" 
        value={kpis.yieldEfficiency} 
        unit="%" 
        color="#38bdf8"
        trend={kpis.yieldEfficiency > 85 ? 'up' : 'neutral'}
      />
      <KPICard 
        title="Gross Margin" 
        value={kpis.grossMargin} 
        unit="$/bbl" 
        color="#a855f7"
        trend={kpis.grossMargin > 0 ? 'up' : 'down'}
      />
      <KPICard 
        title="Net Margin" 
        value={kpis.netMargin} 
        unit="$/bbl" 
        color="#ec4899"
        trend={kpis.netMargin > 0 ? 'up' : 'down'}
      />
      <KPICard 
        title="CO₂ Emissions" 
        value={kpis.co2Emissions} 
        unit="kg/bbl" 
        color="#64748b"
      />
      <KPICard 
        title="Gasoline Yield" 
        value={products.gasoline || 0} 
        unit="t/h" 
        color="#f59e0b"
      />
      <KPICard 
        title="Diesel Yield" 
        value={products.diesel || 0} 
        unit="t/h" 
        color="#38bdf8"
      />
    </div>
  );
};

export default KPICards;
