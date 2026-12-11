import React, { useState } from 'react'
import { Eye, EyeOff, ShieldCheck, Activity, Lock } from 'lucide-react'

export default function LoginView({ onLoginSuccess }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!username.trim() || !password) {
      setError('Username and password are required.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      await onLoginSuccess(username.trim(), password)
    } catch (err) {
      setError(err.message || 'Authentication failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#F6F5F3] flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-12 bg-white border border-[#E8E5E3] rounded-xl shadow-sm overflow-hidden">
        {/* Technical Overview Panel */}
        <aside className="hidden md:flex md:col-span-5 flex-col justify-between p-7 bg-[#FAF9F7] border-r border-[#E8E5E3]">
          <div>
            <div className="flex items-center gap-2.5 mb-6">
              <div className="w-8 h-8 rounded-lg bg-[#762D46] text-white flex items-center justify-center">
                <Activity className="w-4 h-4" aria-hidden="true" />
              </div>
              <div>
                <p className="text-sm font-bold text-[#25252B] tracking-tight">SurgiSim-RT</p>
                <p className="text-[11px] font-mono text-[#74747D]">v2.2.0 · Research Platform</p>
              </div>
            </div>

            <h2 className="text-base font-semibold text-[#25252B] mb-2 leading-snug">
              Deterministic Safety Supervision for 3D Surgical Simulation
            </h2>
            <p className="text-xs text-[#74747D] leading-relaxed mb-5">
              Combines interactive Three.js synthetic anatomy, a seven-agent analytical pipeline, and independent QNX 8.0 deterministic policy enforcement.
            </p>

            {/* Restrained geometric coordinate frame schematic */}
            <div className="rounded-lg border border-[#E8E5E3] bg-white p-3.5 mb-4">
              <div className="flex items-center justify-between text-[11px] font-mono text-[#74747D] mb-2">
                <span>FRAME: organ_local_cartesian</span>
                <span className="text-[#762D46] font-medium">FAIL-CLOSED</span>
              </div>
              <svg viewBox="0 0 220 96" className="w-full h-24" aria-hidden="true">
                <line x1="20" y1="80" x2="200" y2="80" stroke="#E8E5E3" strokeWidth="1" />
                <line x1="20" y1="12" x2="20" y2="80" stroke="#E8E5E3" strokeWidth="1" />
                <ellipse cx="110" cy="46" rx="58" ry="26" fill="#EDE6E9" stroke="#762D46" strokeWidth="1.2" />
                <circle cx="98" cy="44" r="10" fill="rgba(196,61,69,0.18)" stroke="#C43D45" strokeWidth="1.2" />
                <circle cx="132" cy="52" r="7" fill="rgba(197,138,40,0.2)" stroke="#C58A28" strokeWidth="1.2" />
                <circle cx="52" cy="40" r="3.5" fill="#21845A" />
                <text x="60" y="43" fill="#25252B" fontSize="8" fontFamily="monospace">ALLOW</text>
                <text x="112" y="47" fill="#C43D45" fontSize="8" fontFamily="monospace">BLOCK</text>
              </svg>
            </div>
          </div>

          <div className="flex items-start gap-2 pt-4 border-t border-[#E8E5E3] text-[11px] text-[#74747D]">
            <ShieldCheck className="w-4 h-4 text-[#762D46] flex-shrink-0 mt-0.5" aria-hidden="true" />
            <span>Synthetic anatomical models only. Not a clinically validated or certified medical device.</span>
          </div>
        </aside>

        {/* Authentication Card */}
        <section
          aria-label="Sign in to SurgiSim-RT"
          className="md:col-span-7 p-7 sm:p-8 flex flex-col justify-center"
        >
          <div className="flex items-center gap-3 mb-5 pb-4 border-b border-[#E8E5E3]">
            <div className="w-9 h-9 bg-[#762D46] rounded-lg flex items-center justify-center flex-shrink-0 md:hidden">
              <Lock className="w-4 h-4 text-white" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-[#25252B] tracking-tight">SurgiSim-RT Workstation</h1>
              <p className="text-xs text-[#74747D] font-mono">QNX 8.0 Safety-Supervised Research Platform</p>
            </div>
          </div>

          <div className="mb-4 px-3 py-2.5 bg-[#EDE6E9]/60 border border-[#E8E5E3] rounded-lg text-xs text-[#25252B]">
            Research prototype using synthetic anatomical models. Explicit server authentication is required.
          </div>

          {error && (
            <div
              role="alert"
              className="mb-4 p-3 bg-[#C43D45]/10 border border-[#C43D45]/30 rounded-lg text-xs text-[#C43D45] font-medium"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="login-username" className="block text-xs font-semibold text-[#25252B] mb-1.5">
                Username
              </label>
              <input
                id="login-username"
                type="text"
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                disabled={loading}
                className="w-full px-3 py-2 text-sm text-[#25252B] bg-white border border-[#E8E5E3] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#762D46]/30 focus:border-[#762D46]"
                placeholder="Enter username"
              />
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-semibold text-[#25252B] mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={loading}
                  className="w-full px-3 py-2 pr-20 text-sm text-[#25252B] bg-white border border-[#E8E5E3] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#762D46]/30 focus:border-[#762D46]"
                  placeholder="Enter password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 inline-flex items-center gap-1 text-xs text-[#74747D] hover:text-[#25252B] px-1.5 py-0.5 rounded"
                >
                  {showPassword ? <EyeOff className="w-3.5 h-3.5" aria-hidden="true" /> : <Eye className="w-3.5 h-3.5" aria-hidden="true" />}
                  <span>{showPassword ? 'Hide' : 'Show'}</span>
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 text-sm font-semibold text-white bg-[#762D46] hover:bg-[#5E2236] rounded-lg disabled:opacity-50 transition-colors"
            >
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>
        </section>
      </div>
    </main>
  )
}
