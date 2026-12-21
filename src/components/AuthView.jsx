import { useState } from 'react'
import { Blocks } from 'lucide-react'
import { AUTH_COPY, AUTH_FIELDS, BRAND, BTN, STEPS } from '../data/mockData'
import { authenticate, guestAuth } from '../utils/helpers'
import ThemeToggle from './ThemeToggle'

const MODES = Object.keys(AUTH_COPY)

export function Logo({ size = 'md' }) {
  const large = size === 'lg'
  return (
    <span className={`inline-flex items-center gap-2.5 font-bold tracking-tight text-zinc-50 ${large ? 'text-3xl' : 'text-lg'}`}>
      <span className={`flex items-center justify-center rounded-lg bg-brand text-zinc-950 shadow-[inset_0_1px_0_0_rgb(255_255_255/0.5),0_0_24px_-6px_var(--color-brand)] ${large ? 'size-11' : 'size-8'}`}>
        <Blocks className={large ? 'size-6' : 'size-4.5'} aria-hidden="true" />
      </span>
      {BRAND.name}
    </span>
  )
}

export function Field({ field, value, onChange }) {
  const id = `field-${field.name}`
  const props = {
    id, name: field.name, value: value ?? '', placeholder: field.placeholder, autoComplete: field.autoComplete,
    onChange: e => onChange(field.name, e.target.value),
    'aria-describedby': field.hint ? `${id}-hint` : undefined,
    className: 'w-full rounded-lg border border-white/10 bg-zinc-950/70 px-3.5 py-2.5 text-sm leading-relaxed text-zinc-100 placeholder:text-zinc-500 transition focus:border-brand/60 focus:outline-none focus:ring-4 focus:ring-brand/15',
  }
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-medium text-zinc-200">{field.label}</label>
      {field.type === 'textarea' && <textarea rows={7} {...props} />}
      {field.type === 'select' && <select {...props}>{field.options.map(o => <option key={o}>{o}</option>)}</select>}
      {!['textarea', 'select'].includes(field.type) && <input type={field.type} {...props} />}
      {field.hint && <p id={`${id}-hint`} className="text-xs leading-relaxed text-zinc-500">{field.hint}</p>}
    </div>
  )
}

export default function AuthView({ onAuth }) {
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({})
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const copy = AUTH_COPY[mode]

  const runAuth = async fn => {
    setBusy(true)
    setError('')
    const result = await fn()
    setBusy(false)
    result.error ? setError(result.error) : onAuth(result.user)
  }
  const submit = e => {
    e.preventDefault()
    runAuth(() => authenticate(mode, form))
  }
  const switchMode = next => {
    setMode(next)
    setError('')
  }

  return (
    <main className="mx-auto grid min-h-dvh max-w-6xl items-center gap-12 px-5 py-12 lg:grid-cols-2 lg:px-8">
      <ThemeToggle className="fixed top-4 right-4 z-30" />
      <section className="flex flex-col gap-6">
        <div className="reveal"><Logo /></div>
        <h1 className="text-3xl font-bold leading-tight tracking-tight text-balance text-zinc-50 sm:text-5xl animate-tracking-in">{BRAND.tagline}</h1>
        <p className="max-w-lg text-base leading-relaxed text-zinc-400 text-pretty reveal" style={{ '--i': 1 }}>
          Paste your resume, choose a goal, and get a tailored project with a build plan, tech stack, and resume bullets — for school students, freshers, and researchers alike.
        </p>
        <ol className="flex flex-col">
          {STEPS.map((step, i) => (
            <li key={step.id} className="relative flex gap-4 pb-6 last:pb-0 reveal" style={{ '--i': i + 2 }}>
              {i < STEPS.length - 1 && <span className="absolute top-8 bottom-0 left-3.5 w-px bg-linear-to-b from-brand/50 to-white/10" aria-hidden="true" />}
              <span className="flex size-7 shrink-0 items-center justify-center rounded-full border border-brand/40 bg-zinc-950 font-mono text-xs font-semibold tabular-nums text-brand">{i + 1}</span>
              <div className="flex flex-col gap-0.5 pt-0.5">
                <span className="micro-label text-zinc-200">{step.label}</span>
                <p className="text-sm leading-relaxed text-zinc-400">{step.hint}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="glass rounded-2xl p-6 shadow-[0_40px_100px_-50px_rgb(251_191_36/0.45)] sm:p-8 reveal" style={{ '--i': 2 }}>
        <div className="relative mb-6 grid grid-cols-2 rounded-lg border border-white/5 bg-zinc-950/80 p-1" role="tablist" aria-label="Account">
          <span aria-hidden="true" className="absolute inset-y-1 left-1 w-[calc(50%-0.25rem)] rounded-md bg-zinc-800 shadow-[inset_0_1px_0_0_rgb(255_255_255/0.1)] transition-transform duration-300 ease-out"
            style={{ transform: `translateX(${MODES.indexOf(mode) * 100}%)` }} />
          {MODES.map(key => (
            <button key={key} type="button" role="tab" aria-selected={mode === key} onClick={() => switchMode(key)}
              className={`focus-ring relative rounded-md py-2.5 text-sm font-medium transition-colors ${mode === key ? 'text-zinc-50' : 'text-zinc-500 hover:text-zinc-300'}`}>
              {AUTH_COPY[key].tab}
            </button>
          ))}
        </div>
        <h2 className="text-xl font-semibold tracking-tight text-zinc-50">{copy.title}</h2>
        <p className="mt-1 text-sm text-zinc-400">{copy.subtitle}</p>
        <form onSubmit={submit} className="mt-6 flex flex-col gap-4" noValidate>
          {AUTH_FIELDS.filter(f => f.modes.includes(mode)).map(field => (
            <Field key={field.name} field={field} value={form[field.name]} onChange={(name, value) => setForm(f => ({ ...f, [name]: value }))} />
          ))}
          {error && <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
          <button type="submit" disabled={busy} className={`${BTN.primary} mt-2 w-full`}>{busy ? 'Please wait…' : copy.submit}</button>
          <button type="button" disabled={busy} className={`${BTN.ghost} w-full`} onClick={() => runAuth(guestAuth)}>
            Continue as guest
          </button>
        </form>
        <p className="mt-5 micro-label normal-case tracking-normal text-zinc-500">Refreshing returns to login for security — registered accounts keep your CV, projects, and chat.</p>
      </section>
    </main>
  )
}
