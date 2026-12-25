import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { BrowserRouter, NavLink, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import axios from 'axios'
import {
  BarChart3, BriefcaseBusiness, ChevronRight, CircleUserRound, LayoutDashboard,
  Menu, Save, Search, Settings, Sparkles, Upload, X
} from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import './App.css'

const api = axios.create({ baseURL: 'http://127.0.0.1:8000/api' })
api.interceptors.request.use(config => {
  const token = localStorage.getItem('jobcompass-token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

type User = { id: number; name: string; email: string }
type Resume = { id: number; filename: string; parsed: any }

const nav = [
  { to: '/overview', label: 'Overview', icon: LayoutDashboard },
  { to: '/resume', label: 'My Resume', icon: Upload },
  { to: '/jobs', label: 'Explore Jobs', icon: Search },
  { to: '/recommendations', label: 'Recommended Jobs', icon: Sparkles },
  { to: '/skill-gap', label: 'Skill Gap', icon: BarChart3 },
  { to: '/saved', label: 'Saved Jobs', icon: Save },
  { to: '/applications', label: 'Applications', icon: BriefcaseBusiness },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
]

function Auth({ onAuth }: { onAuth: (user: User) => void }) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()
  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    try {
      const path = mode === 'login' ? '/auth/login' : '/auth/register'
      const payload = mode === 'login' ? { email, password } : { name, email, password }
      const { data } = await api.post(path, payload)
      localStorage.setItem('jobcompass-token', data.access_token)
      onAuth(data.user)
      navigate('/overview')
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Unable to authenticate')
    }
  }
  return (
    <main className="auth-shell">
      <section className="auth-brand">
        <div className="brand-mark"><span>JC</span></div>
        <h1>JobCompass <em>AI</em></h1>
        <p>Make every career decision with clear, evidence-based guidance.</p>
      </section>
      <section className="auth-card">
        <p className="eyebrow">Welcome</p>
        <h2>{mode === 'login' ? 'Sign in to your workspace' : 'Create your account'}</h2>
        <form onSubmit={submit}>
          {mode === 'register' && <label>Full name<input value={name} onChange={e => setName(e.target.value)} required /></label>}
          <label>Email address<input type="email" value={email} onChange={e => setEmail(e.target.value)} required /></label>
          <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} required minLength={8} /></label>
          {error && <div className="form-error">{error}</div>}
          <button className="primary-btn" type="submit">{mode === 'login' ? 'Sign in' : 'Create account'} <ChevronRight size={17} /></button>
        </form>
        <button className="text-btn" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
          {mode === 'login' ? 'New to JobCompass? Create an account' : 'Already have an account? Sign in'}
        </button>
      </section>
    </main>
  )
}

function Shell({ user, onLogout, children }: { user: User; onLogout: () => void; children: ReactNode }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="app-shell">
      <aside className={open ? 'sidebar open' : 'sidebar'}>
        <div className="side-brand"><div className="brand-mark small">JC</div><strong>JobCompass <em>AI</em></strong><button className="icon-btn close" onClick={() => setOpen(false)}><X /></button></div>
        <nav>{nav.map(item => <NavLink key={item.to} to={item.to} onClick={() => setOpen(false)}><item.icon size={18} /><span>{item.label}</span></NavLink>)}</nav>
        <button className="side-user" onClick={onLogout}><CircleUserRound size={20} /><span><strong>{user.name}</strong><small>Sign out</small></span></button>
      </aside>
      <section className="main-area">
        <header className="topbar"><button className="icon-btn menu" onClick={() => setOpen(true)}><Menu /></button><div className="topbar-title">Career workspace</div></header>
        <main className="content">{children}</main>
      </section>
    </div>
  )
}

function PageTitle({ eyebrow, title, action }: { eyebrow?: string; title: string; action?: ReactNode }) {
  return <div className="page-title"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1></div>{action}</div>
}

