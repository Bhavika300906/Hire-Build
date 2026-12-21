import { useState } from 'react'
import { Moon, Sun } from 'lucide-react'
import { BTN } from '../data/mockData'

const STORAGE_KEY = 'hirebuild-theme'
const THEME_COLORS = { light: '#f6f6f7', dark: '#09090b' }

const currentTheme = () => (document.documentElement.classList.contains('light') ? 'light' : 'dark')

export default function ThemeToggle({ className = '' }) {
  const [theme, setTheme] = useState(currentTheme)
  const isLight = theme === 'light'

  const toggle = () => {
    const next = isLight ? 'dark' : 'light'
    document.documentElement.classList.toggle('light', next === 'light')
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', THEME_COLORS[next])
    try { localStorage.setItem(STORAGE_KEY, next) } catch {}
    setTheme(next)
  }

  const Icon = isLight ? Moon : Sun
  return (
    <button type="button" onClick={toggle} className={`${BTN.icon} ${className}`} aria-label={isLight ? 'Switch to dark theme' : 'Switch to light theme'} title={isLight ? 'Dark theme' : 'Light theme'}>
      <Icon className="size-5" aria-hidden="true" />
    </button>
  )
}
