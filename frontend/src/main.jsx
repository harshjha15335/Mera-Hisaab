import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'

// Placeholder page from task A0. Lane B replaces this with the real screen.
function App() {
  const [health, setHealth] = useState('checking...')
  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then((d) => setHealth(d.ok ? 'API ok' : 'API not ok'))
      .catch(() => setHealth('API not reachable'))
  }, [])
  return (
    <main style={{ fontFamily: 'sans-serif', padding: 16, maxWidth: 480, margin: '0 auto' }}>
      <h1>Mera Hisaab</h1>
      <p>Placeholder page. The voice diary screen comes next.</p>
      <p id="health">{health}</p>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<StrictMode><App /></StrictMode>)
