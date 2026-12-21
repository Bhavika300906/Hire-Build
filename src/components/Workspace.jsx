import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, Columns2, LogOut, Menu, Plus, Send, Shuffle, Sparkles, Trash2, Upload, User, X } from 'lucide-react'
import { Field, Logo } from './AuthView'
import BlueprintView from './BlueprintView'
import ProfileView from './ProfileView'
import ThemeToggle from './ThemeToggle'
import { BTN, FORM_FIELDS, IDEAS_CHAT_SUGGESTIONS, SAMPLE_RESUME, SKILL_KEYWORDS, STEPS } from '../data/mockData'
import { askIdeasChat, createSession, deleteSession, extractSkills, generateIdeas, loadSessions, parseResumeFile } from '../utils/helpers'

const emptyForm = user => ({
  name: user.email === 'guest' ? '' : user.name,
  resume: user.email === 'guest' ? '' : (user.resume || ''),
  customRole: '',
  preferredStack: [],
  ...Object.fromEntries(FORM_FIELDS.goal.map(f => [f.name, f.options[0]])),
})
const isDesktop = () => window.innerWidth >= 1024
const formatDate = ts => new Date(ts).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
const chip = 'rounded-md border border-white/10 bg-white/[0.03] px-2 py-0.5 font-mono text-[11px] text-zinc-300'

function StepIndicator({ step }) {
  return (
    <ol className="grid grid-cols-4 gap-2" aria-label="Progress">
      {STEPS.map((s, i) => (
        <li key={s.id} className="flex flex-col gap-2 reveal" style={{ '--i': i }} aria-current={i === step ? 'step' : undefined}>
          <span className={`h-1 rounded-full transition-all duration-500 ${i < step ? 'bg-brand' : i === step ? 'bg-linear-to-r from-brand to-glow shadow-[0_0_12px_-2px_var(--color-brand)]' : 'bg-white/10'}`} />
          <span className={`micro-label flex items-center gap-1.5 ${i === step ? 'text-zinc-50' : i < step ? 'text-zinc-300' : 'text-zinc-600'}`}>
            {i < step && <Check className="size-3.5 text-brand" aria-hidden="true" />}
            {s.label}
          </span>
        </li>
      ))}
    </ol>
  )
}

function LoadingState({ message }) {
  return (
    <div className="flex flex-col gap-4">
      <p role="status" className="flex items-center gap-2 font-mono text-sm text-zinc-300">
        <span className="size-2 animate-pulse rounded-full bg-brand shadow-[0_0_10px_var(--color-brand)]" aria-hidden="true" />
        {message}
      </p>
      {['w-1/3', 'w-5/6', 'w-1/2'].map((w, i) => (
        <div key={w} className="glass flex animate-pulse flex-col gap-3 rounded-xl p-5" style={{ animationDelay: `${i * 150}ms` }} aria-hidden="true">
          <div className={`h-4 rounded bg-white/10 ${w}`} />
          <div className="h-3 w-full rounded bg-white/5" />
        </div>
      ))}
    </div>
  )
}

function StackPicker({ selected, onChange, label }) {
  const [custom, setCustom] = useState('')
  const options = Array.from(new Set([...SKILL_KEYWORDS, ...selected]))
  const toggle = item => onChange(selected.includes(item) ? selected.filter(x => x !== item) : [...selected, item])
  const addCustom = () => {
    const val = custom.trim().toLowerCase()
    if (val && !selected.includes(val)) onChange([...selected, val])
    setCustom('')
  }
  return (
    <div className="flex flex-col gap-2.5 border-t border-white/10 pt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-medium text-zinc-200">{label}</span>
        <span className="font-mono text-[11px] text-zinc-400">{selected.length} selected</span>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {options.map(tool => {
          const on = selected.includes(tool)
          return (
            <button key={tool} type="button" onClick={() => toggle(tool)}
              className={`focus-ring rounded-md border px-2.5 py-1 font-mono text-[11px] transition ${on ? 'border-brand/60 bg-brand/15 text-brand' : 'border-white/10 bg-white/[0.02] text-zinc-400 hover:border-white/25 hover:text-zinc-200'}`}>
              {tool}
            </button>
          )
        })}
      </div>
      <div className="flex gap-2">
        <input value={custom} onChange={e => setCustom(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addCustom() } }}
          placeholder="Add another tool (e.g. redis, graphql, terraform)…"
          className="min-w-0 flex-1 rounded-lg border border-white/10 bg-zinc-950/70 px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-brand/60 focus:outline-none" />
        <button type="button" onClick={addCustom} className={`${BTN.ghost} py-2 text-xs`} disabled={!custom.trim()}>Add</button>
      </div>
    </div>
  )
}

