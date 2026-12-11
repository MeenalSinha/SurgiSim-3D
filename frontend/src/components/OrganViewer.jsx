import React, { useRef, useState, useCallback, useMemo, useEffect, Suspense } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, Html } from '@react-three/drei'
import * as THREE from 'three'
import { formatPoint3D, getZoneDisplayRadius } from '../utils/geometry'

const ZONE_COLORS = {
  critical: '#dc2626',
  high:     '#ea580c',
  moderate: '#d97706',
  low:      '#16a34a',
}

const RISK_COLORS = {
  safe:     '#16a34a',
  moderate: '#d97706',
  high:     '#dc2626',
  critical: '#7c2d12',
}

// Error boundary for WebGL failures
class CanvasErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }
  static getDerivedStateFromError(err) {
    return { error: err }
  }
  render() {
    if (this.state.error) {
      return (
        <div className="flex flex-col items-center justify-center h-full bg-slate-50 gap-3">
          <div className="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center">
            <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
              <circle cx="9" cy="9" r="7" stroke="#dc2626" strokeWidth="1.5"/>
              <path d="M9 6v4" stroke="#dc2626" strokeWidth="1.5" strokeLinecap="round"/>
              <circle cx="9" cy="13" r="0.75" fill="#dc2626"/>
            </svg>
          </div>
          <p className="text-sm text-slate-600 font-medium">3D Viewer Unavailable</p>
          <p className="text-xs text-slate-400 max-w-48 text-center">
            WebGL is required. Enable hardware acceleration in your browser settings.
          </p>
          <p className="text-xs font-mono text-slate-400">{this.state.error.message}</p>
        </div>
      )
    }
    return this.props.children
  }
}

// Liver organ mesh - synthesized geometry
function LiverMesh({ onClick, loading }) {
  const meshRef = useRef()
  useFrame((state) => {
    if (meshRef.current && !loading) {
      meshRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.15) * 0.025
    }
  })
  const geometry = useMemo(() => {
    const geo = new THREE.SphereGeometry(1, 48, 32)
    const pos = geo.attributes.position
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i)
      pos.setX(i, x * 1.4 + y * 0.08)
      pos.setY(i, y * 0.72)
      pos.setZ(i, z * 1.05)
    }
    pos.needsUpdate = true
    geo.computeVertexNormals()
    return geo
  }, [])
  useEffect(() => () => geometry.dispose(), [geometry])
  return (
    <mesh ref={meshRef} geometry={geometry} onClick={onClick} castShadow receiveShadow>
      <meshStandardMaterial color="#c17f5a" roughness={0.55} metalness={0.05} transparent opacity={0.90} />
    </mesh>
  )
}

// Brain mesh
function BrainMesh({ onClick, loading }) {
  const meshRef = useRef()
  useFrame((state) => {
    if (meshRef.current && !loading) {
      meshRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.15) * 0.025
    }
  })
  return (
    <mesh ref={meshRef} onClick={onClick} castShadow receiveShadow>
      <sphereGeometry args={[1, 48, 32]} />
      <meshStandardMaterial color="#d4a8b8" roughness={0.6} metalness={0.02} transparent opacity={0.92} />
    </mesh>
  )
}

// Kidney mesh
function KidneyMesh({ onClick, loading }) {
  const meshRef = useRef()
  useFrame((state) => {
    if (meshRef.current && !loading) {
      meshRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.15) * 0.025
    }
  })
  const geometry = useMemo(() => {
    const geo = new THREE.SphereGeometry(1, 32, 24)
    const pos = geo.attributes.position
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i)
      pos.setX(i, x * 0.65)
      pos.setY(i, y * 1.1)
      pos.setZ(i, z * 0.55)
    }
    pos.needsUpdate = true
    geo.computeVertexNormals()
    return geo
  }, [])
  useEffect(() => () => geometry.dispose(), [geometry])
  return (
    <mesh ref={meshRef} geometry={geometry} onClick={onClick} castShadow receiveShadow>
      <meshStandardMaterial color="#b07a6e" roughness={0.5} metalness={0.03} transparent opacity={0.90} />
    </mesh>
  )
}

