import React from 'react'
import { useSimStore } from '../stores/simStore'

const UnitDetail: React.FC = () => {
  const { unitResults } = useSimStore()
  
  return (
    <div style={{ padding: '20px' }}>
      <h1 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '20px' }}>
        UNIT DETAIL VIEW
      </h1>
      <p style={{ color: 'var(--muted)' }}>
        Detailed unit cross-section and operating parameters will be displayed here.
      </p>
    </div>
  )
}

export default UnitDetail
