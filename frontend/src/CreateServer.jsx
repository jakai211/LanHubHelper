import { useEffect, useState } from 'react'

export default function CreateServer({ disabled, busy, progress, onCreate }) {
  const [versions, setVersions] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [retry, setRetry] = useState(0)
  const [checking, setChecking] = useState(false)
  const [requirements, setRequirements] = useState(null)
  const [checkError, setCheckError] = useState('')
  const [form, setForm] = useState({ name: 'My Minecraft server', version: '', folder: '', memory_mb: 2048, java: 'java' })
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError('')
    fetch('/api/versions', { signal: controller.signal })
      .then(async (response) => {
        const data = await response.json()
        if (!response.ok) throw new Error(data.detail || 'Could not load Minecraft versions.')
        setVersions(data.versions)
        setForm((current) => ({ ...current, version: current.version || data.latest, folder: current.folder || data.default_folder }))
      })
      .catch((err) => { if (err.name !== 'AbortError') setError('Could not load versions. Check that the backend and internet connection are available, then retry.') })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [retry])

  const update = (key, value) => {
    setForm((current) => ({ ...current, [key]: value }))
    setRequirements(null)
    setCheckError('')
  }
  async function checkRequirements() {
    setChecking(true)
    setCheckError('')
    setRequirements(null)
    try {
      const response = await fetch('/api/requirements', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-LanHub-Client': 'gui' }, body: JSON.stringify(form) })
      const data = await response.json()
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Fill in all setup fields with valid values first.')
      setRequirements(data)
    } catch (err) {
      setCheckError(err instanceof TypeError ? 'Could not reach the backend. Reconnect and try again.' : err.message)
    } finally {
      setChecking(false)
    }
  }
  const checks = requirements?.checks || [
    { key: 'version', label: 'Minecraft version', ok: null, detail: 'Not checked yet.' },
    { key: 'java', label: 'Java', ok: null, detail: 'Not checked yet.' },
    { key: 'folder', label: 'New server folder', ok: null, detail: 'Not checked yet.' },
    { key: 'memory', label: 'Memory allowance', ok: null, detail: 'Not checked yet.' },
  ]
  return <section className="panel">
    <div className="panel-header"><div><p className="eyebrow">Fresh world · Java Edition</p><h3>Create vanilla server</h3></div></div>
    <p>Choose a version. The app downloads the official server into a new folder. Your fresh world will be generated when you first start it.</p>
    {loading && <p className="helper-text" role="status">Loading Minecraft releases…</p>}
    {error && <div className="notice error" role="alert">{error} <button className="secondary-btn" onClick={() => setRetry(retry + 1)}>Retry</button></div>}
    <form onSubmit={(event) => { event.preventDefault(); onCreate(form) }}>
      <fieldset disabled={disabled || busy || checking}>
        <div className="form-grid">
          <label>Server name<input required maxLength={80} value={form.name} onChange={(e) => update('name', e.target.value)} /></label>
          <label>Minecraft version<select required value={form.version} onChange={(e) => update('version', e.target.value)}><option value="">Choose a release</option>{versions.map((version) => <option key={version} value={version}>{version}</option>)}</select></label>
          <label>New server folder<input required value={form.folder} onChange={(e) => update('folder', e.target.value)} /></label>
          <label>Maximum memory (MB)<input required type="number" min="512" max="65536" value={form.memory_mb} onChange={(e) => update('memory_mb', e.target.value === '' ? '' : Number(e.target.value))} /></label>
        </div>
        <details className="collapsible"><summary>Advanced</summary><label>Java executable<input required value={form.java} onChange={(e) => update('java', e.target.value)} /></label><p className="helper-text">Java is checked before downloading. If the selected release needs another Java version, install it and enter its java.exe path here.</p></details>
        <p className="helper-text">Use a new folder inside an existing location. Existing folders are never overwritten. Only one server is managed at a time; creating another switches the active setup and keeps the old folder.</p>
        <div className="requirements" aria-live="polite"><h4>Requirements</h4>{checks.map((check) => <div className="requirement-row" key={check.key}><span className={`requirement-icon ${check.ok === true ? 'pass' : check.ok === false ? 'fail' : 'pending'}`} aria-label={check.ok === true ? 'Passed' : check.ok === false ? 'Failed' : 'Not checked'}>{check.ok === true ? '✓' : check.ok === false ? '✕' : '—'}</span><div><strong>{check.label}</strong><p>{check.detail}</p></div></div>)}</div>
        {checkError && <p className="notice error" role="alert">{checkError}</p>}
        <div className="button-row"><button className="secondary-btn" type="button" disabled={loading || !!error || !form.version} onClick={checkRequirements}>{checking ? 'Checking…' : 'Check requirements'}</button><button className="primary-btn" disabled={loading || !!error || !requirements?.ready} type="submit">{busy ? 'Creating server…' : 'Create server'}</button></div>
      </fieldset>
    </form>
    {busy && progress && <div className="helper-text" role="status"><p>{progress.message}</p>{progress.percent != null && <progress max="100" value={progress.percent} aria-label="Server download progress" />}</div>}
    <p className="helper-text">Modded servers and existing world imports are planned for later.</p>
  </section>
}
