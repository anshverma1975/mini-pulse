import { useCallback, useEffect, useState } from 'react'

type Issue = { key: string; summary: string; type: string; status: string; category: string; member: string; hours: number }
type Summary = {
  demo: boolean; connected: boolean; rate: number; total: number; done: number; hours: number; cost: number
  statuses: Record<string, number>
  members: { name: string; hours: number; cost: number }[]
  issues: Issue[]
  last_sync: null | { status: string; error: string | null; source: number | null; stored: number | null; at: string | null }
}

type Money = {
  loaded: boolean; revenue: number; cost: number; margin: number
  epics: { key: string | null; name: string; revenue: number; cost: number; margin: number }[]
  check: null | { matches: boolean; source_cost: number; source_revenue: number; unknown_rows: number }
}

// the hosted version has no backend, so it reads the saved JSON files
const SAVED = import.meta.env.PROD
const REPO = 'https://github.com/anshverma1975/mini-pulse'

const num = (key: string) => Number(key.split('-')[1])
const pct = (part: number, whole: number) => (whole ? Math.round((part / whole) * 100) : 0)

const rupees = (n: number) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2, minimumFractionDigits: 0 }).format(n)

async function json<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(body.detail ?? `Request failed (${response.status})`)
  return body as T
}

export default function App() {
  const [data, setData] = useState<Summary>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [person, setPerson] = useState('')
  const [type, setType] = useState('')
  const [open, setOpen] = useState(false)
  const [peek, setPeek] = useState<Issue>()
  const [money, setMoney] = useState<Money>()

  const load = useCallback(
    () => Promise.all([json<Summary>(SAVED ? '/demo/summary.json' : '/api/summary').then(setData), json<Money>(SAVED ? '/demo/finance.json' : '/api/finance').then(setMoney)])
      .catch(() => setError(SAVED ? 'Could not load the demo data. Reload the page.' : 'Cannot reach the API. Is it running on port 8000?')),
    [],
  )
  useEffect(() => { load() }, [load])

  async function sync() {
    setBusy(true)
    setError('')
    try {
      await json('/api/sync', { method: 'POST' })
      await load()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function importMoney() {
    setError('')
    try {
      setMoney(await json<Money>('/api/finance/import', { method: 'POST' }))
    } catch (e) {
      setError((e as Error).message)
    }
  }

  if (!data) return <main><p role="status">{error || 'Loading…'}</p></main>

  const run = data.last_sync
  const matched = run?.status === 'ok' && run.source === run.stored
  const all = [...data.issues].sort((a, b) => num(a.key) - num(b.key))
  const match = (i: Issue) => (!person || i.member === person) && (!type || i.type === type) && (!open || i.category !== 'done')
  const shown = all.filter(match)
  const people = data.members
    .map((m) => {
      const own = all.filter((i) => i.member === m.name)
      return { ...m, total: own.length, done: own.filter((i) => i.category === 'done').length }
    })
    .sort((a, b) => b.total - a.total)
  const widest = Math.max(1, ...people.map((p) => p.total))
  const types = [...new Set(all.map((i) => i.type))].sort()

  return (
    <main>
      <header>
        <b className="brand">mini-pulse</b>
        <nav><a href="#money">Revenue</a><a href="#people">Team</a><a href="#issues">Issues</a></nav>
        <span className="actions">
          {SAVED ? <a className="button ghost" href={REPO} aria-label="Code on GitHub" title="Code on GitHub">
              <svg width="20" height="20" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true" style={{ display: 'block' }}>
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
              </svg>
            </a> : (
            <>
              {!data.demo && <a className="button ghost" href="/api/auth/login">{data.connected ? 'Reconnect' : 'Connect Jira'}</a>}
              <button onClick={sync} disabled={busy || !data.connected}>{busy ? 'Syncing…' : 'Sync now'}</button>
            </>
          )}
        </span>
      </header>

      {(!SAVED || error) && <p role="status" className={error || (run && !matched) ? 'status bad' : 'status'}>
        {error ||
          (!run ? 'Nothing synced yet.'
            : run.status === 'failed' ? `Last sync failed, earlier data kept. ${run.error}`
            : `${data.demo ? 'Demo data' : 'Jira'} · ${run.stored} stored, ${run.source} at source · ${matched ? 'counts match' : 'counts differ'}`)}
        {!SAVED && run?.at && <span>{new Date(run.at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</span>}
      </p>}

      <section className="hero">
        <h1>{data.done}<small> of {data.total} done</small></h1>
        <p>
          {data.total - data.done} open{money?.loaded && ` · Margin ${rupees(money.margin)}`}
        </p>
      </section>

      <section aria-label="Every issue">
        <div className="map" onMouseLeave={() => setPeek(undefined)}>
          {all.map((i) => (
            <button key={i.key} className={`cell ${i.category}${match(i) ? '' : ' off'}`}
              aria-label={`${i.key}, ${i.status}: ${i.summary}`}
              onMouseEnter={() => setPeek(i)} onFocus={() => setPeek(i)} />
          ))}
        </div>
        <p className="peek">
          {peek ? <><b>{peek.key}</b> {peek.summary}</> : <><span className="cell mini done" />Done <span className="cell mini indeterminate" />In progress <span className="cell mini new" />To do</>}
        </p>
      </section>

      <section id="money">
        <h2>Cost and revenue <small>sample data</small></h2>
        {!SAVED && <button onClick={importMoney} disabled={!data.total}>{money?.loaded ? 'Re-import finance files' : 'Load sample finance files'}</button>}
        {money?.loaded && (
          <>
            {money.check && (!money.check.matches || money.check.unknown_rows > 0) && (
              <p role="status" className="status bad">
                {!money.check.matches && 'Stored figures differ from the source files. Import again.'}
                {money.check.unknown_rows > 0 && ` ${money.check.unknown_rows} rows point to issues Jira does not have`}
              </p>
            )}
            <div className="table">
              <table className="money">
                <thead><tr><th>Epic</th><th>Name</th><th>Revenue</th><th>Cost</th><th>Margin</th><th>Margin %</th></tr></thead>
                <tbody>
                  {money.epics.map((e) => (
                    <tr key={e.key ?? 'none'}>
                      <td className="mono">{e.key ?? '—'}</td><td>{e.name}</td>
                      <td>{rupees(e.revenue)}</td><td>{rupees(e.cost)}</td>
                      <td className={e.margin < 0 ? 'loss' : ''}>{rupees(e.margin)}</td>
                      <td className={e.margin < 0 ? 'loss' : ''}>{e.revenue ? `${pct(e.margin, e.revenue)}%` : '—'}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot><tr><th /><th>Total</th><th>{rupees(money.revenue)}</th><th>{rupees(money.cost)}</th><th>{rupees(money.margin)}</th><th>{pct(money.margin, money.revenue)}%</th></tr></tfoot>
              </table>
            </div>
          </>
        )}
      </section>

      <section id="people">
        <h2>Team</h2>
        {people.map((p) => (
          <button key={p.name} className="person" aria-pressed={person === p.name}
            onClick={() => setPerson(person === p.name ? '' : p.name)}>
            <span>{p.name}</span>
            <span className="track" style={{ width: `${(p.total / widest) * 100}%` }}>
              <i style={{ width: `${pct(p.done, p.total)}%` }} />
            </span>
            <span className="mono">{p.done}/{p.total}{p.hours > 0 && ` · ${p.hours} h`}</span>
          </button>
        ))}
      </section>

      <section id="issues">
        <h2>Issues <small>{shown.length}</small></h2>
        <div className="filters">
          <button aria-pressed={open} onClick={() => setOpen(!open)}>Open only</button>
          {types.map((t) => (
            <button key={t} aria-pressed={type === t} onClick={() => setType(type === t ? '' : t)}>{t}</button>
          ))}
          {person && <button aria-pressed="true" onClick={() => setPerson('')}>{person} ✕</button>}
        </div>
        <div className="table">
          <table>
            <thead><tr><th>Key</th><th>Summary</th><th>Type</th><th>Status</th><th>Member</th></tr></thead>
            <tbody>
              {shown.map((i) => (
                <tr key={i.key}>
                  <td className="mono">{i.key}</td><td>{i.summary}</td><td>{i.type}</td>
                  <td><span className={`cell mini ${i.category}`} />{i.status}</td><td>{i.member}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!shown.length && <p>No issues match these filters.</p>}
        </div>
      </section>
    </main>
  )
}
