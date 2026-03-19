import { create } from 'zustand'

interface Alarm {
  id: string
  unitId: string
  severity: 'warning' | 'alarm'
  message: string
  timestamp: number
  acknowledged: boolean
}

interface AlarmState {
  activeAlarms: Alarm[]
  alarmHistory: Alarm[]
  
  addAlarm: (alarm: Omit<Alarm, 'id' | 'timestamp'>) => void
  acknowledgeAlarm: (alarmId: string) => void
  clearAlarm: (alarmId: string) => void
  clearAllAlarms: () => void
}

export const useAlarmStore = create<AlarmState>((set, get) => ({
  activeAlarms: [],
  alarmHistory: [],
  
  addAlarm: (alarmData) => {
    const alarm: Alarm = {
      ...alarmData,
      id: `alarm_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: Date.now(),
    }
    
    set((state) => ({
      activeAlarms: [...state.activeAlarms, alarm],
      alarmHistory: [alarm, ...state.alarmHistory].slice(0, 100),
    }))
  },
  
  acknowledgeAlarm: (alarmId) => {
    set((state) => ({
      activeAlarms: state.activeAlarms.map((a) =>
        a.id === alarmId ? { ...a, acknowledged: true } : a
      ),
    }))
  },
  
  clearAlarm: (alarmId) => {
    set((state) => ({
      activeAlarms: state.activeAlarms.filter((a) => a.id !== alarmId),
    }))
  },
  
  clearAllAlarms: () => {
    set({ activeAlarms: [] })
  },
}))
