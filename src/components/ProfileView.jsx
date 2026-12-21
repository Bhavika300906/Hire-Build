import { useState } from 'react'
import { ArrowLeft, Check, FileText, Lock, Upload } from 'lucide-react'
import { BTN } from '../data/mockData'
import { extractSkills, parseResumeFile, updateProfile } from '../utils/helpers'

export default function ProfileView({ user, onSaved, onBack }) {
  const [resume, setResume] = useState(user.resume || '')
  const [cvFilename, setCvFilename] = useState(user.cv_filename || '')
  const [busy, setBusy] = useState(false)
  const [savedMsg, setSavedMsg] = useState('')
  const [error, setError] = useState('')
  const skills = extractSkills(resume)

  const uploadCv = async e => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setBusy(true); setError(''); setSavedMsg('')
    try {
      const parsed = await parseResumeFile(file)
      setResume(parsed.text)
      setCvFilename(parsed.cv_filename || file.name)
      const res = await updateProfile({ resume: parsed.text, cv_filename: parsed.cv_filename || file.name })
      onSaved(res.user)
      setSavedMsg(`Loaded and saved "${file.name}".`)
    } catch (err) {
      setError(err.message)
    } finally { setBusy(false) }
  }

  const saveText = async e => {
    e.preventDefault()
    setBusy(true); setError(''); setSavedMsg('')
    try {
      const res = await updateProfile({ resume, cv_filename: cvFilename })
      onSaved(res.user)
      setSavedMsg('CV updated and saved to your account.')
    } catch (err) {
      setError(err.message)
    } finally { setBusy(false) }
  }

  return (
    <section className="flex flex-col gap-6 reveal">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="micro-label text-brand">Account profile</p>
          <h1 className="text-2xl font-bold tracking-tight text-zinc-50 sm:text-3xl">Your saved profile &amp; CV</h1>
          <p className="mt-1 text-sm text-zinc-400">Your name and email stay locked. Replace your PDF/TXT anytime so future sessions load it automatically.</p>
        </div>
        <button type="button" onClick={onBack} className={BTN.ghost}><ArrowLeft className="size-4" aria-hidden="true" />Back to workspace</button>
      </div>

      <form onSubmit={saveText} className="glass flex flex-col gap-5 rounded-2xl p-5 sm:p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          {[['Full name', user.name], ['Email', user.email]].map(([label, val]) => (
            <div key={label} className="flex flex-col gap-1.5">
              <label className="flex items-center gap-1.5 text-sm font-medium text-zinc-300">
                <Lock className="size-3.5 text-zinc-500" aria-hidden="true" />{label}
              </label>
              <input value={val || ''} disabled className="w-full cursor-not-allowed rounded-lg border border-white/10 bg-zinc-950/40 px-3.5 py-2.5 text-sm text-zinc-400" />
            </div>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/10 bg-zinc-950/50 p-3.5">
          <div className="flex items-center gap-2.5 text-sm text-zinc-300">
            <FileText className="size-4 text-brand" aria-hidden="true" />
            <span>{cvFilename ? <>Stored CV file: <strong className="text-zinc-100">{cvFilename}</strong></> : 'No CV file uploaded yet'}</span>
          </div>
          <label className={`${BTN.ghost} cursor-pointer py-2 text-xs`}>
            <Upload className="size-3.5 text-brand" aria-hidden="true" />
            {busy ? 'Reading…' : 'Upload new PDF / TXT'}
            <input type="file" accept=".pdf,.txt" onChange={uploadCv} disabled={busy} className="sr-only" />
          </label>
        </div>

        <div className="flex flex-col gap-1.5">
          <label htmlFor="profile-cv" className="text-sm font-medium text-zinc-200">Saved CV / Resume text</label>
          <textarea id="profile-cv" rows={7} value={resume} onChange={e => setResume(e.target.value)}
            placeholder="Upload a PDF/TXT above or paste your resume text here…"
            className="w-full rounded-lg border border-white/10 bg-zinc-950/70 px-3.5 py-2.5 text-sm leading-relaxed text-zinc-100 placeholder:text-zinc-500 focus:border-brand/60 focus:outline-none focus:ring-4 focus:ring-brand/15" />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="micro-label">{skills.length ? 'Detected skills' : 'No skills detected yet'}</span>
          {skills.map(s => <span key={s} className="rounded-md border border-glow/25 bg-glow/10 px-2 py-0.5 font-mono text-[11px] text-glow">{s}</span>)}
        </div>

        {error && <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
        {savedMsg && <p role="status" className="flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-300"><Check className="size-4" aria-hidden="true" />{savedMsg}</p>}

        <div className="flex justify-end">
          <button type="submit" disabled={busy || !resume.trim()} className={BTN.primary}>{busy ? 'Saving…' : 'Save CV'}</button>
        </div>
      </form>
    </section>
  )
}
