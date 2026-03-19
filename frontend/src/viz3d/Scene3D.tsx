import React, { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'

const Scene3D: React.FC = () => {
  const groupRef = useRef<THREE.Group>(null)
  
  // Rotate the entire plant slowly
  useFrame((state, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.02
    }
  })
  
  return (
    <group ref={groupRef}>
      {/* Ground plane */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -5, 0]}>
        <planeGeometry args={[200, 200]} />
        <meshStandardMaterial color="#1a2030" roughness={0.8} />
      </mesh>
      
      {/* CDU Column */}
      <UnitColumn 
        position={[-10, 10, 0]} 
        height={40} 
        radius={3} 
        color="#f59e0b"
        name="CDU"
      />
      
      {/* VDU Column */}
      <UnitColumn 
        position={[10, 8, 0]} 
        height={35} 
        radius={2.5} 
        color="#fb923c"
        name="VDU"
      />
      
      {/* FCC Riser & Regenerator */}
      <FCCUnit position={[-10, 5, -15]} />
      
      {/* Hydrocracker */}
      <HydrocrackerUnit position={[10, 5, -15]} />
      
      {/* Reformer Reactors */}
      <ReformerUnit position={[0, 3, -15]} />
      
      {/* Storage Tanks */}
      <StorageTanks position={[-20, 0, 15]} />
      
      {/* Flare Stack */}
      <FlareStack position={[25, 0, 20]} />
      
      {/* Pipes connecting units */}
      <PipeSystem />
    </group>
  )
}

// CDU/VDU Column
const UnitColumn: React.FC<{
  position: [number, number, number]
  height: number
  radius: number
  color: string
  name: string
}> = ({ position, height, radius, color, name }) => {
  return (
    <group position={position}>
      {/* Main column */}
      <mesh castShadow receiveShadow>
        <cylinderGeometry args={[radius, radius, height, 16]} />
        <meshStandardMaterial color={color} metalness={0.6} roughness={0.4} />
      </mesh>
      
      {/* Column rings */}
      {Array.from({ length: Math.floor(height / 5) }).map((_, i) => (
        <mesh key={i} position={[0, -height/2 + 5 + i * 5, 0]}>
          <torusGeometry args={[radius + 0.2, 0.15, 8, 16]} />
          <meshStandardMaterial color="#64748b" metalness={0.8} />
        </mesh>
      ))}
      
      {/* Label */}
      <HtmlLabel position={[0, height/2 + 2, 0]} text={name} />
    </group>
  )
}

// FCC Unit
const FCCUnit: React.FC<{ position: [number, number, number] }> = ({ position }) => {
  return (
    <group position={position}>
      {/* Riser */}
      <mesh position={[0, 10, 0]} castShadow>
        <cylinderGeometry args={[1, 1, 20, 8]} />
        <meshStandardMaterial color="#ef4444" metalness={0.7} />
      </mesh>
      
      {/* Reactor vessel */}
      <mesh position={[0, 18, 0]} castShadow>
        <sphereGeometry args={[4, 16, 16]} />
        <meshStandardMaterial color="#f97316" metalness={0.6} />
      </mesh>
      
      {/* Regenerator */}
      <mesh position={[6, 8, 0]} castShadow>
        <cylinderGeometry args={[3, 3, 12, 16]} />
        <meshStandardMaterial color="#dc2626" metalness={0.5} />
      </mesh>
      
      <HtmlLabel position={[0, 22, 0]} text="FCC" />
    </group>
  )
}

