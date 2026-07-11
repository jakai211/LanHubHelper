import { useState } from 'react'
import logoImg from './assets/craft-logo.png'
import './App.css'

const navItems = [
  { key: 'servers', label: 'Server', icon: '▣' },
  { key: 'options', label: 'Options', icon: '⚙' },
  { key: 'console', label: 'Console', icon: '⌘' },
  { key: 'players-backups', label: 'Players & Backups', icon: '👥' },
  { key: 'connect2me', label: 'Connect2Me', icon: '🔗' },
]

const serverStats = [
  { label: 'RAM', value: '4.0 GB / 8 GB' },
  { label: 'CPU', value: '24%' },
  { label: 'Players', value: '7 / 20' },
  { label: 'Uptime', value: '18h 22m' },
]

const worldSettings = [
  { label: 'World name', value: 'world' },
  { label: 'Difficulty', value: 'Normal' },
  { label: 'Game mode', value: 'Survival' },
  { label: 'Allow cheats', value: 'Off' },
]

const serverProperties = [
  { label: 'Server port', value: '25565' },
  { label: 'Max players', value: '20' },
  { label: 'Online mode', value: 'False' },
  { label: 'Enable query', value: 'True' },
]

const consoleLines = [
  '[12:04:04] Starting server...',
  '[12:04:10] Loaded 8 chunks.',
  '[12:04:24] World ready for players.',
  '[12:05:10] Player joined: Alex',
]

const logLines = [
  '[12:00:01] Server process started',
  '[12:00:12] Loaded plugin config',
  '[12:02:42] Saved world data',
]

const playerRows = [
  { name: 'Alex', status: 'Online', ping: '24ms' },
  { name: 'Mia', status: 'Online', ping: '31ms' },
  { name: 'Noah', status: 'AFK', ping: '41ms' },
]

const backupRows = [
  { name: 'Survival-01-2026-07-10', time: '07/10 22:30', size: '1.8 GB' },
  { name: 'Survival-01-2026-07-09', time: '07/09 18:15', size: '540 MB' },
  { name: 'Survival-01-2026-07-08', time: '07/08 11:40', size: '2.4 GB' },
]

