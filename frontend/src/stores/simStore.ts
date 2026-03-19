import { create } from 'zustand'
import type { Stream } from '../../types/stream'

interface SimState {
  // Simulation state
  streams: Record<string, Stream>
  unitResults: Record<string, any>
  kpis: {
    totalFeed: number
    totalProducts: number
    grossMargin: number
    netMargin: number
    h2Balance: number
    co2Emissions: number
    energyIntensity: number
    utilization: number
  }
  
  // Control parameters
  feedRate: number
  crudeType: string
  furnaceTemp: number
  refluxRatio: number
  
  // Connection state
  connected: boolean
  liveMode: boolean
  simSpeed: number
  
  // Actions
  setStreams: (streams: Record<string, Stream>) => void
  setUnitResults: (unitId: string, results: any) => void
  setKPIs: (kpis: Partial<typeof SimState.prototype.kpis>) => void
  setFeedRate: (rate: number) => void
  setCrudeType: (type: string) => void
  setFurnaceTemp: (temp: number) => void
  setRefluxRatio: (ratio: number) => void
  toggleLiveMode: () => void
  setSimSpeed: (speed: number) => void
  connectWS: () => void
  disconnectWS: () => void
  runSimulation: () => Promise<void>
}

export const useSimStore = create<SimState>((set, get) => ({
  // Initial state
  streams: {},
  unitResults: {},
  kpis: {
    totalFeed: 0,
    totalProducts: 0,
    grossMargin: 0,
    netMargin: 0,
    h2Balance: 0,
    co2Emissions: 0,
    energyIntensity: 0,
    utilization: 0,
  },
  
  feedRate: 100.0,
  crudeType: 'arab_light',
  furnaceTemp: 360.0,
  refluxRatio: 2.5,
  
  connected: false,
  liveMode: false,
  simSpeed: 1,
  
  setStreams: (streams) => set({ streams }),
  
  setUnitResults: (unitId, results) => set((state) => ({
    unitResults: { ...state.unitResults, [unitId]: results }
  })),
  
  setKPIs: (newKpis) => set((state) => ({
    kpis: { ...state.kpis, ...newKpis }
  })),
  
  setFeedRate: (rate) => set({ feedRate: rate }),
  
  setCrudeType: (type) => set({ crudeType: type }),
  
  setFurnaceTemp: (temp) => set({ furnaceTemp: temp }),
  
  setRefluxRatio: (ratio) => set({ refluxRatio: ratio }),
  
  toggleLiveMode: () => set((state) => ({ liveMode: !state.liveMode })),
  
  setSimSpeed: (speed) => set({ simSpeed: speed }),
  
  connectWS: () => {
    // WebSocket connection logic
    const wsUrl = `ws://${window.location.hostname}:8000/ws/live`
    const ws = new WebSocket(wsUrl)
    
    ws.onopen = () => {
      console.log('WebSocket connected')
      set({ connected: true })
    }
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      if (data.type === 'stream_update') {
        set((state) => ({
          streams: { ...state.streams, [data.stream.id]: data.stream }
        }))
      } else if (data.type === 'kpi_update') {
        set((state) => ({
          kpis: { ...state.kpis, ...data.kpis }
        }))
      } else if (data.type === 'unit_result') {
        set((state) => ({
          unitResults: { ...state.unitResults, [data.unitId]: data.results }
        }))
      }
    }
    
    ws.onclose = () => {
      console.log('WebSocket disconnected')
      set({ connected: false })
    }
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
  },
  
  disconnectWS: () => {
    // Close WebSocket connection
  },
  
  runSimulation: async () => {
    try {
      const response = await fetch('/api/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          feed_rate: get().feedRate,
          crude_type: get().crudeType,
          furnace_temp: get().furnaceTemp,
          reflux_ratio: get().refluxRatio,
        }),
      })
      
      if (response.ok) {
        const result = await response.json()
        set({ 
          streams: result.streams || {},
          kpis: { ...get().kpis, ...result.kpis },
          unitResults: result.unitResults || {}
        })
      }
    } catch (error) {
      console.error('Simulation failed:', error)
    }
  },
}))