// Critical zone sphere — rendered at 1:1 backend patient_adjusted_radius parity
function CriticalZone({ zone }) {
  const color = ZONE_COLORS[zone.criticality] || '#64748b'
  const [hovered, setHovered] = useState(false)
  const { x, y, z } = zone.center
  const radius = getZoneDisplayRadius(zone)

  return (
    <group position={[x, y, z]}>
      <mesh
        onPointerOver={(e) => { e.stopPropagation(); setHovered(true) }}
        onPointerOut={() => setHovered(false)}
      >
        <sphereGeometry args={[radius, 16, 16]} />
        <meshStandardMaterial
          color={color}
          transparent
          opacity={hovered ? 0.50 : 0.22}
        />
      </mesh>
      <mesh>
        <sphereGeometry args={[radius * 1.02, 12, 12]} />
        <meshBasicMaterial color={color} wireframe transparent opacity={hovered ? 0.7 : 0.4} />
      </mesh>
      {hovered && (
        <Html center distanceFactor={7}>
          <div className="bg-white border border-slate-200 rounded px-2.5 py-1.5 shadow-lg whitespace-nowrap pointer-events-none"
               style={{ minWidth: 140 }}>
            <p className="text-xs font-semibold text-slate-800">{zone.name}</p>
            <p className="text-xs text-slate-500 capitalize">{zone.type.replace(/_/g,' ')}</p>
            <p className={`text-xs font-mono font-medium ${
              zone.criticality === 'critical' ? 'text-red-600' :
              zone.criticality === 'high' ? 'text-orange-600' : 'text-yellow-600'
            }`}>{zone.criticality.toUpperCase()}</p>
          </div>
        </Html>
      )}
    </group>
  )
}

// Incision point marker
function IncisionMarker({ point, color, isLatest }) {
  const meshRef = useRef()
  useFrame(() => {
    if (meshRef.current && isLatest) {
      meshRef.current.scale.setScalar(1 + Math.sin(Date.now() * 0.006) * 0.12)
    }
  })
  return (
    <mesh ref={meshRef} position={[point.x, point.y, point.z]}>
      <sphereGeometry args={[isLatest ? 0.05 : 0.03, 12, 12]} />
      <meshStandardMaterial
        color={color}
        emissive={color}
        emissiveIntensity={isLatest ? 0.6 : 0.2}
      />
    </mesh>
  )
}

// Scene (inner R3F component)
function Scene({ anatomyModel, onAction, lastResult, loading, incisionPoints }) {
  const organ = anatomyModel?.organ || 'liver'

  const handleClick = useCallback((e) => {
    if (loading) return
    e.stopPropagation()
    const pt = formatPoint3D(e.point)
    if (pt) {
      onAction(pt.x, pt.y, pt.z)
    }
  }, [loading, onAction])

  const riskColor = lastResult
    ? RISK_COLORS[lastResult.risk_level] || '#6b7280'
    : '#3b82f6'

  const enrichedPoints = useMemo(() => {
    return incisionPoints.map((pt, i) => ({
      ...pt,
      color: i === incisionPoints.length - 1 ? riskColor : pt.color,
      isLatest: i === incisionPoints.length - 1,
    }))
  }, [incisionPoints, riskColor])

  return (
    <>
      <ambientLight intensity={0.65} />
      <directionalLight position={[4, 6, 4]} intensity={1.1} castShadow shadow-mapSize={[1024,1024]} />
      <directionalLight position={[-3, -2, -2]} intensity={0.25} color="#bfdbfe" />
      <pointLight position={[0, 3, 1]} intensity={0.3} color="#f0f9ff" />

      {organ === 'liver'  && <LiverMesh  onClick={handleClick} loading={loading} />}
      {organ === 'brain'  && <BrainMesh  onClick={handleClick} loading={loading} />}
      {organ === 'kidney' && <KidneyMesh onClick={handleClick} loading={loading} />}

      {anatomyModel?.critical_zones?.map(zone => (
        <CriticalZone key={zone.id} zone={zone} />
      ))}

      {enrichedPoints.map((pt, i) => (
        <IncisionMarker key={`pt-${i}`} point={pt} color={pt.color} isLatest={pt.isLatest} />
      ))}

      <gridHelper args={[6, 20, '#e2e8f0', '#f1f5f9']} position={[0, -1.3, 0]} />

      <OrbitControls
        enablePan={false}
        minDistance={1.8}
        maxDistance={7}
        enableDamping
        dampingFactor={0.07}
        rotateSpeed={0.6}
      />
    </>
  )
}

