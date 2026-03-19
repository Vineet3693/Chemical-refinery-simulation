import { create } from 'zustand'

interface UIState {
  currentView: 'dashboard' | '3d' | 'unit' | 'optimizer' | 'crudes' | 'learning'
  selectedUnit: string | null
  sidebarOpen: boolean
  darkMode: boolean
  
  setCurrentView: (view: UIState['currentView']) => void
  setSelectedUnit: (unitId: string | null) => void
  toggleSidebar: () => void
  toggleDarkMode: () => void
}

export const useUIStore = create<UIState>((set) => ({
  currentView: 'dashboard',
  selectedUnit: null,
  sidebarOpen: true,
  darkMode: true,
  
  setCurrentView: (view) => set({ currentView: view }),
  setSelectedUnit: (unitId) => set({ selectedUnit: unitId }),
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  toggleDarkMode: () => set((state) => ({ darkMode: !state.darkMode })),
}))
