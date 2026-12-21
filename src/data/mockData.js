export const BRAND = { name: 'HireBuild', tagline: 'Turn your resume into a project recruiters remember.' }

export const BTN = {
  primary: 'btn-sheen focus-ring inline-flex items-center justify-center gap-2 rounded-lg px-5 py-2.5 text-sm font-semibold text-zinc-950 disabled:cursor-not-allowed disabled:opacity-40',
  ghost: 'focus-ring inline-flex items-center justify-center gap-2 rounded-lg border border-white/10 bg-white/[0.03] px-4 py-2.5 text-sm font-medium text-zinc-200 transition hover:border-white/25 hover:bg-white/[0.06]',
  icon: 'focus-ring inline-flex size-10 items-center justify-center rounded-lg text-zinc-400 transition hover:bg-white/[0.06] hover:text-zinc-50',
}

export const STEPS = [
  { id: 'resume', label: 'Resume', heading: 'Start with your resume', hint: 'Paste your resume or simply list the skills and tools you know.' },
  { id: 'goal', label: 'Goal', heading: 'Where do you want to go?', hint: 'Target role, domain, company type, and time available.' },
  { id: 'ideas', label: 'Ideas', heading: 'Pick or pitch your project', hint: 'Profile-specific ideas ranked by your skills, domain, and timeline — or build your own.' },
  { id: 'blueprint', label: 'Blueprint', heading: 'Your project blueprint', hint: 'A full build plan you can export and keep refining.' },
]

export const ROLES = ['Full-Stack Developer', 'Frontend Developer', 'Backend Developer', 'Data Scientist', 'Data Analysis', 'ML Engineer', 'Mobile Developer', 'Researcher (AI / ML)', 'DevOps / Cloud Engineer', 'Cybersecurity', 'Other']
export const DOMAINS = ['FinTech', 'Healthcare', 'Cybersecurity & Trust', 'EdTech', 'Civic & Urban Tech', 'E-Commerce & Consumer', 'Climate & Energy', 'Developer Tools', 'General / Any']
export const TARGET_COMPANIES = ['Startup / Early-stage', 'Big Tech / FAANG', 'FinTech / Enterprise', 'Research Lab / Academia', 'Product-led SaaS', 'Social Impact / NGO']
export const LEVELS = ['High school', 'Diploma', 'Undergraduate', "Master's student", 'PhD / Researcher', 'Fresher / Job seeker', 'Experienced professional']
export const TIMELINES = [{ label: '2 weeks', weeks: 2 }, { label: '1 month', weeks: 4 }, { label: '2–3 months', weeks: 10 }, { label: '90 days', weeks: 13 }]

export const AUTH_FIELDS = [
  { name: 'name', label: 'Full name', type: 'text', placeholder: 'Aarav Sharma', autoComplete: 'name', modes: ['signup'] },
  { name: 'email', label: 'Email', type: 'email', placeholder: 'you@college.edu', autoComplete: 'email', modes: ['login', 'signup'] },
  { name: 'password', label: 'Password', type: 'password', placeholder: '••••••••', autoComplete: 'current-password', hint: 'At least 6 characters.', modes: ['login', 'signup'] },
]

export const AUTH_COPY = {
  login: { tab: 'Log in', title: 'Welcome back', subtitle: 'Pick up where you left off.', submit: 'Log in' },
  signup: { tab: 'Sign up', title: 'Create your account', subtitle: 'Free. Your projects and chats stay saved to your account.', submit: 'Create account' },
}

export const FORM_FIELDS = {
  resume: [
    { name: 'name', label: 'Your name', type: 'text', placeholder: 'Aarav Sharma', autoComplete: 'name', hint: 'Used to personalize your blueprint.' },
    { name: 'resume', label: 'Resume or skills', type: 'textarea', placeholder: 'e.g. B.Tech CSE, 2nd year. Python, React, SQL. Built a weather app with an API…', hint: 'Plain text is fine. At least a sentence or two.' },
  ],
  goal: [
    { name: 'role', label: 'Target role', type: 'select', options: ROLES, hint: 'The job or research area you want.' },
    { name: 'domain', label: 'Domain / industry', type: 'select', options: DOMAINS, hint: 'Tailors problems to this sector.' },
    { name: 'targetCompany', label: 'Target company type', type: 'select', options: TARGET_COMPANIES, hint: 'Shapes scale & depth.' },
    { name: 'level', label: 'Current level', type: 'select', options: LEVELS, hint: 'Sets the right difficulty.' },
    { name: 'timeline', label: 'Time available', type: 'select', options: TIMELINES.map(t => t.label), hint: 'Roughly 8–10 hours a week.' },
  ],
}

export const SAMPLE_RESUME = 'Computer Science undergraduate, 3rd year. Skills: Python, JavaScript, React, Node, SQL, Git, HTML, CSS. Coursework in data structures and databases. Built a to-do app with React and a small Flask API for a college club. Interested in data and building useful tools for students.'

export const SKILL_KEYWORDS = ['python', 'javascript', 'typescript', 'react', 'node', 'express', 'html', 'css', 'tailwind', 'sql', 'postgresql', 'mongodb', 'firebase', 'java', 'c++', 'kotlin', 'swift', 'flutter', 'django', 'flask', 'fastapi', 'pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch', 'opencv', 'nlp', 'llm', 'docker', 'kubernetes', 'aws', 'linux', 'git', 'figma', 'excel', 'tableau', 'matlab', 'powerbi', 'wireshark']

export const RUBRIC = [
  { key: 'skill', label: 'Skill match', hint: 'Uses skills you already have', weight: 0.35 },
  { key: 'role', label: 'Role relevance', hint: 'Speaks directly to your target role', weight: 0.25 },
  { key: 'feasibility', label: 'Feasibility', hint: 'Realistic for your timeline', weight: 0.2 },
  { key: 'impact', label: 'Portfolio impact', hint: 'How much it stands out to reviewers', weight: 0.2 },
]

export const BLUEPRINT_TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'features', label: 'Features' },
  { id: 'stack', label: 'Tech stack' },
  { id: 'roadmap', label: 'Roadmap' },
  { id: 'resume', label: 'Resume bullets' },
]

export const CHAT_SUGGESTIONS = ['What should I build first?', 'Which skills will I learn?', 'How do I deploy it?', 'How do I explain it in an interview?']
export const IDEAS_CHAT_SUGGESTIONS = ['Which idea is best for me?', 'Compare top 2 ideas', 'Which fits my timeline?', 'Which matches my stack?']