export default function OrganViewer({ anatomyModel, onAction, lastResult, loading }) {
  const organ = anatomyModel?.organ || 'liver'
  const [incisionPoints, setIncisionPoints] = useState([])
  const [coordX, setCoordX] = useState('0.0')
  const [coordY, setCoordY] = useState('0.0')
  const [coordZ, setCoordZ] = useState('0.0')

  const handleAction = useCallback((x, y, z) => {
    setIncisionPoints(prev => [...prev.slice(-14), { x, y, z, color: '#3b82f6' }])
    onAction(x, y, z)
  }, [onAction])

  const handleCoordinateSubmit = (e) => {
    e.preventDefault()
    if (loading) return
    const x = Number(coordX)
    const y = Number(coordY)
    const z = Number(coordZ)
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) return
    handleAction(x, y, z)
  }

  return (
    <div className="relative w-full h-full bg-slate-50">
      {/* Instructions */}
      <div className="absolute top-3 left-3 z-10 bg-white border border-slate-200 rounded px-3 py-2 shadow-sm pointer-events-none">
        <p className="text-xs font-semibold text-slate-700 mb-0.5 capitalize">{organ} Model — Interactive</p>
        <p className="text-xs text-slate-400">Click organ to simulate incision</p>
        <p className="text-xs text-slate-400">Drag to rotate &nbsp;|&nbsp; Scroll to zoom</p>
      </div>

      {/* Zone legend */}
      <div className="absolute top-3 right-3 z-10 bg-white border border-slate-200 rounded px-3 py-2 shadow-sm pointer-events-none">
        <p className="text-xs font-semibold text-slate-600 mb-1.5">Zone Legend</p>
        {[
          { color: '#dc2626', label: 'Critical zone' },
          { color: '#ea580c', label: 'High risk zone' },
          { color: '#d97706', label: 'Moderate zone' },
          { color: '#3b82f6', label: 'Incision point' },
        ].map(({ color, label }) => (
          <div key={label} className="flex items-center gap-1.5 mb-0.5">
            <div className="w-2.5 h-2.5 rounded-full opacity-70" style={{ backgroundColor: color }} />
            <span className="text-xs text-slate-500">{label}</span>
          </div>
        ))}
      </div>

      {/* Loading overlay */}
      {loading && (
        <div className="absolute inset-0 z-20 flex items-center justify-center bg-white bg-opacity-50 pointer-events-none">
          <div className="flex flex-col items-center gap-2">
            <div className="w-6 h-6 border-2 border-blue-700 border-t-transparent rounded-full animate-spin" />
            <p className="text-xs text-slate-600 font-mono">Running agent pipeline...</p>
          </div>
        </div>
      )}

      {/* Action count badge */}
      {incisionPoints.length > 0 && (
        <div className="absolute bottom-14 left-3 z-10 bg-slate-800 text-white text-xs font-mono px-2 py-1 rounded pointer-events-none">
          {incisionPoints.length} incision{incisionPoints.length !== 1 ? 's' : ''} placed
        </div>
      )}

      {/* Accessible Manual Coordinate Submission Bar */}
      <form
        onSubmit={handleCoordinateSubmit}
        className="absolute bottom-2 right-2 z-10 flex flex-wrap items-center gap-1.5 bg-white/95 border border-slate-200 rounded px-2.5 py-1.5 shadow-sm"
      >
        <label className="flex items-center gap-1 text-xs font-mono text-slate-600">
          X
          <input
            aria-label="Coordinate X"
            type="number"
            step="0.05"
            value={coordX}
            onChange={(e) => setCoordX(e.target.value)}
            className="w-16 px-1.5 py-0.5 text-xs border border-slate-300 rounded"
          />
        </label>
        <label className="flex items-center gap-1 text-xs font-mono text-slate-600">
          Y
          <input
            aria-label="Coordinate Y"
            type="number"
            step="0.05"
            value={coordY}
            onChange={(e) => setCoordY(e.target.value)}
            className="w-16 px-1.5 py-0.5 text-xs border border-slate-300 rounded"
          />
        </label>
        <label className="flex items-center gap-1 text-xs font-mono text-slate-600">
          Z
          <input
            aria-label="Coordinate Z"
            type="number"
            step="0.05"
            value={coordZ}
            onChange={(e) => setCoordZ(e.target.value)}
            className="w-16 px-1.5 py-0.5 text-xs border border-slate-300 rounded"
          />
        </label>
        <button
          type="submit"
          disabled={loading}
          className="px-2.5 py-1 text-xs font-semibold text-white bg-blue-700 hover:bg-blue-800 rounded disabled:opacity-50"
        >
          Simulate Action
        </button>
      </form>

      <CanvasErrorBoundary>
        <Canvas
          camera={{ position: [0, 0.5, 3.8], fov: 48 }}
          shadows
          gl={{ antialias: true, alpha: false }}
          style={{ width: '100%', height: '100%', background: '#f8fafc' }}
        >
          <Suspense fallback={null}>
            <Scene
              anatomyModel={anatomyModel}
              onAction={handleAction}
              lastResult={lastResult}
              loading={loading}
              incisionPoints={incisionPoints}
            />
          </Suspense>
        </Canvas>
      </CanvasErrorBoundary>
    </div>
  )
}