function IdeaCard({ idea, index, selected, onToggleCompare, onPick }) {
  const featured = index === 0
  return (
    <li className={`reveal ${featured ? 'sm:col-span-2' : ''}`} style={{ '--i': index }}>
      <div className={`group glass hover-lift-glow flex h-full flex-col gap-3 rounded-2xl p-5 text-left ${featured ? 'sm:p-7' : ''}`}>
        <div className="flex items-start justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            {featured && <span className="micro-label text-glow">Best match</span>}
            <h3 className={`font-semibold tracking-tight text-zinc-50 ${featured ? 'text-xl sm:text-2xl' : 'text-lg'}`}>{idea.title}</h3>
          </div>
          <span className="shrink-0 rounded-full border border-brand/30 bg-brand/10 px-2.5 py-1 font-mono text-xs font-semibold tabular-nums text-brand shadow-[0_0_18px_-4px_var(--color-brand)]">{idea.overall}% fit</span>
        </div>
        <p className="text-sm leading-relaxed text-zinc-400 text-pretty">{idea.pitch}</p>
        {idea.fitReason && <p className="text-xs leading-relaxed text-zinc-300/90"><span className="font-semibold text-glow">Why it fits:</span> {idea.fitReason}</p>}
        <div className="mt-auto flex flex-wrap items-center gap-2 pt-2">
          {[...idea.tags, `~${idea.weeks} weeks`].map(tag => <span key={tag} className={chip}>{tag}</span>)}
          <div className="ml-auto flex items-center gap-2">
            <button type="button" onClick={() => onToggleCompare(idea.id)}
              className={`focus-ring rounded-md border px-2.5 py-1 text-xs font-medium transition ${selected ? 'border-brand/60 bg-brand/15 text-brand' : 'border-white/10 text-zinc-400 hover:border-white/25 hover:text-zinc-200'}`}>
              {selected ? 'Comparing' : 'Compare'}
            </button>
            <button type="button" onClick={() => onPick(idea)} className="focus-ring flex items-center gap-1 rounded-md px-2 py-1 text-sm font-medium text-brand hover:underline">
              Build this <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
            </button>
          </div>
        </div>
      </div>
    </li>
  )
}

