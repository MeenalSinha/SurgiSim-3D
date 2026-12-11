import React, { useRef, useState, useCallback, useMemo, useEffect, Suspense } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, Html } from '@react-three/drei'
import { RotateCcw, Crosshair } from 'lucide-react'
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
      {/* Instructions & Anatomical Frame */}
      <div className="absolute top-3 left-3 z-10 bg-white/95 border border-[#E8E5E3] rounded-lg px-3 py-2 shadow-sm pointer-events-none">
        <div className="flex items-center gap-1.5 mb-0.5">
          <span className="w-2 h-2 rounded-full bg-[#762D46]" />
          <p className="text-xs font-semibold text-[#25252B] capitalize">{organ} Model — Interactive</p>
        </div>
        <p className="text-[11px] text-[#74747D]">Click organ or enter coordinates · Drag to rotate · Scroll to zoom</p>
        <p className="text-[10px] font-mono text-[#74747D] mt-0.5">
          Frame: organ_local_cartesian · Units: normalized_units
        </p>
      </div>

      {/* Zone legend */}
      <div className="absolute top-3 right-3 z-10 bg-white/95 border border-[#E8E5E3] rounded-lg px-3 py-2 shadow-sm pointer-events-none">
        <p className="text-[11px] font-semibold text-[#25252B] mb-1.5">Zone Legend (1:1 Parity)</p>
        {[
          { color: '#C43D45', label: 'Critical zone' },
          { color: '#C58A28', label: 'High risk zone' },
          { color: '#d97706', label: 'Moderate zone' },
          { color: '#762D46', label: 'Incision point' },
        ].map(({ color, label }) => (
          <div key={label} className="flex items-center gap-1.5 mb-0.5">
            <div className="w-2.5 h-2.5 rounded-full opacity-80" style={{ backgroundColor: color }} />
            <span className="text-[11px] text-[#74747D]">{label}</span>
          </div>
        ))}
      </div>

      {/* Loading overlay */}
      {loading && (
        <div className="absolute inset-0 z-20 flex items-center justify-center bg-[#F6F5F3]/65 pointer-events-none">
          <div className="flex flex-col items-center gap-2 bg-white px-4 py-3 rounded-lg border border-[#E8E5E3] shadow-sm">
            <div className="w-5 h-5 border-2 border-[#762D46] border-t-transparent rounded-full animate-spin" />
            <p className="text-xs text-[#25252B] font-mono">Running 7-agent pipeline &amp; QNX supervision...</p>
          </div>
        </div>
      )}

      {/* Action count badge */}
      {incisionPoints.length > 0 && (
        <div className="absolute bottom-14 left-3 z-10 bg-[#25252B] text-white text-xs font-mono px-2.5 py-1 rounded-md pointer-events-none">
          {incisionPoints.length} incision{incisionPoints.length !== 1 ? 's' : ''} placed
        </div>
      )}

      {/* Accessible Manual Coordinate Submission Bar */}
      <form
        onSubmit={handleCoordinateSubmit}
        className="absolute bottom-2.5 right-2.5 z-10 flex flex-wrap items-center gap-1.5 bg-white/95 border border-[#E8E5E3] rounded-lg px-2.5 py-1.5 shadow-sm"
      >
        <Crosshair className="w-3.5 h-3.5 text-[#762D46] hidden sm:block" aria-hidden="true" />
        <label className="flex items-center gap-1 text-xs font-mono text-[#74747D]">
          X
          <input
            aria-label="Coordinate X"
            type="number"
            step="0.05"
            value={coordX}
            onChange={(e) => setCoordX(e.target.value)}
            className="w-16 px-1.5 py-0.5 text-xs text-[#25252B] border border-[#E8E5E3] rounded focus:border-[#762D46] focus:outline-none"
          />
        </label>
        <label className="flex items-center gap-1 text-xs font-mono text-[#74747D]">
          Y
          <input
            aria-label="Coordinate Y"
            type="number"
            step="0.05"
            value={coordY}
            onChange={(e) => setCoordY(e.target.value)}
            className="w-16 px-1.5 py-0.5 text-xs text-[#25252B] border border-[#E8E5E3] rounded focus:border-[#762D46] focus:outline-none"
          />
        </label>
        <label className="flex items-center gap-1 text-xs font-mono text-[#74747D]">
          Z
          <input
            aria-label="Coordinate Z"
            type="number"
            step="0.05"
            value={coordZ}
            onChange={(e) => setCoordZ(e.target.value)}
            className="w-16 px-1.5 py-0.5 text-xs text-[#25252B] border border-[#E8E5E3] rounded focus:border-[#762D46] focus:outline-none"
          />
        </label>
        <button
          type="button"
          onClick={() => { setCoordX('0.0'); setCoordY('0.0'); setCoordZ('0.0') }}
          title="Reset coordinate inputs"
          aria-label="Reset coordinates"
          className="p-1 text-[#74747D] hover:text-[#25252B] rounded border border-[#E8E5E3] hover:bg-[#F6F5F3]"
        >
          <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
        </button>
        <button
          type="submit"
          disabled={loading}
          className="px-2.5 py-1 text-xs font-semibold text-white bg-[#762D46] hover:bg-[#5E2236] rounded-md disabled:opacity-50 transition-colors"
        >
          Simulate Action
        </button>
      </form>

      <CanvasErrorBoundary>
        <Canvas
          camera={{ position: [0, 0.5, 3.8], fov: 48 }}
          shadows
          gl={{ antialias: true, alpha: false }}
          style={{ width: '100%', height: '100%', background: '#FAF9F7' }}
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
