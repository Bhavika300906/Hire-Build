import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, CornerDownLeft, Download, Send } from 'lucide-react'
import { BLUEPRINT_TABS, BTN, CHAT_SUGGESTIONS, RUBRIC } from '../data/mockData'
import { downloadFile, exportMarkdown, sendChat, slugify } from '../utils/helpers'

const RING = 2 * Math.PI * 52
const card = 'glass rounded-2xl p-5 sm:p-6 reveal'

export default function BlueprintView({ session, onChat, onBackToIdeas }) {
  const { blueprint: bp, chat } = session
  const [tab, setTab] = useState(BLUEPRINT_TABS[0].id)
  const [shown, setShown] = useState(false)
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [chatError, setChatError] = useState('')
  const logRef = useRef(null)

  useEffect(() => {
    const timer = setTimeout(() => setShown(true), 250)
    return () => clearTimeout(timer)
  }, [])
  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight
  }, [chat.length])

  const send = async text => {
    const question = text.trim()
    if (!question || sending) return
    setDraft('')
    setChatError('')
    setSending(true)
    onChat([...chat, { role: 'user', text: question }])
    try {
      const data = await sendChat(session.id, question)
      onChat(data.chat)
    } catch (err) {
      setChatError(err.message)
      onChat(chat)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex flex-col gap-2">
          <p className="micro-label text-brand reveal">Your blueprint</p>
          <h1 className="text-3xl font-bold tracking-tight text-balance text-zinc-50 sm:text-4xl animate-tracking-in">{bp.title}</h1>
          <p className="max-w-2xl text-base leading-relaxed text-zinc-400 text-pretty reveal" style={{ '--i': 1 }}>{bp.pitch}</p>
          <div className="flex flex-wrap gap-2 reveal" style={{ '--i': 2 }}>
            {bp.tags.map(tag => <span key={tag} className="rounded-md border border-white/10 bg-white/[0.03] px-2 py-0.5 font-mono text-[11px] text-zinc-300">{tag}</span>)}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 shrink-0 reveal">
          {onBackToIdeas && (
            <button type="button" className={BTN.ghost} onClick={onBackToIdeas}>
              <ArrowLeft className="size-4" aria-hidden="true" />Back to ideas
            </button>
          )}
          <button type="button" className={BTN.ghost} onClick={() => downloadFile(`${slugify(bp.title)}-README.md`, exportMarkdown(bp))}>
            <Download className="size-4" aria-hidden="true" />Export README
          </button>
        </div>
      </header>

      <section aria-labelledby="score-heading" className={`${card} grid items-center gap-6 md:grid-cols-[auto_1fr]`} style={{ '--i': 2 }}>
        <div className="relative mx-auto size-36 rounded-full animate-pulse-ring">
          <svg viewBox="0 0 120 120" className="size-full -rotate-90" aria-hidden="true">
            <defs>
              <linearGradient id="hb-ring" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="var(--color-brand)" />
                <stop offset="100%" stopColor="var(--color-glow)" />
              </linearGradient>
            </defs>
            <circle cx="60" cy="60" r="52" fill="none" strokeWidth="8" className="stroke-white/[0.06]" />
            <circle cx="60" cy="60" r="52" fill="none" strokeWidth="8" strokeLinecap="round" stroke="url(#hb-ring)" strokeDasharray={RING}
              strokeDashoffset={shown ? RING * (1 - bp.overall / 100) : RING} className="transition-[stroke-dashoffset] duration-[1400ms] ease-[cubic-bezier(0.22,1,0.36,1)]" />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-4xl font-bold tracking-tight tabular-nums text-zinc-50">{bp.overall}</span>
            <span className="micro-label">out of 100</span>
          </div>
        </div>
        <div className="flex flex-col gap-4">
          <h2 id="score-heading" className="micro-label text-zinc-200">Alignment score</h2>
          {RUBRIC.map((metric, i) => (
            <div key={metric.key} className="flex flex-col gap-1.5">
              <div className="flex items-baseline justify-between gap-3 text-sm">
                <span className="font-medium text-zinc-200">{metric.label} <span className="font-normal text-zinc-500">— {metric.hint}</span></span>
                <span className="font-mono font-semibold tabular-nums text-zinc-100">{bp.metrics[metric.key]}</span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-white/[0.06]" role="progressbar" aria-label={metric.label} aria-valuenow={bp.metrics[metric.key]} aria-valuemin={0} aria-valuemax={100}>
                <div className="h-full rounded-full bg-linear-to-r from-brand to-glow transition-[width] duration-[1200ms] ease-[cubic-bezier(0.22,1,0.36,1)]" style={{ width: shown ? `${bp.metrics[metric.key]}%` : '0%', transitionDelay: `${i * 120}ms` }} />
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className={card} style={{ '--i': 3 }}>
        <div role="tablist" aria-label="Blueprint sections" className="-mx-1 mb-5 flex gap-1 overflow-x-auto border-b border-white/10 px-1">
          {BLUEPRINT_TABS.map(t => (
            <button key={t.id} id={`tab-${t.id}`} type="button" role="tab" aria-selected={tab === t.id} aria-controls="blueprint-panel" onClick={() => setTab(t.id)}
              className={`focus-ring -mb-px shrink-0 border-b-2 px-3 py-2.5 text-sm font-medium transition ${tab === t.id ? 'border-brand text-zinc-50' : 'border-transparent text-zinc-500 hover:text-zinc-200'}`}>
              {t.label}
            </button>
          ))}
        </div>
        <ul key={tab} id="blueprint-panel" role="tabpanel" aria-labelledby={`tab-${tab}`} className="flex flex-col gap-3">
          {bp.sections[tab].map((item, i) => (
            <li key={i} className="relative flex flex-col gap-1 overflow-hidden rounded-lg border border-white/5 bg-zinc-950/50 p-4 pl-5 sm:flex-row sm:gap-4 reveal" style={{ '--i': i }}>
              <span aria-hidden="true" className="absolute inset-y-3 left-0 w-0.5 rounded-r-full bg-linear-to-b from-brand to-glow" />
              {item.label && <span className="shrink-0 text-sm font-semibold text-zinc-100 sm:w-40">{item.label}</span>}
              <span className="text-sm leading-relaxed text-zinc-300">{item.text}</span>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="chat-heading" className={`${card} flex flex-col overflow-hidden p-0 sm:p-0`} style={{ '--i': 4 }}>
        <div className="flex items-center justify-between gap-3 border-b border-white/10 bg-white/[0.02] px-5 py-3">
          <div className="flex items-center gap-3">
            <span className="flex gap-1.5" aria-hidden="true">
              {['bg-zinc-700', 'bg-zinc-700', 'bg-brand'].map((c, i) => <span key={i} className={`size-2.5 rounded-full ${c}`} />)}
            </span>
            <h2 id="chat-heading" className="font-mono text-sm font-medium text-zinc-200">Ask a follow-up</h2>
          </div>
          <span className="micro-label hidden sm:inline">Saved with this project</span>
        </div>
        <div className="flex flex-col gap-4 p-5">
          {chat.length > 0 && (
            <div ref={logRef} role="log" aria-live="polite" className="flex max-h-80 flex-col gap-3 overflow-y-auto">
              {chat.map((msg, i) => msg.role === 'user' ? (
                <p key={i} className="flex gap-2 font-mono text-sm text-brand animate-fade-up"><span aria-hidden="true" className="text-zinc-600">›</span>{msg.text}</p>
              ) : (
                <p key={i} className="border-l border-glow/40 pl-4 text-sm leading-relaxed text-zinc-300 animate-fade-up">{msg.text}</p>
              ))}
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            {CHAT_SUGGESTIONS.map(s => (
              <button key={s} type="button" onClick={() => send(s)} className="focus-ring rounded-md border border-white/10 bg-white/[0.02] px-2.5 py-1.5 font-mono text-[11px] text-zinc-400 transition hover:border-brand/40 hover:text-zinc-100">{s}</button>
            ))}
          </div>
          <form className="flex items-center gap-2 rounded-xl border border-white/10 bg-zinc-950/80 p-1.5 pl-4 transition focus-within:border-brand/50 focus-within:ring-4 focus-within:ring-brand/10" onSubmit={e => { e.preventDefault(); send(draft) }}>
            <span aria-hidden="true" className="font-mono text-brand">›</span>
            <label htmlFor="chat-input" className="sr-only">Your question</label>
            <input id="chat-input" value={draft} onChange={e => setDraft(e.target.value)} placeholder="e.g. Can I finish this in two weeks?"
              onKeyDown={e => { if (e.key === 'Enter' && (e.nativeEvent.isComposing || e.keyCode === 229)) e.preventDefault() }}
              className="min-w-0 flex-1 bg-transparent py-2 font-mono text-sm text-zinc-100 placeholder:text-zinc-600 focus:outline-none" />
            <kbd className="hidden items-center gap-1 rounded border border-white/10 px-1.5 py-0.5 font-mono text-[11px] text-zinc-500 sm:flex"><CornerDownLeft className="size-3" aria-hidden="true" />Enter</kbd>
            <button type="submit" className={`${BTN.primary} px-3`} disabled={!draft.trim() || sending} aria-label="Send question"><Send className="size-4" aria-hidden="true" /></button>
          </form>
          {chatError && <p role="alert" className="text-xs text-red-300">{chatError}</p>}
        </div>
      </section>
    </div>
  )
}