export default function Workspace({ user, onUpdateUser, onLogout }) {
  const [sessions, setSessions] = useState([])
  const [activeId, setActiveId] = useState(null)
  const [profileOpen, setProfileOpen] = useState(false)
  const [step, setStep] = useState(0)
  const [form, setForm] = useState(() => emptyForm(user))
  const [ideas, setIdeas] = useState([])
  const [ideasSource, setIdeasSource] = useState('')
  const [excludedTitles, setExcludedTitles] = useState([])
  const [ideaTab, setIdeaTab] = useState('suggested')
  const [compareIds, setCompareIds] = useState([])
  const [ideasChat, setIdeasChat] = useState([])
  const [ideasDraft, setIdeasDraft] = useState('')
  const [ideasBusy, setIdeasBusy] = useState(false)
  const [customIdea, setCustomIdea] = useState({ title: '', problem: '', solution: '', stack: [] })
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(isDesktop)

  useEffect(() => {
    let active = true
    loadSessions()
      .then(data => active && setSessions(data.sessions || []))
      .catch(err => {
        if (!active) return
        if (err.status === 401) onLogout()
        else setError(err.message)
      })
    return () => { active = false }
  }, [user.id])

  const active = sessions.find(s => s.id === activeId)
  const skills = extractSkills(form.resume)
  const effectiveRole = form.role === 'Other' ? form.customRole.trim() : form.role
  const effectiveForm = { ...form, role: effectiveRole }
  const canContinue = (step === 0 && form.resume.trim().length >= 20) || (step === 1 && Boolean(effectiveRole))
  const resetStaleIdeas = () => {
    setIdeas([]); setIdeasSource(''); setExcludedTitles([]); setCompareIds([]); setIdeasChat([])
  }
  const update = (name, value) => {
    setForm(f => ({ ...f, [name]: value }))
    if (name !== 'name') resetStaleIdeas()
  }
  const closeOnMobile = () => !isDesktop() && setSidebarOpen(false)

  const runTask = async fn => {
    setError(''); setLoading(true)
    try { await fn() } catch (err) {
      if (err.status === 401) onLogout()
      else setError(err.message)
    } finally { setLoading(false) }
  }

  const handleFileUpload = async e => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setError(''); setUploading(true)
    try {
      const data = await parseResumeFile(file)
      update('resume', data.text)
      if (!user.is_guest) onUpdateUser({ ...user, resume: data.text, cv_filename: data.cv_filename || file.name, skills: data.skills })
    } catch (err) {
      setError(err.message)
    } finally { setUploading(false) }
  }

  const fetchIdeaBatch = async (generateMore = false) => {
    const nextExcluded = generateMore ? Array.from(new Set([...excludedTitles, ...ideas.map(i => i.title)])) : []
    const data = await generateIdeas({
      ...effectiveForm,
      excluded_titles: nextExcluded,
      excludeIds: generateMore ? ideas.map(i => i.id) : [],
      shuffle: generateMore,
    })
    const next = data.ideas || []
    setIdeas(next)
    setIdeasSource(data.source || '')
    setExcludedTitles(nextExcluded)
    setCompareIds(next.slice(0, 2).map(i => i.id))
    if (!generateMore) setCustomIdea(c => ({ ...c, stack: form.preferredStack }))
  }

  const goNext = () => (step === 1 ? runTask(async () => { await fetchIdeaBatch(false); setIdeaTab('suggested'); setStep(2) }) : setStep(step + 1))

  const pickIdea = idea => runTask(async () => {
    const { session } = await createSession(idea, effectiveForm)
    setSessions(list => [session, ...list])
    setActiveId(session.id)
    setStep(3)
  })

  const submitCustomIdea = e => {
    e.preventDefault()
    if (!customIdea.title.trim() || !customIdea.problem.trim()) return
    const stackList = customIdea.stack.length ? customIdea.stack : form.preferredStack
    pickIdea({
      id: 'custom-' + Date.now(), title: customIdea.title.trim(), weeks: 4, impact: 90,
      pitch: customIdea.solution.trim(), problem: customIdea.problem.trim(),
      roles: [effectiveRole], skills: stackList.length ? stackList : ['python', 'react'],
      tags: ['Custom idea', effectiveRole],
    })
  }

  const sendIdeasQuestion = async text => {
    const q = text.trim()
    if (!q || ideasBusy) return
    setIdeasDraft(''); setIdeasBusy(true)
    setIdeasChat(c => [...c, { role: 'user', text: q }])
    try {
      const { reply } = await askIdeasChat(q, ideas, effectiveForm)
      setIdeasChat(c => [...c, { role: 'assistant', text: reply }])
    } catch (err) {
      setIdeasChat(c => [...c, { role: 'assistant', text: err.message }])
    } finally { setIdeasBusy(false) }
  }

  const backToIdeas = () => {
    if (ideas.length > 0) return setStep(2)
    if (form.resume.trim().length >= 20 && effectiveRole) return runTask(async () => { await fetchIdeaBatch(false); setStep(2) })
    setStep(1)
  }

  const startNew = () => {
    setProfileOpen(false); setActiveId(null); setStep(0); setForm(emptyForm(user)); setIdeas([]); setIdeasChat([]); setError(''); closeOnMobile()
  }
  const openSession = id => {
    setProfileOpen(false); setActiveId(id); setStep(3); setError(''); closeOnMobile()
  }
  const removeSession = async id => {
    try {
      await deleteSession(id)
      setSessions(list => list.filter(s => s.id !== id))
      if (id === activeId) startNew()
    } catch (err) { setError(err.message) }
  }
  const updateChat = chat => setSessions(list => list.map(s => (s.id === activeId ? { ...s, chat } : s)))
  const toggleCompare = id => setCompareIds(ids => (ids.includes(id) ? ids.filter(x => x !== id) : [...ids.slice(-2), id]))
  const compared = ideas.filter(i => compareIds.includes(i.id))

  const current = STEPS[step]
  const stepBody = {
    resume: (
      <div className="glass flex flex-col gap-5 rounded-2xl p-5 sm:p-6 reveal">
        {FORM_FIELDS.resume.map(field => <Field key={field.name} field={field} value={form[field.name]} onChange={update} />)}
        <div className="flex flex-wrap items-center gap-2" aria-live="polite">
          <span className="micro-label">{skills.length ? 'Skills found' : 'No skills detected yet'}</span>
          {skills.map(s => <span key={s} className="rounded-md border border-glow/25 bg-glow/10 px-2 py-0.5 font-mono text-[11px] text-glow">{s}</span>)}
          {!user.is_guest && user.cv_filename && <span className={chip}>Saved CV: {user.cv_filename}</span>}
          <label className="focus-ring ml-auto inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-white/10 bg-white/[0.03] px-2.5 py-1 text-xs font-medium text-zinc-200 transition hover:border-white/25 hover:bg-white/[0.06]">
            <Upload className="size-3.5 text-brand" aria-hidden="true" />
            {uploading ? 'Parsing…' : 'Upload PDF / TXT'}
            <input type="file" accept=".pdf,.txt" onChange={handleFileUpload} disabled={uploading} className="sr-only" />
          </label>
          {!form.resume && <button type="button" onClick={() => update('resume', SAMPLE_RESUME)} className="focus-ring rounded text-xs font-medium text-brand underline-offset-4 hover:underline">Use a sample resume</button>}
        </div>
      </div>
    ),
    goal: (
      <div className="glass flex flex-col gap-5 rounded-2xl p-5 sm:p-6 reveal">
        <div className="grid gap-5 sm:grid-cols-3">
          {FORM_FIELDS.goal.map(field => <Field key={field.name} field={field} value={form[field.name]} onChange={update} />)}
        </div>
        {form.role === 'Other' && (
          <Field field={{ name: 'customRole', label: 'Specify your target role', type: 'text', placeholder: 'e.g. Robotics Engineer, Embedded Systems, FinTech Analyst' }}
            value={form.customRole} onChange={update} />
        )}
        <StackPicker selected={form.preferredStack} onChange={next => update('preferredStack', next)}
          label="Tech stack you want to use (optional — boosts matching projects)" />
      </div>
    ),
    ideas: (
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-lg border border-white/10 bg-zinc-950/70 p-1">
              {[['suggested', `Suggested (${ideas.length})`], ['custom', 'Pitch your own idea']].map(([id, label]) => (
                <button key={id} type="button" onClick={() => setIdeaTab(id)}
                  className={`focus-ring rounded-md px-3.5 py-1.5 text-sm font-medium transition ${ideaTab === id ? 'bg-zinc-800 text-zinc-50' : 'text-zinc-400 hover:text-zinc-200'}`}>
                  {label}
                </button>
              ))}
            </div>
            {ideasSource && (
              <span className="rounded-full border border-white/10 bg-white/[0.03] px-2.5 py-1 font-mono text-[11px] text-zinc-400">
                Source: {ideasSource === 'gemini' ? 'Gemini AI' : 'Local fallback (set GEMINI_API_KEY)'}
              </span>
            )}
          </div>
          {ideaTab === 'suggested' && (
            <button type="button" onClick={() => runTask(() => fetchIdeaBatch(true))} className={BTN.ghost}>
              <Shuffle className="size-4 text-brand" aria-hidden="true" />Generate More Ideas
            </button>
          )}
        </div>

        {ideaTab === 'suggested' ? (
          <>
            <ul className="grid gap-4 sm:grid-cols-2">
              {ideas.map((idea, i) => (
                <IdeaCard key={idea.id} idea={idea} index={i} selected={compareIds.includes(idea.id)} onToggleCompare={toggleCompare} onPick={pickIdea} />
              ))}
            </ul>

            {compared.length >= 2 && (
              <section className="glass flex flex-col gap-4 rounded-2xl p-5 sm:p-6 reveal">
                <div className="flex items-center gap-2">
                  <Columns2 className="size-4 text-brand" aria-hidden="true" />
                  <h2 className="micro-label text-zinc-200">Side-by-side comparison ({compared.length} selected)</h2>
                </div>
                <div className="grid gap-4 md:grid-cols-3">
                  {compared.map(item => (
                    <div key={item.id} className="flex flex-col gap-2.5 rounded-xl border border-white/10 bg-zinc-950/60 p-4">
                      <div className="flex items-baseline justify-between gap-2">
                        <h3 className="text-sm font-semibold text-zinc-100">{item.title}</h3>
                        <span className="font-mono text-xs font-semibold text-brand">{item.overall}%</span>
                      </div>
                      <p className="text-xs leading-relaxed text-zinc-300">{item.fitReason}</p>
                      <p className="text-xs text-zinc-400"><strong className="text-zinc-200">Reuses:</strong> {(item.reusedSkills || []).join(', ') || 'Core fundamentals'}</p>
                      <p className="text-xs text-zinc-400"><strong className="text-zinc-200">New skills:</strong> {(item.missingSkills || []).join(', ') || 'None'}</p>
                      <p className="text-xs text-zinc-400"><strong className="text-zinc-200">Timeline:</strong> ~{item.weeks} weeks</p>
                      <button type="button" onClick={() => pickIdea(item)} className={`${BTN.ghost} mt-auto py-1.5 text-xs`}>Pick this</button>
                    </div>
                  ))}
                </div>
              </section>
            )}

            <section className="glass flex flex-col gap-4 rounded-2xl p-5 sm:p-6 reveal">
              <div className="flex items-center gap-2">
                <Sparkles className="size-4 text-brand" aria-hidden="true" />
                <h2 className="font-mono text-sm font-medium text-zinc-200">Compare or ask about these ideas</h2>
              </div>
              {ideasChat.length > 0 && (
                <div className="flex max-h-60 flex-col gap-2.5 overflow-y-auto">
                  {ideasChat.map((m, i) => (
                    <p key={i} className={m.role === 'user' ? 'font-mono text-sm text-brand' : 'border-l border-glow/40 pl-3 text-sm leading-relaxed text-zinc-300'}>
                      {m.role === 'user' ? `› ${m.text}` : m.text}
                    </p>
                  ))}
                </div>
              )}
              <div className="flex flex-wrap gap-2">
                {IDEAS_CHAT_SUGGESTIONS.map(s => (
                  <button key={s} type="button" onClick={() => sendIdeasQuestion(s)} className="focus-ring rounded-md border border-white/10 bg-white/[0.02] px-2.5 py-1 font-mono text-[11px] text-zinc-400 hover:border-brand/40 hover:text-zinc-100">{s}</button>
                ))}
              </div>
              <form className="flex items-center gap-2" onSubmit={e => { e.preventDefault(); sendIdeasQuestion(ideasDraft) }}>
                <input value={ideasDraft} onChange={e => setIdeasDraft(e.target.value)} placeholder="e.g. Why is #1 a better fit for my CV than #2?"
                  className="min-w-0 flex-1 rounded-lg border border-white/10 bg-zinc-950/80 px-3.5 py-2 font-mono text-sm text-zinc-100 placeholder:text-zinc-500 focus:border-brand/60 focus:outline-none" />
                <button type="submit" disabled={!ideasDraft.trim() || ideasBusy} className={`${BTN.primary} px-3`} aria-label="Ask comparison bot"><Send className="size-4" aria-hidden="true" /></button>
              </form>
            </section>
          </>
        ) : (
          <form onSubmit={submitCustomIdea} className="glass flex flex-col gap-5 rounded-2xl p-5 sm:p-6 reveal">
            <Field field={{ name: 'title', label: 'Your project title', type: 'text', placeholder: 'e.g. Automated Elderly Fall & Medicine Alert' }}
              value={customIdea.title} onChange={(_, v) => setCustomIdea(c => ({ ...c, title: v }))} />
            <Field field={{ name: 'problem', label: 'What real-life problem does it solve?', type: 'textarea', placeholder: 'Describe the pain point, who faces it daily, and why existing options fall short…' }}
              value={customIdea.problem} onChange={(_, v) => setCustomIdea(c => ({ ...c, problem: v }))} />
            <Field field={{ name: 'solution', label: 'Your proposed solution (optional — AI drafts it if left blank)', type: 'textarea', placeholder: 'e.g. Use OCR on medicine blister packs and cross-check dosage rules via FastAPI…' }}
              value={customIdea.solution} onChange={(_, v) => setCustomIdea(c => ({ ...c, solution: v }))} />
            <StackPicker selected={customIdea.stack} onChange={stack => setCustomIdea(c => ({ ...c, stack }))} label="Tech stack for your project" />
            <div className="flex justify-end">
              <button type="submit" disabled={!customIdea.title.trim() || !customIdea.problem.trim()} className={BTN.primary}>
                Build blueprint for my idea <ArrowRight className="size-4" aria-hidden="true" />
              </button>
            </div>
          </form>
        )}
      </div>
    ),
    blueprint: active && <BlueprintView key={active.id} session={active} onChat={updateChat} onBackToIdeas={backToIdeas} />,
  }

  return (
    <div className="flex min-h-dvh text-zinc-100">
      {sidebarOpen && <div className="fixed inset-0 z-30 bg-zinc-950/70 backdrop-blur-sm lg:hidden" onClick={() => setSidebarOpen(false)} aria-hidden="true" />}
      <aside aria-label="Project history"
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col gap-4 border-r border-white/10 bg-zinc-950/85 p-4 backdrop-blur-xl transition-transform duration-300 lg:sticky lg:top-0 lg:h-dvh ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:hidden'}`}>
        <div className="flex items-center justify-between">
          <h2 className="micro-label">Your projects</h2>
          <button type="button" className={BTN.icon} onClick={() => setSidebarOpen(false)} aria-label="Close history"><X className="size-5" aria-hidden="true" /></button>
        </div>
        <button type="button" className={BTN.primary} onClick={startNew}><Plus className="size-4" aria-hidden="true" />New project</button>
        <ul className="-mx-1 flex flex-1 flex-col gap-1 overflow-y-auto px-1 py-1">
          {sessions.length === 0 && (
            <li className="px-2 py-6 text-center text-sm leading-relaxed text-zinc-500">
              {user.is_guest ? 'Guest projects reset on refresh. Sign up to save permanently.' : 'Projects you generate are saved here.'}
            </li>
          )}
          {sessions.map(s => {
            const isActive = !profileOpen && s.id === activeId
            return (
              <li key={s.id} className={`group relative flex items-center gap-1 rounded-lg transition ${isActive ? 'shimmer-border' : 'border border-transparent hover:bg-white/[0.04]'}`}>
                <span aria-hidden="true" className={`absolute top-1/2 left-0 h-5 w-1 -translate-y-1/2 rounded-r-full bg-brand transition-opacity ${isActive ? 'opacity-100' : 'opacity-0'}`} />
                <button type="button" onClick={() => openSession(s.id)} aria-current={isActive || undefined} className="focus-ring flex min-w-0 flex-1 flex-col gap-0.5 rounded-lg px-3 py-2.5 text-left">
                  <span className="truncate text-sm font-medium text-zinc-100">{s.blueprint.title}</span>
                  <span className="font-mono text-[11px] tabular-nums text-zinc-500">{formatDate(s.createdAt)} · {s.blueprint.overall}% fit</span>
                </button>
                <button type="button" onClick={() => removeSession(s.id)} className={`${BTN.icon} size-9 shrink-0 opacity-60 hover:text-red-300 group-hover:opacity-100`} aria-label={`Delete ${s.blueprint.title}`}>
                  <Trash2 className="size-4" aria-hidden="true" />
                </button>
              </li>
            )
          })}
        </ul>
        <div className="flex items-center justify-between gap-2 border-t border-white/10 pt-4">
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-zinc-100">{user.name}</p>
            <p className="truncate font-mono text-[11px] text-zinc-500">{user.email === 'guest' ? 'Guest (temporary)' : user.email}</p>
          </div>
          <div className="flex shrink-0 items-center gap-1">
            {!user.is_guest && (
              <button type="button" className={BTN.icon} onClick={() => { setProfileOpen(true); closeOnMobile() }} aria-label="Profile & CV" title="Profile & CV">
                <User className="size-4.5" aria-hidden="true" />
              </button>
            )}
            <button type="button" className={BTN.icon} onClick={onLogout} aria-label="Log out" title="Log out"><LogOut className="size-5" aria-hidden="true" /></button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-white/10 bg-zinc-950/70 px-4 py-3 backdrop-blur-xl sm:px-6">
          <button type="button" className={BTN.icon} onClick={() => setSidebarOpen(o => !o)} aria-expanded={sidebarOpen} aria-label="Toggle project history">
            <Menu className="size-5" aria-hidden="true" />
          </button>
          <Logo />
          {!user.is_guest && (
            <button type="button" onClick={() => setProfileOpen(p => !p)} className={`${BTN.ghost} ml-auto py-1.5 text-xs`}>
              <User className="size-3.5 text-brand" aria-hidden="true" />{profileOpen ? 'Back to workspace' : 'Profile & CV'}
            </button>
          )}
          <ThemeToggle className={user.is_guest ? 'ml-auto' : ''} />
        </header>

        <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-8 px-4 py-8 sm:px-6">
          {profileOpen ? (
            <ProfileView user={user} onBack={() => setProfileOpen(false)}
              onSaved={updated => { onUpdateUser(updated); update('resume', updated.resume || '') }} />
          ) : (
            <>
              <StepIndicator step={step} />
              <div key={loading ? 'loading' : `${step}-${activeId}`} className="flex flex-col gap-6">
                {step < 3 && (
                  <div className="flex flex-col gap-1.5">
                    <h1 className="text-2xl font-bold tracking-tight text-balance text-zinc-50 sm:text-4xl animate-tracking-in">{current.heading}</h1>
                    <p className="text-sm leading-relaxed text-zinc-400 sm:text-base reveal" style={{ '--i': 1 }}>{current.hint}</p>
                  </div>
                )}
                {error && <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 px-3.5 py-2.5 text-sm text-red-300">{error}</p>}
                {loading ? <LoadingState message={step === 1 ? 'Matching your skills and stack to real-world ideas…' : 'Drafting your project blueprint…'} /> : stepBody[current.id]}
                {step < 3 && !loading && (
                  <div className="flex items-center justify-between gap-3 reveal" style={{ '--i': 2 }}>
                    {step > 0 ? <button type="button" className={BTN.ghost} onClick={() => setStep(step - 1)}><ArrowLeft className="size-4" aria-hidden="true" />Back</button> : <span />}
                    {step < 2 && (
                      <button type="button" className={BTN.primary} onClick={goNext} disabled={!canContinue}>
                        {step === 1 ? 'Generate ideas' : 'Continue'}<ArrowRight className="size-4" aria-hidden="true" />
                      </button>
                    )}
                  </div>
                )}
              </div>
            </>
          )}
        </main>
      </div>
    </div>
  )
}
