/** Control Panel Component - Sliders and controls for simulation */
import React, { useState } from 'react';
import { useSimStore } from '../../stores/simStore';

interface SliderProps {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  unit: string;
  onChange: (value: number) => void;
  color?: string;
}

const Slider: React.FC<SliderProps> = ({
  label,
  value,
  min,
  max,
  step = 1,
  unit,
  onChange,
  color = '#38bdf8'
}) => {
  return (
    <div style={{ marginBottom: '12px' }}>
      <div style={{ 
        display: 'flex', 
        justifyContent: 'space-between',
        marginBottom: '4px'
      }}>
        <span style={{ 
          fontSize: '12px', 
          color: 'var(--text)',
          fontFamily: 'Barlow'
        }}>
          {label}
        </span>
        <span style={{ 
          fontSize: '12px', 
          color: color,
          fontFamily: 'Share Tech Mono'
        }}>
          {value.toFixed(1)} {unit}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        style={{
          width: '100%',
          accentColor: color,
          cursor: 'pointer'
        }}
      />
    </div>
  );
};

export const ControlPanel: React.FC = () => {
  const { units, updateUnit, crude, setCrude } = useSimStore();
  const [selectedCrude, setSelectedCrude] = useState('Arab Light');
  
  const crudes = [
    { name: 'Arab Light', api: 33.0, sulfur: 1.9 },
    { name: 'Arab Heavy', api: 27.5, sulfur: 2.8 },
    { name: 'Bombay High', api: 38.5, sulfur: 0.2 },
    { name: 'Ravva', api: 42.0, sulfur: 0.1 },
    { name: 'Mangala', api: 26.5, sulfur: 0.4 },
    { name: 'Urals', api: 31.0, sulfur: 1.3 },
    { name: 'ESPO', api: 35.0, sulfur: 0.5 },
    { name: 'Bonny Light', api: 33.5, sulfur: 0.2 },
    { name: 'Basra Light', api: 30.5, sulfur: 2.4 },
    { name: 'Maya', api: 22.0, sulfur: 3.5 },
  ];

  const handleCrudeChange = (crudeName: string) => {
    const crudeData = crudes.find(c => c.name === crudeName);
    if (crudeData) {
      setSelectedCrude(crudeName);
      setCrude({
        name: crudeData.name,
        apiGravity: crudeData.api,
        sulfurWt: crudeData.sulfur,
        flowRate: 1000.0
      });
    }
  };

  const cdu = units.cdu;
  const fcc = units.fcc;
  const reformer = units.reformer;

  return (
    <div style={{
      background: 'var(--bg-panel)',
      padding: '20px',
      borderRadius: '4px',
      border: '1px solid var(--border)'
    }}>
      <h3 style={{
        fontSize: '16px',
        fontFamily: 'Barlow Condensed',
        fontWeight: 900,
        color: 'var(--text)',
        marginBottom: '16px',
        borderBottom: '2px solid var(--hot)',
        paddingBottom: '8px'
      }}>
        CONTROL PANEL
      </h3>

      {/* Crude Selection */}
      <div style={{ marginBottom: '20px' }}>
        <label style={{
          fontSize: '12px',
          color: 'var(--muted)',
          fontFamily: 'Barlow',
          textTransform: 'uppercase',
          display: 'block',
          marginBottom: '8px'
        }}>
          Crude Oil
        </label>
        <select
          value={selectedCrude}
          onChange={(e) => handleCrudeChange(e.target.value)}
          style={{
            width: '100%',
            padding: '8px',
            background: 'var(--bg-surface)',
            border: '1px solid var(--border)',
            color: 'var(--text)',
            fontFamily: 'Share Tech Mono',
            fontSize: '12px',
            borderRadius: '4px',
            cursor: 'pointer'
          }}
        >
          {crudes.map(crude => (
            <option key={crude.name} value={crude.name}>
              {crude.name} (API {crude.api}, S {crude.sulfur}%)
            </option>
          ))}
        </select>
      </div>

      {/* CDU Controls */}
      <div style={{ marginBottom: '20px' }}>
        <h4 style={{
          fontSize: '14px',
          fontFamily: 'Barlow Condensed',
          color: 'var(--hot)',
          marginBottom: '12px'
        }}>
          CDU - Atmospheric Distillation
        </h4>
        <Slider
          label="Bottom Temperature"
          value={cdu.parameters.bottomTemp}
          min={340}
          max={380}
          step={1}
          unit="°C"
          color="#f59e0b"
          onChange={(val) => updateUnit('cdu', { 
            parameters: { ...cdu.parameters, bottomTemp: val } 
          })}
        />
        <Slider
          label="Reflux Ratio"
          value={cdu.parameters.refluxRatio}
          min={1.0}
          max={5.0}
          step={0.1}
          unit=""
          color="#f59e0b"
          onChange={(val) => updateUnit('cdu', { 
            parameters: { ...cdu.parameters, refluxRatio: val } 
          })}
        />
      </div>

      {/* FCC Controls */}
      <div style={{ marginBottom: '20px' }}>
        <h4 style={{
          fontSize: '14px',
          fontFamily: 'Barlow Condensed',
          color: '#ef4444',
          marginBottom: '12px'
        }}>
          FCC - Fluid Catalytic Cracker
        </h4>
        <Slider
          label="Riser Temperature"
          value={fcc.parameters.riserTemp}
          min={480}
          max={560}
          step={1}
          unit="°C"
          color="#ef4444"
          onChange={(val) => updateUnit('fcc', { 
            parameters: { ...fcc.parameters, riserTemp: val } 
          })}
        />
        <Slider
          label="Regenerator Temperature"
          value={fcc.parameters.regenTemp}
          min={650}
          max={760}
          step={1}
          unit="°C"
          color="#ef4444"
          onChange={(val) => updateUnit('fcc', { 
            parameters: { ...fcc.parameters, regenTemp: val } 
          })}
        />
      </div>

      {/* Reformer Controls */}
      <div>
        <h4 style={{
          fontSize: '14px',
          fontFamily: 'Barlow Condensed',
          color: '#34d399',
          marginBottom: '12px'
        }}>
          CCR Reformer
        </h4>
        <Slider
          label="Severity"
          value={reformer.parameters.severity}
          min={60}
          max={100}
          step={1}
          unit=""
          color="#34d399"
          onChange={(val) => updateUnit('reformer', { 
            parameters: { ...reformer.parameters, severity: val } 
          })}
        />
        <Slider
          label="Pressure"
          value={reformer.parameters.pressure}
          min={5}
          max={30}
          step={1}
          unit="bar"
          color="#34d399"
          onChange={(val) => updateUnit('reformer', { 
            parameters: { ...reformer.parameters, pressure: val } 
          })}
        />
      </div>
    </div>
  );
};

export default ControlPanel;
