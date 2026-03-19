/** React Hook for WebSocket connection to simulation backend */
import { useEffect, useRef, useCallback, useState } from 'react';
import { useSimStore } from '../stores/simStore';

export function useSimWS(url: string = 'ws://localhost:8000/ws/live') {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const { 
    setRunning, 
    updateUnit, 
    addAlarm, 
    tick,
    units 
  } = useSimStore();

  const connect = useCallback(() => {
    try {
      wsRef.current = new WebSocket(url);
      
      wsRef.current.onopen = () => {
        console.log('✓ WebSocket connected');
        setConnected(true);
        setError(null);
      };
      
      wsRef.current.onclose = () => {
        console.log('WebSocket disconnected');
        setConnected(false);
      };
      
      wsRef.current.onerror = (event) => {
        console.error('WebSocket error:', event);
        setError('Connection lost');
      };
      
      wsRef.current.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          
          switch (message.type) {
            case 'simulation_started':
              setRunning(true);
              break;
              
            case 'simulation_stopped':
              setRunning(false);
              break;
              
            case 'simulation_tick':
              // Update unit states from simulation
              if (message.units) {
                Object.entries(message.units).forEach(([unitId, data]: [string, any]) => {
                  updateUnit(unitId, { kpis: data });
                });
              }
              
              // Update KPIs
              if (message.kpis) {
                // Could update global KPIs here
              }
              
              // Trigger store tick
              tick();
              break;
              
            case 'unit_updated':
              if (message.status === 'success') {
                updateUnit(message.unit_id, { parameters: message.parameters });
              }
              break;
              
            case 'alarm':
              addAlarm({
                id: `alarm_${Date.now()}`,
                unitId: message.unit_id,
                severity: message.severity,
                message: message.message,
                timestamp: new Date().toISOString(),
                variable: message.variable,
                value: message.value,
                limit: message.limit,
              });
              break;
              
            case 'status':
              setRunning(message.running);
              break;
          }
        } catch (e) {
          console.error('Failed to parse WebSocket message:', e);
        }
      };
    } catch (e) {
      setError('Failed to connect');
      console.error('WebSocket connection error:', e);
    }
  }, [url, setRunning, updateUnit, addAlarm, tick]);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setConnected(false);
  }, []);

  const sendMessage = useCallback((message: object) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket not connected, cannot send message');
    }
  }, []);

  const startSimulation = useCallback(() => {
    sendMessage({ type: 'start_simulation' });
  }, [sendMessage]);

  const stopSimulation = useCallback(() => {
    sendMessage({ type: 'stop_simulation' });
  }, [sendMessage]);

  const updateUnitParams = useCallback((unitId: string, parameters: Record<string, number>) => {
    sendMessage({ 
      type: 'update_unit', 
      unit_id: unitId, 
      parameters 
    });
  }, [sendMessage]);

  const getStatus = useCallback(() => {
    sendMessage({ type: 'get_status' });
  }, [sendMessage]);

  useEffect(() => {
    connect();
    
    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return {
    connected,
    error,
    startSimulation,
    stopSimulation,
    updateUnitParams,
    getStatus,
    sendMessage,
  };
}
