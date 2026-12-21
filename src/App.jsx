import { useEffect, useState } from 'react'
import AuthView, { Logo } from './components/AuthView'
import Workspace from './components/Workspace'
import { BRAND } from './data/mockData'
import { clearAuth } from './utils/helpers'

const PANELS = [
  { side: 'left-0 border-r animate-curtain-left' },
  { side: 'right-0 border-l animate-curtain-right', last: true },
]

function Curtain({ onDone }) {
  return (
    <div className="fixed inset-0 z-50 cursor-pointer motion-reduce:hidden" onClick={onDone} aria-hidden="true">
      {PANELS.map(({ side, last }) => (
        <div key={side} onAnimationEnd={last ? onDone : undefined}
          className={`absolute inset-y-0 w-1/2 border-brand/30 bg-zinc-950 bg-[radial-gradient(rgb(255_255_255/0.05)_1px,transparent_1px)] bg-size-[22px_22px] ${side}`} />
      ))}
      <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 px-6 text-center animate-fade-out">
        <div className="animate-tracking-in"><Logo size="lg" /></div>
        <p className="text-base text-zinc-300 text-balance">{BRAND.tagline}</p>
        <p className="micro-label">Click anywhere to skip</p>
      </div>
    </div>
  )
}

export default function App() {
  const [user, setUser] = useState(null)
  const [curtain, setCurtain] = useState(true)
  useEffect(() => { clearAuth() }, [])
  const logout = () => {
    clearAuth()
    setUser(null)
  }

  return (
    <>
      {curtain && <Curtain onDone={() => setCurtain(false)} />}
      {user ? <Workspace key={user.id || user.email} user={user} onUpdateUser={setUser} onLogout={logout} /> : <AuthView onAuth={setUser} />}
    </>
  )
}
