
import { useEffect, useState } from 'react'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000'
).replace(/\/+$/, '')

function Header() {
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    let active = true
    let checking = false

    const checkBackend = async () => {
      if (checking) return
      checking = true

      try {
        const response = await fetch(
          `${API_BASE_URL}/health`,
          { signal: AbortSignal.timeout(5000) }
        )

        if (active) {
          setStatus(response.ok ? 'online' : 'offline')
        }
      } catch {
        if (active) {
          setStatus('offline')
        }
      } finally {
        checking = false
      }
    }

    checkBackend()

    const interval = setInterval(checkBackend, 10000)

    return () => {
      active = false
      clearInterval(interval)
    }
  }, [])

  const statusConfig = {
    checking: {
      label: 'Checking API...',
      color: '#facc15',
    },
    online: {
      label: 'API Online',
      color: '#4ade80',
    },
    offline: {
      label: 'API Offline',
      color: '#ef4444',
    },
  }

  return (
    <header className="header">
      <h2>Crop Intelligence Dashboard</h2>

      <span style={{ color: statusConfig[status].color }}>
        ● {statusConfig[status].label}
      </span>
    </header>
  )
}

export default Header