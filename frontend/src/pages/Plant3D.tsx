import React from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls, PerspectiveCamera, Environment } from '@react-three/drei'
import Scene3D from '../viz3d/Scene3D'

const Plant3D: React.FC = () => {
  return (
    <div style={{ width: '100vw', height: '100vh', background: '#0a0c10' }}>
      <Canvas>
        <PerspectiveCamera makeDefault position={[50, 30, 50]} fov={60} />
        <OrbitControls 
          enableDamping 
          dampingFactor={0.05}
          maxPolarAngle={Math.PI / 2}
          minDistance={20}
          maxDistance={200}
        />
        <Environment preset="city" />
        <ambientLight intensity={0.4} />
        <directionalLight position={[50, 50, 25]} intensity={1} castShadow />
        <Scene3D />
      </Canvas>
      
      {/* Overlay UI */}
      <div style={{
        position: 'absolute',
        top: '20px',
        left: '20px',
        color: '#e2e8f0',
        fontFamily: 'Barlow Condensed, sans-serif',
      }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700 }}>3D PLANT VIEW</h1>
        <p style={{ fontSize: '12px', color: '#64748b' }}>
          Click units to inspect • Right-click for context menu • Scroll to zoom
        </p>
      </div>
    </div>
  )
}

export default Plant3D
