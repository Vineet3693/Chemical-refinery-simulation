import React, { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import Plant3D from './pages/Plant3D'
import UnitDetail from './pages/UnitDetail'
import Optimizer from './pages/Optimizer'
import CrudeManager from './pages/CrudeManager'
import LearningCenter from './pages/LearningCenter'
import { useSimStore } from './stores/simStore'
import { useUIStore } from './stores/uiStore'

function App() {
  const { connected, connectWS } = useSimStore()
  const { setCurrentView } = useUIStore()

  useEffect(() => {
    connectWS()
    return () => {
      // Cleanup WebSocket on unmount
    }
  }, [connectWS])

  return (
    <Router>
      <div className="app" style={{ 
        width: '100vw', 
        height: '100vh', 
        background: 'var(--bg)',
        color: 'var(--text)',
        overflow: 'hidden'
      }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/plant-3d" element={<Plant3D />} />
          <Route path="/unit/:unitId" element={<UnitDetail />} />
          <Route path="/optimizer" element={<Optimizer />} />
          <Route path="/crudes" element={<CrudeManager />} />
          <Route path="/learning" element={<LearningCenter />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </Router>
  )
}

export default App