function Overview({ resumes }: { resumes: Resume[] }) {
  const [analytics, setAnalytics] = useState<any>(null)
  useEffect(() => { api.get('/analytics/dashboard').then(r => setAnalytics(r.data)).catch(() => {}) }, [])
  return <>
    <PageTitle eyebrow="Today" title="Overview" />
    <section className="stats-grid">
      <article><span>Total resumes</span><strong>{analytics?.total_resumes ?? resumes.length}</strong><small>Uploaded documents</small></article>
      <article><span>Recommended jobs</span><strong>{analytics?.recommended_jobs ?? 0}</strong><small>Demonstration roles</small></article>
      <article><span>Saved jobs</span><strong>{analytics?.saved_jobs ?? 0}</strong><small>In your shortlist</small></article>
      <article><span>Applications</span><strong>{analytics?.applications ?? 0}</strong><small>Tracked opportunities</small></article>
    </section>
    <section className="panel-grid">
      <article className="panel"><h3>Skills distribution</h3>{analytics?.skill_distribution?.length ? <div className="chart"><ResponsiveContainer><BarChart data={analytics.skill_distribution}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="name" tick={{fontSize:11}}/><YAxis/><Tooltip/><Bar dataKey="value" fill="#5958b9" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div> : <Empty text="Upload a resume to calculate your skill distribution." />}</article>
      <article className="panel"><h3>Next best action</h3><div className="action-list"><NavigateCard to="/resume" icon={<Upload/>} title="Upload a resume" text="Build a structured candidate profile." /><NavigateCard to="/jobs" icon={<Search/>} title="Explore jobs" text="Review clearly labeled demonstration roles." /></div></article>
    </section>
  </>
}

function NavigateCard({ to, icon, title, text }: { to: string; icon: ReactNode; title: string; text: string }) {
  return <a className="action-card" href={to}><span className="action-icon">{icon}</span><span><strong>{title}</strong><small>{text}</small></span><ChevronRight size={17}/></a>
}

function Empty({ text }: { text: string }) { return <div className="empty"><p>{text}</p></div> }

