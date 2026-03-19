/** Zustand store for simulation state management */
import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';

export interface StreamData {
  id: string;
  name: string;
  fromUnit: string;
  toUnit: string;
  massFlow: number;
  temperature: number;
  pressure: number;
  apiGravity: number;
  sulfurWt: number;
  composition: {
    gasWt: number;
    lpgWt: number;
    ltNaphthaWt: number;
    hvNaphthaWt: number;
    keroWt: number;
    dieselWt: number;
    vgoWt: number;
    residueWt: number;
  };
}

export interface UnitState {
  id: string;
  name: string;
  type: string;
  enabled: boolean;
  parameters: Record<string, number>;
  kpis: Record<string, number>;
  alarms: Alarm[];
}

export interface Alarm {
  id: string;
  unitId: string;
  severity: 'warning' | 'critical';
  message: string;
  timestamp: string;
  variable: string;
  value: number;
  limit: number;
}

export interface SimulationState {
  running: boolean;
  crude: {
    name: string;
    apiGravity: number;
    sulfurWt: number;
    flowRate: number;
  } | null;
  units: Record<string, UnitState>;
  streams: Record<string, StreamData>;
  kpis: {
    totalFeed: number;
    totalProducts: number;
    yieldEfficiency: number;
    grossMargin: number;
    netMargin: number;
    co2Emissions: number;
  };
  products: Record<string, number>;
  alarms: Alarm[];
  selectedUnit: string | null;
  viewMode: 'dashboard' | '3d' | 'detail';
  simulationSpeed: number;
  tickCount: number;
}

interface SimulationActions {
  setRunning: (running: boolean) => void;
  setCrude: (crude: { name: string; apiGravity: number; sulfurWt: number; flowRate: number }) => void;
  updateUnit: (unitId: string, updates: Partial<UnitState>) => void;
  updateStream: (streamId: string, updates: Partial<StreamData>) => void;
  addAlarm: (alarm: Alarm) => void;
  clearAlarms: () => void;
  setSelectedUnit: (unitId: string | null) => void;
  setViewMode: (mode: 'dashboard' | '3d' | 'detail') => void;
  setSimulationSpeed: (speed: number) => void;
  resetSimulation: () => void;
  tick: () => void;
}

export type SimStore = SimulationState & SimulationActions;

const initialUnits: Record<string, UnitState> = {
  desalter: { id: 'desalter', name: 'Desalter', type: 'pretreatment', enabled: true, parameters: { temperature: 120, pressure: 25, washWaterRatio: 0.05 }, kpis: {}, alarms: [] },
  preheat: { id: 'preheat', name: 'Preheat Train', type: 'heat_exchange', enabled: true, parameters: { furnaceTemp: 365, foulingFactor: 0.0 }, kpis: {}, alarms: [] },
  cdu: { id: 'cdu', name: 'CDU', type: 'separation', enabled: true, parameters: { topTemp: 120, bottomTemp: 365, pressure: 2.1, refluxRatio: 2.5 }, kpis: {}, alarms: [] },
  vdu: { id: 'vdu', name: 'VDU', type: 'separation', enabled: true, parameters: { temperature: 380, pressure: 0.04 }, kpis: {}, alarms: [] },
  fcc: { id: 'fcc', name: 'FCC', type: 'conversion', enabled: true, parameters: { riserTemp: 520, regenTemp: 705, catalystRate: 500 }, kpis: {}, alarms: [] },
  coker: { id: 'coker', name: 'Coker', type: 'conversion', enabled: false, parameters: { furnaceTemp: 500, drumPressure: 2.5 }, kpis: {}, alarms: [] },
  reformer: { id: 'reformer', name: 'Reformer', type: 'upgrading', enabled: true, parameters: { severity: 85, pressure: 15, h2hc: 3.0 }, kpis: {}, alarms: [] },
  isom: { id: 'isom', name: 'Isomerization', type: 'upgrading', enabled: true, parameters: { temperature: 150, pressure: 30 }, kpis: {}, alarms: [] },
  nht: { id: 'nht', name: 'NHT', type: 'hydrotreating', enabled: true, parameters: { temperature: 320, pressure: 35, lshv: 2.0 }, kpis: {}, alarms: [] },
  dht: { id: 'dht', name: 'DHT', type: 'hydrotreating', enabled: true, parameters: { temperature: 360, pressure: 50, lshv: 1.5 }, kpis: {}, alarms: [] },
};

export const useSimStore = create<SimStore>()(
  subscribeWithSelector((set, get) => ({
    // State
    running: false,
    crude: null,
    units: initialUnits,
    streams: {},
    kpis: {
      totalFeed: 0,
      totalProducts: 0,
      yieldEfficiency: 0,
      grossMargin: 0,
      netMargin: 0,
      co2Emissions: 0,
    },
    products: {},
    alarms: [],
    selectedUnit: null,
    viewMode: 'dashboard',
    simulationSpeed: 1,
    tickCount: 0,

    // Actions
    setRunning: (running) => set({ running }),
    
    setCrude: (crude) => set({ crude }),
    
    updateUnit: (unitId, updates) => set((state) => ({
      units: {
        ...state.units,
        [unitId]: { ...state.units[unitId], ...updates },
      },
    })),
    
    updateStream: (streamId, updates) => set((state) => ({
      streams: {
        ...state.streams,
        [streamId]: { ...state.streams[streamId], ...updates },
      },
    })),
    
    addAlarm: (alarm) => set((state) => ({
      alarms: [...state.alarms, alarm],
    })),
    
    clearAlarms: () => set({ alarms: [] }),
    
    setSelectedUnit: (unitId) => set({ selectedUnit: unitId }),
    
    setViewMode: (mode) => set({ viewMode: mode }),
    
    setSimulationSpeed: (speed) => set({ simulationSpeed: speed }),
    
    resetSimulation: () => set({
      running: false,
      streams: {},
      kpis: initialKpis,
      products: {},
      alarms: [],
      tickCount: 0,
    }),
    
    tick: () => set((state) => ({
      tickCount: state.tickCount + 1,
    })),
  }))
);

const initialKpis = {
  totalFeed: 0,
  totalProducts: 0,
  yieldEfficiency: 0,
  grossMargin: 0,
  netMargin: 0,
  co2Emissions: 0,
};
