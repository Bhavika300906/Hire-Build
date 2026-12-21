# HireBuild

> **Turn your resume into a project recruiters remember.**

HireBuild is an AI-powered career-project generator for students, freshers, and researchers. Instead of building generic tutorial clones (like To-Do lists or Weather apps), users upload or paste their resume, define their target role, domain, company type, and timeline, and get **tailored, non-repeating project ideas**, a **scored Alignment Breakdown**, a **5-tab build blueprint**, and **persistent project memory with follow-up chat**.

---

## Features

- **Resume-to-Profile Parsing** — Upload a `.pdf`/`.txt` resume or paste raw text; extracts technical skills automatically.
- **Profile-Specific Idea Generation** — Uses the **Gemini API** with structured JSON output (`response_mime_type="application/json"`) to generate 5 tailored ideas matching your role, domain, company type, level, and timeline.
- **Non-Repeating "Generate More"** — Passes previously shown idea titles as an exclusion list so regenerated ideas stay fresh.
- **Role Readiness / Alignment Score (0–100)** — Transparent rubric scoring across 4 weighted categories:
  - Skill match (`35%`)
  - Role relevance (`25%`)
  - Feasibility (`20%`)
  - Portfolio impact (`20%`)
- **5-Tab Project Blueprint** — Generates an actionable breakdown covering **Overview**, **Features**, **Tech Stack**, **Week-by-Week Roadmap**, and **Resume Bullets**.
- **Pitch Your Own Idea** — Bring your own concept and get it scored and turned into a full blueprint.
- **Persistent History & Follow-Up Chat** — Accounts and sessions are stored in **Firestore** so users can revisit past projects and ask contextual follow-up questions.
- **Export to README** — One-click Markdown export for any generated blueprint.
- **Dark / Light Theme** — Zero-flicker theme switcher with clean CSS animations.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, Vite 8, Tailwind CSS v4, Lucide Icons |
| **Backend** | Python, Django |
| **Database** | Google Cloud Firestore (`firebase-admin`) |
| **AI Engine** | Google Gemini API (`google-genai`, structured JSON output) |
| **Resume Parsing** | `pypdf` + UTF-8 plain text fallback |
| **Auth** | JWT (`PyJWT`) + Django password hashing |

---

## Project Structure

```text
Hire-Build/
├── index.html                  # App entry & zero-flicker theme script
├── package.json                # Frontend dependencies (pnpm)
├── vite.config.js              # Vite config (port 3000)
├── src/
│   ├── App.jsx                 # App shell, Auth / Workspace switcher
│   ├── index.css               # Tailwind v4 styles & keyframe animations
│   ├── data/mockData.js        # Config arrays, steps, rubric, fallback data
│   ├── utils/helpers.js        # API & storage helper functions
│   └── components/
│       ├── AuthView.jsx        # Login / Sign up / Guest session UI
│       ├── Workspace.jsx       # Sidebar history + 4-step project wizard
│       ├── BlueprintView.jsx   # Score ring, tabbed blueprint, export, chat
│       └── ThemeToggle.jsx     # Dark / Light mode toggle
└── backend/
    ├── manage.py
    ├── requirements.txt
    ├── .env.example            # Environment variable template
    ├── config/
    │   ├── settings.py         # Django & CORS settings
    │   └── urls.py
    └── api/
        ├── firebase.py         # Firestore initialization & helpers
        ├── services.py         # Resume parser, Gemini client, scorer, chat
        ├── views.py            # REST API endpoints
        └── urls.py             # Route definitions