function ResumePage({ onResumes }: { onResumes: (r: Resume[]) => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [resumes, setResumes] = useState<Resume[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function load() { try { const { data } = await api.get('/resumes'); setResumes(data); onResumes(data) } catch {} }
  useEffect(() => { load() }, [])
  async function upload(e: FormEvent) {
    e.preventDefault(); if (!file) return
    setBusy(true); setError('')
    const form = new FormData(); form.append('file', file)
    try { await api.post('/resumes/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } }); await load(); setFile(null) }
    catch (err: any) { setError(err?.response?.data?.detail || 'Upload failed') }
    finally { setBusy(false) }
  }
  async function remove(id: number) { await api.delete(`/resumes/${id}`); await load() }
  return <>
    <PageTitle eyebrow="Candidate profile" title="My Resume" />
    <section className="upload-layout">
      <form className="upload-panel" onSubmit={upload}>
        <div className="upload-icon"><Upload /></div><h3>Upload resume</h3><p>PDF or DOCX, up to 10 MB</p>
        <input type="file" accept=".pdf,.docx" onChange={e => setFile(e.target.files?.[0] || null)} />
        {error && <div className="form-error">{error}</div>}
        <button className="primary-btn" disabled={!file || busy}>{busy ? 'Analyzing...' : 'Upload and extract'} <ChevronRight size={17}/></button>
      </form>
      <div className="resume-list"><h3>Uploaded resumes</h3>{resumes.length ? resumes.map(r => <article key={r.id}><div><strong>{r.filename}</strong><small>{r.parsed?.skills?.length || 0} skills identified</small></div><button className="icon-btn danger" onClick={() => remove(r.id)}><X /></button></article>) : <Empty text="No resume uploaded yet." />}</div>
    </section>
  </>
}

function JobsPage({ mode }: { mode: 'all' | 'recommended' }) {
  const [jobs, setJobs] = useState<any[]>([])
  const [q, setQ] = useState('')
  useEffect(() => { api.get(mode === 'recommended' ? '/recommendations' : '/jobs', { params: mode === 'all' ? { q } : {} }).then(r => setJobs(r.data)).catch(() => setJobs([])) }, [mode, q])
  async function save(jobId:number) { await api.post('/saved-jobs', { job_id: jobId }) }
  return <>
    <PageTitle eyebrow={mode === 'recommended' ? 'Ranked for your profile' : 'Demonstration jobs'} title={mode === 'recommended' ? 'Recommended Jobs' : 'Explore Jobs'} />
    {mode === 'all' && <div className="toolbar"><div className="search-box"><Search size={17}/><input placeholder="Search title, company or skill" value={q} onChange={e => setQ(e.target.value)} /></div></div>}
    <section className="job-list">{jobs.length ? jobs.map(job => <article className="job-card" key={job.id || job.job_id}><div className="job-main"><span className="job-company">{job.company}</span><h3>{job.title}</h3><p>{job.location} · {job.category}</p><small>Demonstration record — not a verified live vacancy</small>{job.explanation && <p className="match-copy">{job.explanation}</p>}</div><div className="job-side">{mode === 'recommended' && <div className="match-score"><strong>{job.overall}</strong><span>match</span></div>}<button className="secondary-btn" onClick={() => save(job.id || job.job_id)}><Save size={16}/> Save</button></div></article>) : <Empty text="Upload a resume for recommendations, or adjust the search." />}</section>
  </>
}

function SkillGapPage() {
  const [gaps, setGaps] = useState<any[]>([])
  useEffect(() => { api.get('/skill-gaps').then(r => setGaps(r.data)).catch(() => {}) }, [])
  return <><PageTitle eyebrow="Learning roadmap" title="Skill Gap" /><section className="gap-list">{gaps.length ? gaps.map(g => <article className="panel" key={g.job_id}><h3>{g.job_title}</h3><div className="tag-list"><b>Matched</b>{g.matching.map((x:string) => <span className="tag match" key={x}>{x}</span>)}</div><div className="tag-list"><b>Missing mandatory</b>{g.missing_mandatory.map((x:string) => <span className="tag missing" key={x}>{x}</span>)}</div><h4>Suggested practical projects</h4>{g.suggested_projects.map((x:string) => <p className="roadmap-item" key={x}>{x}</p>)}</article>) : <Empty text="Upload a resume to generate skill-gap reports." />}</section></>
}

function SimpleListPage({ kind }: { kind:'saved'|'applications'|'analytics' }) {
  const [items,setItems]=useState<any[]>([])
  useEffect(()=>{ if(kind==='saved'||kind==='applications') api.get(kind==='saved'?'/saved-jobs':'/applications').then(r=>setItems(r.data)).catch(()=>{}) },[kind])
  if(kind==='analytics') return <><PageTitle eyebrow="Actual database metrics" title="Analytics"/><AnalyticsPage/></>
  return <><PageTitle eyebrow="Workspace" title={kind==='saved'?'Saved Jobs':'Applications'} /><section className="simple-list">{items.length?items.map((x,i)=><article className="panel" key={x.id||i}><h3>{x.title||x.job}</h3>{x.location&&<p>{x.location}</p>}{x.status&&<span className="status">{x.status}</span>}</article>):<Empty text={kind==='saved'?'No jobs saved yet.':'No applications tracked yet.'}/>}</section></>
}

type Preferences = {
  targetRole: string
  experienceLevel: string
  preferredLocation: string
  workArrangement: string
}

function SettingsPage({ user }: { user: User }) {
  const storageKey = `jobcompass-preferences-${user.id}`
  const [preferences, setPreferences] = useState<Preferences>(() => {
    const saved = localStorage.getItem(storageKey)
    return saved ? JSON.parse(saved) as Preferences : {
      targetRole: '',
      experienceLevel: 'Entry level',
      preferredLocation: '',
      workArrangement: 'Any',
    }
  })
  const [saved, setSaved] = useState(false)

  function update<K extends keyof Preferences>(key: K, value: Preferences[K]) {
    setPreferences(current => ({ ...current, [key]: value }))
    setSaved(false)
  }

  function savePreferences(event: FormEvent) {
    event.preventDefault()
    localStorage.setItem(storageKey, JSON.stringify(preferences))
    setSaved(true)
  }

  return <>
    <PageTitle eyebrow="Account" title="Settings" />
    <section className="settings-layout">
      <article className="panel account-panel">
        <CircleUserRound size={24} />
        <h3>Account</h3>
        <label>Name<input value={user.name} readOnly /></label>
        <label>Email<input value={user.email} readOnly /></label>
      </article>
      <form className="panel preferences-panel" onSubmit={savePreferences}>
        <h3>Career preferences</h3>
        <p>Save your job-search preferences on this browser.</p>
        <label>Target role
          <select value={preferences.targetRole} onChange={e => update('targetRole', e.target.value)}>
            <option value="">Choose a role</option>
            <option>Python Developer</option>
            <option>AI/ML Engineer</option>
            <option>Data Analyst</option>
            <option>Data Scientist</option>
            <option>Backend Developer</option>
            <option>Full Stack Developer</option>
          </select>
        </label>
        <label>Experience level
          <select value={preferences.experienceLevel} onChange={e => update('experienceLevel', e.target.value)}>
            <option>Entry level</option>
            <option>1–3 years</option>
            <option>3–5 years</option>
            <option>5+ years</option>
          </select>
        </label>
        <label>Preferred location
          <input value={preferences.preferredLocation} onChange={e => update('preferredLocation', e.target.value)} placeholder="e.g. Bengaluru or Remote" />
        </label>
        <label>Work arrangement
          <select value={preferences.workArrangement} onChange={e => update('workArrangement', e.target.value)}>
            <option>Any</option>
            <option>Remote</option>
            <option>Hybrid</option>
            <option>On-site</option>
          </select>
        </label>
        <div className="settings-actions">
          <button className="primary-btn" type="submit">Save preferences</button>
          {saved && <span role="status">Preferences saved.</span>}
        </div>
      </form>
    </section>
  </>
}

function AnalyticsPage() {
  const [data,setData]=useState<any>(null)
  useEffect(()=>{api.get('/analytics/dashboard').then(r=>setData(r.data)).catch(()=>{})},[])
  return <><section className="stats-grid"><article><span>Resumes</span><strong>{data?.total_resumes||0}</strong></article><article><span>Saved jobs</span><strong>{data?.saved_jobs||0}</strong></article><article><span>Applications</span><strong>{data?.applications||0}</strong></article><article><span>Recommended roles</span><strong>{data?.recommended_jobs||0}</strong></article></section>{data?.skill_distribution?.length?<article className="panel"><h3>Skill distribution</h3><div className="chart"><ResponsiveContainer><BarChart data={data.skill_distribution}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="name"/><YAxis/><Tooltip/><Bar dataKey="value" fill="#5958b9"/></BarChart></ResponsiveContainer></div></article>:<Empty text="No analytics are available until resume and job activity is recorded."/>}</>
}

export default function App() {
  const [user,setUser]=useState<User|null>(() => localStorage.getItem('jobcompass-token') ? {id:0,name:'Workspace',email:''}:null)
  const [resumes,setResumes]=useState<Resume[]>([])
  useEffect(()=>{ if(localStorage.getItem('jobcompass-token')) api.get('/auth/me').then(r=>setUser(r.data)).catch(()=>{localStorage.removeItem('jobcompass-token');setUser(null)}) },[])
  function logout(){localStorage.removeItem('jobcompass-token');setUser(null)}
  return <BrowserRouter>
    {!user ? <Auth onAuth={setUser}/> : <Shell user={user} onLogout={logout}>
      <Routes>
        <Route path="/" element={<Navigate to="/overview"/>}/>
        <Route path="/overview" element={<Overview resumes={resumes}/>}/>
        <Route path="/resume" element={<ResumePage onResumes={setResumes}/>}/>
        <Route path="/jobs" element={<JobsPage mode="all"/>}/>
        <Route path="/recommendations" element={<JobsPage mode="recommended"/>}/>
        <Route path="/skill-gap" element={<SkillGapPage/>}/>
        <Route path="/saved" element={<SimpleListPage kind="saved"/>}/>
        <Route path="/applications" element={<SimpleListPage kind="applications"/>}/>
        <Route path="/analytics" element={<SimpleListPage kind="analytics"/>}/>
        <Route path="/settings" element={<SettingsPage user={user}/>}/>
        <Route path="*" element={<Navigate to="/overview"/>}/>
      </Routes>
    </Shell>}
  </BrowserRouter>
}
