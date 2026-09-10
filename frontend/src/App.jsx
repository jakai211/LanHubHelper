import { useEffect, useRef, useState } from 'react'
import logoImg from './assets/craft-logo.png'
import './App.css'
import CreateServer from './CreateServer'

const navItems = [
  { key: 'servers', label: 'Server', icon: '▣' },
  { key: 'options', label: 'Options', icon: '⚙' },
  { key: 'console', label: 'Console', icon: '⌘' },
  { key: 'players-backups', label: 'Players & Backups', icon: '👥' },
  { key: 'connect2me', label: 'Connect2Me', icon: '🔗' },
]
const defaults = { name: 'My Minecraft server', folder: '', jar: 'server.jar', java: 'java', memory_mb: 2048 }

function App() {
  const [activePage, setActivePage] = useState('servers')
  const [server, setServer] = useState(null)
  const [connected, setConnected] = useState(false)
  const [draft, setDraft] = useState(defaults)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [agreed, setAgreed] = useState(false)
  const initialized = useRef(false)
  const terminal = useRef(null)
  const follow = useRef(true)

  useEffect(() => {
    const events = new EventSource('/api/events')
    events.onmessage = (event) => {
      const snapshot = JSON.parse(event.data)
      setServer(snapshot)
      setConnected(true)
      if (!initialized.current) {
        setDraft(snapshot.settings || defaults)
        initialized.current = true
      }
    }
    events.onerror = () => setConnected(false)
    return () => events.close()
  }, [])

  useEffect(() => {
    if (terminal.current && follow.current) terminal.current.scrollTop = terminal.current.scrollHeight
  }, [server?.lines, activePage])

  const state = connected ? server?.state || 'stopped' : 'disconnected'
  const active = ['starting', 'running', 'stopping'].includes(state)
  const selectedServer = server?.settings?.name || 'No server configured'

  async function request(path, method = 'POST', body) {
    setBusy(path)
    setError('')
    setNotice('')
    try {
      const response = await fetch(`/api/${path}`, {
        method,
        headers: { 'Content-Type': 'application/json', 'X-LanHub-Client': 'gui' },
        ...(body ? { body: JSON.stringify(body) } : {}),
      })
      const result = await response.json()
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Check the setup fields and try again.')
      setServer(result)
      if (path === 'settings') {
        setDraft(result.settings)
        setNotice('Server setup saved. You can now start it from the Server tab.')
      }
      if (path === 'create') {
        setDraft(result.settings)
        setAgreed(false)
        setActivePage('servers')
        setNotice('Vanilla server created. Review and accept the EULA below, then Start will generate your new world.')
      }
      if (path === 'eula') {
        setAgreed(false)
        setNotice('EULA accepted for this server. You can now start it.')
      }
    } catch (err) {
      setError(err instanceof TypeError ? 'Cannot reach the backend. Make sure it is running.' : err.message)
    } finally {
      setBusy('')
    }
  }

  const controls = (
    <div className="button-row compact">
      <button className="primary-btn" disabled={!connected || !server?.settings || active || !!busy || (server?.settings?.minecraft_version && !server?.eula_accepted)} onClick={() => request('server/start')}>Start</button>
      <button className="secondary-btn" disabled={!connected || !['starting', 'running'].includes(state) || !!busy} onClick={() => request('server/stop')}>Stop</button>
      <button className="secondary-btn" disabled={!connected || state !== 'running' || !!busy} onClick={() => request('server/restart')}>Restart</button>
    </div>
  )

  function setup() {
    return <section className="panel">
      <div className="panel-header"><h3>Server setup</h3></div>
      <p>Connect an existing Java Edition vanilla server. Use a dedicated server folder, not your Minecraft installation or single-player saves folder.</p>
      <form onSubmit={(event) => { event.preventDefault(); request('settings', 'PUT', draft) }}>
        <fieldset disabled={!connected || active || !!busy}>
          <div className="form-grid">
            <label>Server name<input required maxLength={80} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} /></label>
            <label>Server folder<input required placeholder="C:\Minecraft\MyServer" value={draft.folder} onChange={(e) => setDraft({ ...draft, folder: e.target.value })} /></label>
            <label>Server JAR filename<input required placeholder="server.jar" value={draft.jar} onChange={(e) => setDraft({ ...draft, jar: e.target.value })} /></label>
            <label>Java executable<input required placeholder="java or full path to java.exe" value={draft.java} onChange={(e) => setDraft({ ...draft, java: e.target.value })} /></label>
            <label>Maximum memory (MB)<input type="number" min="512" max="65536" step="1" required value={draft.memory_mb} onChange={(e) => setDraft({ ...draft, memory_mb: e.target.value === '' ? '' : Number(e.target.value) })} /></label>
          </div>
          <div className="button-row"><button className="primary-btn" type="submit">{busy === 'settings' ? 'Saving…' : 'Save setup'}</button></div>
        </fieldset>
      </form>
      {active && <p className="helper-text">Stop the server before changing these settings.</p>}
      <p className="helper-text">Use the Java version required by your server. Minecraft may exit on its first run to ask you to review its EULA in eula.txt. This app does not accept it for you.</p>
    </section>
  }

  function renderPage() {
    switch (activePage) {
      case 'create':
        return <CreateServer disabled={!connected || active || (!!busy && busy !== 'create')} busy={busy === 'create'} progress={server?.install} onCreate={(form) => request('create', 'POST', form)} />
      case 'options':
        return <div className="content-stack">{setup()}<section className="panel"><h3>World settings & server properties</h3><p>Editing these in the app is coming later. For now, edit server.properties in your server folder while the server is stopped.</p></section></div>
      case 'console':
        return <section className="panel">
          <div className="panel-header"><h3>{selectedServer} console</h3>{controls}</div>
          <p className="helper-text">Live output from the current manager session. Showing the latest 1,000 lines. Scroll up to pause automatic scrolling.</p>
          <div className="terminal live-terminal" ref={terminal} role="log" aria-label="Minecraft console" onScroll={() => { const el = terminal.current; follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40 }}>
            {server?.lines?.length ? server.lines.map((line, index) => <p key={index}>{line}</p>) : <p>No output yet. Start a configured server to see its console.</p>}
          </div>
        </section>
      case 'players-backups':
        return <div className="content-grid"><section className="panel"><h3>Players</h3><p>Player tracking is not connected yet.</p></section><section className="panel"><h3>Backups</h3><p>Backup creation and restore are not implemented yet.</p></section></div>
      case 'connect2me':
        return <section className="panel"><h3>Connect2Me</h3><div className="info-card connect-card"><h4>Test on this PC first</h4><p>Once the server shows Running, open the matching Minecraft Java Edition version, choose Multiplayer → Direct Connection, and enter localhost:25565. If you changed server-port in server.properties, use that port instead.</p><p className="helper-text">Joining from another PC depends on your network and firewall. Campus Wi-Fi may block connections between devices. Remote access setup is not part of this first version.</p></div></section>
      default: {
        const seconds = server?.uptime_seconds || 0
        const stats = [
          ['RAM used by Java', connected && server?.memory_mb != null ? `${server.memory_mb} MB` : '—'],
          ['CPU used by Java', connected && server?.cpu_percent != null ? `${server.cpu_percent}%` : '—'],
          ['Memory limit', server?.settings ? `${server.settings.memory_mb} MB` : '—'],
          ['Process uptime', connected && active ? `${Math.floor(seconds / 3600)}h ${Math.floor(seconds % 3600 / 60)}m ${seconds % 60}s` : '—'],
        ]
        return <div className="content-stack">
          <section className="panel server-overview-card">
            <div className="panel-header"><div><p className="eyebrow">Main server view</p><h3>{selectedServer}</h3></div>{controls}</div>
            <div className="server-overview">
              <div className="server-status-card"><span className={`status-pill ${state}`}>{state}</span><h4>Server status</h4><p>{server?.settings ? `JAR: ${server.settings.jar}` : 'Save a server setup below to begin.'}</p><p className="folder-path">{server?.settings?.folder}</p>{state === 'stopping' && <p>Waiting for Minecraft to save and exit. Do not close the backend.</p>}{state === 'starting' && <p>Waiting for Minecraft to finish loading. Check the Console tab for progress.</p>}</div>
              <div className="stats-grid">{stats.map(([label, value]) => <article key={label} className="stat-card"><strong>{value}</strong><span>{label}</span></article>)}</div>
            </div>
          </section>
          {!server?.settings ? <CreateServer disabled={!connected || active || (!!busy && busy !== 'create')} busy={busy === 'create'} progress={server?.install} onCreate={(form) => request('create', 'POST', form)} /> : <section className="panel"><h3>Ready to start</h3><p>Start the server, watch its Console tab, then join from Minecraft on this PC. Stop asks Minecraft to save the world and exit cleanly.</p><div className="button-row"><button className="secondary-btn" onClick={() => setActivePage('console')}>Open console</button><button className="secondary-btn" onClick={() => setActivePage('options')}>Edit setup</button></div></section>}
        </div>
      }
    }
  }

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><img src={logoImg} alt="Craft Manager Logo" className="brand-logo" /><div><h1>J-Ka1CraftManager</h1><p>Server Manager</p></div></div>
      <nav className="nav-list">{navItems.map((item) => <button key={item.key} type="button" className={`nav-item ${activePage === item.key ? 'active' : ''}`} onClick={() => setActivePage(item.key)}><span>{item.icon}</span><span>{item.label}</span></button>)}</nav>
      <div className="sidebar-card"><p className="eyebrow">Current server</p><h3>{selectedServer}</h3><p>{connected ? 'Backend connected' : 'Backend disconnected'}</p></div>
    </aside>
    <main className="main-panel">
      <header className="topbar"><h2>{activePage === 'create' ? 'Create server' : navItems.find((item) => item.key === activePage)?.label}</h2><button type="button" className="ghost-btn" disabled={active || !!busy} onClick={() => setActivePage('create')}>+ Create server</button></header>
      {!connected && <p className="notice warning" role="status">Connecting to the local backend… Start it with the project launcher if it is not running.</p>}
      {(error || server?.error) && <p className="notice error" role="alert">{error || server.error}</p>}
      {notice && <p className="notice" role="status">{notice}</p>}
      {server?.install?.warning && <p className="notice warning">{server.install.warning}</p>}
      {server?.settings?.minecraft_version && !server?.eula_accepted && <section className="panel"><h3>Before the first start</h3><p>Read the <a href="https://aka.ms/MinecraftEULA" target="_blank" rel="noreferrer">Minecraft EULA</a>. Accepting below saves your choice for this server.</p><label className="agreement"><input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />I have read and agree to the Minecraft EULA.</label><button className="primary-btn" disabled={!agreed || !connected || !!busy || active} onClick={() => request('eula', 'POST', { accepted: true })}>Accept EULA</button></section>}
      {busy && <p role="status">{busy === 'server/restart' ? 'Waiting for a clean stop before restarting…' : 'Working…'}</p>}
      {renderPage()}
    </main>
  </div>
}
export default App