function App() {
  const [activePage, setActivePage] = useState('servers')
  const [selectedServer, setSelectedServer] = useState('Survival-01')

  const renderPage = () => {
    switch (activePage) {
      case 'options':
        return (
          <div className="content-stack">
            <section className="panel">
              <div className="panel-header">
                <div>
                  <h3>Server options</h3>
                </div>
              </div>

              <details className="collapsible" open>
                <summary>World settings</summary>
                <div className="form-grid">
                  {worldSettings.map((item) => (
                    <label key={item.label}>
                      {item.label}
                      <input defaultValue={item.value} />
                    </label>
                  ))}
                </div>
              </details>

              <details className="collapsible" open>
                <summary>Server properties</summary>
                <div className="form-grid">
                  {serverProperties.map((item) => (
                    <label key={item.label}>
                      {item.label}
                      <input defaultValue={item.value} />
                    </label>
                  ))}
                </div>
              </details>
            </section>
          </div>
        )
      case 'console':
        return (
          <div className="content-stack">
            <section className="panel">
              <div className="panel-header">
                <div>
                  <h3>{selectedServer} console</h3>
                </div>
                <div className="button-row compact">
                  <button type="button" className="secondary-btn">Start</button>
                  <button type="button" className="secondary-btn">Stop</button>
                  <button type="button" className="primary-btn">Restart</button>
                </div>
              </div>
              <div className="content-grid console-grid">
                <div>
                  <h4>Console</h4>
                  <div className="terminal">
                    {consoleLines.map((line) => (
                      <p key={line}>{line}</p>
                    ))}
                  </div>
                </div>
                <div>
                  <h4>Log</h4>
                  <div className="terminal small">
                    {logLines.map((line) => (
                      <p key={line}>{line}</p>
                    ))}
                  </div>
                </div>
              </div>
            </section>
          </div>
        )
      case 'players-backups':
        return (
          <div className="content-stack">
            <div className="content-grid">
              <section className="panel">
                <div className="panel-header">
                  <div>
                    <p className="eyebrow">Live data</p>
                    <h3>Players</h3>
                  </div>
                  <button type="button" className="primary-btn">Kick selected</button>
                </div>
                <div className="table-list">
                  {playerRows.map((player) => (
                    <div key={player.name} className="table-row player-row">
                      <span>{player.name}</span>
                      <span>{player.status}</span>
                      <strong>{player.ping}</strong>
                    </div>
                  ))}
                </div>
              </section>

              <section className="panel">
                <div className="panel-header">
                  <div>
                    <p className="eyebrow">Backups</p>
                    <h3>Backup history</h3>
                  </div>
                  <button type="button" className="primary-btn">Create backup</button>
                </div>
                <div className="table-list">
                  {backupRows.map((row) => (
                    <div key={row.name} className="table-row">
                      <span>{row.name}</span>
                      <span>{row.time}</span>
                      <strong>{row.size}</strong>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          </div>
        )
      case 'connect2me':
        return (
          <div className="content-stack">
            <section className="panel">
              <div className="panel-header">
                <div>
                  <h3>Connect2Me</h3>
                </div>
              </div>
              <div className="info-card connect-card">
                <h4>How to let people join</h4>
                <ol className="step-list">
                  <li>Open your router settings and find the port forwarding section.</li>
                  <li>Forward TCP and UDP port <strong>25565</strong> to your PC&apos;s local IP address.</li>
                  <li>Make sure the PC running the server has a static local IP.</li>
                  <li>Share your public IP and port with friends so they can connect.</li>
                  <li>If you use a different port in your server files, replace <strong>25565</strong> with that value.</li>
                </ol>
              </div>
            </section>
          </div>
        )
      default:
        return (
          <div className="content-stack">
            <section className="panel server-overview-card">
              <div className="panel-header">
                <div>
                  <p className="eyebrow">Main server view</p>
                  <h3>{selectedServer}</h3>
                </div>
                <div className="button-row compact">
                  <button type="button" className="secondary-btn">Start</button>
                  <button type="button" className="secondary-btn">Stop</button>
                  <button type="button" className="primary-btn">Restart</button>
                </div>
              </div>

              <div className="server-overview">
                <div className="server-status-card">
                  <span className="status-pill running">Running</span>
                  <h4>Server status</h4>
                  <p>Type: Paper · Version 1.21.1</p>
                  <p>IP: play.lanhub.local:25565</p>
                  <p>Port: 25565</p>
                </div>

                <div className="stats-grid">
                  {serverStats.map((stat) => (
                    <article key={stat.label} className="stat-card">
                      <strong>{stat.value}</strong>
                      <span>{stat.label}</span>
                    </article>
                  ))}
                </div>
              </div>
            </section>

            <section className="panel">
              <div className="panel-header">
                <div>
                  <h3>Server controls</h3>
                </div>
              </div>
              <div className="button-row">
                <button type="button" className="primary-btn">Start server</button>
                <button type="button" className="secondary-btn">Stop server</button>
                <button type="button" className="secondary-btn">Restart server</button>
              </div>
            </section>
          </div>
        )
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <img src={logoImg} alt="Craft Manager Logo" className="brand-logo" />
          <div>
            <h1>J-Ka1CraftManager</h1>
            <p>Server Manager</p>
          </div>
        </div>

        <nav className="nav-list">
          {navItems.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`nav-item ${activePage === item.key ? 'active' : ''}`}
              onClick={() => setActivePage(item.key)}
            >
              <span>{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-card">
          <p className="eyebrow">Current focus</p>
          <h3>{selectedServer}</h3>
          <p>Use this template as the foundation for your full server-manager experience.</p>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div>
            <h2>{navItems.find((item) => item.key === activePage)?.label || 'Server'}</h2>
          </div>
          <button type="button" className="ghost-btn">+ New server</button>
        </header>

        {renderPage()}
      </main>
    </div>
  )
}

export default App