// Hydrocracker
const HydrocrackerUnit: React.FC<{ position: [number, number, number] }> = ({ position }) => {
  return (
    <group position={position}>
      {/* Reactor vessels */}
      <mesh position={[-2, 5, 0]} castShadow>
        <cylinderGeometry args={[2, 2, 10, 16]} />
        <meshStandardMaterial color="#3b82f6" metalness={0.7} />
      </mesh>
      <mesh position={[2, 5, 0]} castShadow>
        <cylinderGeometry args={[2, 2, 10, 16]} />
        <meshStandardMaterial color="#2563eb" metalness={0.7} />
      </mesh>
      
      {/* Inter-heater */}
      <mesh position={[0, 5, 2]} castShadow>
        <boxGeometry args={[1, 2, 1]} />
        <meshStandardMaterial color="#f59e0b" emissive="#f59e0b" emissiveIntensity={0.5} />
      </mesh>
      
      <HtmlLabel position={[0, 12, 0]} text="HCU" />
    </group>
  )
}

// Reformer
const ReformerUnit: React.FC<{ position: [number, number, number] }> = ({ position }) => {
  return (
    <group position={position}>
      {Array.from({ length: 4 }).map((_, i) => (
        <mesh key={i} position={[-4.5 + i * 3, 2 + i * 1.5, 0]} castShadow>
          <cylinderGeometry args={[1.5, 1.5, 6, 16]} />
          <meshStandardMaterial 
            color={`hsl(${40 - i * 8}, 80%, 50%)`}
            metalness={0.6}
          />
        </mesh>
      ))}
      
      <HtmlLabel position={[0, 10, 0]} text="REFORMER" />
    </group>
  )
}

// Storage Tanks
const StorageTanks: React.FC<{ position: [number, number, number] }> = ({ position }) => {
  return (
    <group position={position}>
      {Array.from({ length: 6 }).map((_, i) => (
        <mesh key={i} position={[i * 5, 0, 0]} castShadow>
          <cylinderGeometry args={[3, 3, 5, 16]} />
          <meshStandardMaterial color="#475569" metalness={0.5} roughness={0.6} />
        </mesh>
      ))}
    </group>
  )
}

// Flare Stack
const FlareStack: React.FC<{ position: [number, number, number] }> = ({ position }) => {
  return (
    <group position={position}>
      {/* Stack */}
      <mesh position={[0, 20, 0]} castShadow>
        <cylinderGeometry args={[0.5, 1, 40, 8]} />
        <meshStandardMaterial color="#64748b" metalness={0.7} />
      </mesh>
      
      {/* Flare flame */}
      <mesh position={[0, 40, 0]}>
        <coneGeometry args={[2, 6, 8]} />
        <meshBasicMaterial color="#f97316" transparent opacity={0.8} />
        <pointLight color="#f97316" intensity={2} distance={20} />
      </mesh>
    </group>
  )
}

// Pipe System
const PipeSystem: React.FC = () => {
  const pipes = [
    { start: [-10, 10, 3], end: [10, 8, 3], color: '#f59e0b' },
    { start: [-10, 10, -3], end: [-10, 5, -12], color: '#fb923c' },
    { start: [10, 8, -3], end: [10, 5, -12], color: '#ef4444' },
  ]
  
  return (
    <group>
      {pipes.map((pipe, i) => (
        <mesh key={i} position={[(pipe.start[0] + pipe.end[0]) / 2, (pipe.start[1] + pipe.end[1]) / 2, (pipe.start[2] + pipe.end[2]) / 2]}>
          <cylinderGeometry args={[0.3, 0.3, Math.sqrt(
            Math.pow(pipe.end[0] - pipe.start[0], 2) +
            Math.pow(pipe.end[1] - pipe.start[1], 2) +
            Math.pow(pipe.end[2] - pipe.start[2], 2)
          ), 8]} />
          <meshStandardMaterial color={pipe.color} metalness={0.8} />
        </mesh>
      ))}
    </group>
  )
}

// HTML Label for unit names
const HtmlLabel: React.FC<{ position: [number, number, number]; text: string }> = ({ position, text }) => {
  return (
    <mesh position={position}>
      <sprite>
        <spriteMaterial>
          {/* In a real implementation, this would render text to a canvas */}
        </spriteMaterial>
      </sprite>
    </mesh>
  )
}

export default Scene3D
