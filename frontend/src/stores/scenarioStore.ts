import { create } from 'zustand'

interface Scenario {
  id: string
  name: string
  description: string
  createdAt: number
  parameters: {
    feedRate: number
    crudeType: string
    furnaceTemp: number
    refluxRatio: number
    [key: string]: any
  }
  results: {
    kpis: any
    yields: any
  }
}

interface ScenarioState {
  savedScenarios: Scenario[]
  currentScenario: Scenario | null
  
  saveScenario: (name: string, description: string, parameters: any, results: any) => void
  loadScenario: (scenarioId: string) => void
  deleteScenario: (scenarioId: string) => void
  setCurrentScenario: (scenario: Scenario | null) => void
}

export const useScenarioStore = create<ScenarioState>((set, get) => ({
  savedScenarios: [],
  currentScenario: null,
  
  saveScenario: (name, description, parameters, results) => {
    const scenario: Scenario = {
      id: `scenario_${Date.now()}`,
      name,
      description,
      createdAt: Date.now(),
      parameters,
      results,
    }
    
    set((state) => ({
      savedScenarios: [...state.savedScenarios, scenario],
      currentScenario: scenario,
    }))
    
    // Persist to localStorage
    try {
      const scenarios = get().savedScenarios
      localStorage.setItem('chemrag_scenarios', JSON.stringify(scenarios))
    } catch (e) {
      console.warn('Failed to save scenarios to localStorage')
    }
  },
  
  loadScenario: (scenarioId) => {
    const scenario = get().savedScenarios.find((s) => s.id === scenarioId)
    if (scenario) {
      set({ currentScenario: scenario })
    }
  },
  
  deleteScenario: (scenarioId) => {
    set((state) => ({
      savedScenarios: state.savedScenarios.filter((s) => s.id !== scenarioId),
      currentScenario: state.currentScenario?.id === scenarioId ? null : state.currentScenario,
    }))
    
    // Update localStorage
    try {
      const scenarios = get().savedScenarios
      localStorage.setItem('chemrag_scenarios', JSON.stringify(scenarios))
    } catch (e) {
      console.warn('Failed to update localStorage')
    }
  },
  
  setCurrentScenario: (scenario) => set({ currentScenario: scenario }),
}))
