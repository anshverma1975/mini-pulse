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
        <nav><a href="#money">Money</a><a href="#people">People</a><a href="#issues">Issues</a></nav>
        <span className="actions">
          {SAVED ? <a className="button ghost" href={REPO}>Code</a> : (
            <>
              {!data.demo && <a className="button ghost" href="/api/auth/login">{data.connected ? 'Reconnect' : 'Connect Jira'}</a>}
              <button onClick={sync} disabled={busy || !data.connected}>{busy ? 'Syncing…' : 'Sync now'}</button>
            </>
          )}
        </span>
      </header>

      <p role="status" className={error || (run && !matched) ? 'status bad' : 'status'}>
        {error ||
          (SAVED ? `Demo · ${data.total} made-up issues, saved from the backend · no live Jira connection`
            : !run ? 'Nothing synced yet.'
            : run.status === 'failed' ? `Last sync failed, earlier data kept. ${run.error}`
            : `${data.demo ? 'Demo data' : 'Jira'} · ${run.stored} stored, ${run.source} at source · ${matched ? 'counts match' : 'counts differ'}`)}
        {!SAVED && run?.at && <span>{new Date(run.at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</span>}
      </p>

      <section className="hero">
        <h1>{data.done}<small> of {data.total} done</small></h1>
        <p>
          {data.total - data.done} still open.{' '}
          {money?.loaded ? `Margin ${rupees(money.margin)} on sample finance figures.` : 'Load the sample finance files to see cost and revenue.'}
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
          {peek ? <><b>{peek.key}</b> {peek.summary}</> : 'One square per issue, in key order. Filled is done, striped is in progress.'}
        </p>
      </section>

      <section id="money">
        <h2>Money <small>sample figures, not real</small></h2>
        {!SAVED && <button onClick={importMoney} disabled={!data.total}>{money?.loaded ? 'Re-import finance files' : 'Load sample finance files'}</button>}
        {money?.loaded && (
          <>
            {money.check && (
              <p role="status" className={money.check.matches && !money.check.unknown_rows ? 'status' : 'status bad'}>
                {money.check.matches
                  ? `Matches the source files: cost ${rupees(money.check.source_cost)}, revenue ${rupees(money.check.source_revenue)}`
                  : 'Stored figures differ from the source files. Import again.'}
                {money.check.unknown_rows > 0 && ` · ${money.check.unknown_rows} rows point to issues Jira does not have`}
              </p>
            )}
            <div className="table">
              <table className="money">
                <thead><tr><th>Epic</th><th>Name</th><th>Revenue</th><th>Cost</th><th>Margin</th></tr></thead>
                <tbody>
                  {money.epics.map((e) => (
                    <tr key={e.key ?? 'none'}>
                      <td className="mono">{e.key ?? '—'}</td><td>{e.name}</td>
                      <td>{rupees(e.revenue)}</td><td>{rupees(e.cost)}</td>
                      <td className={e.margin < 0 ? 'loss' : ''}>{rupees(e.margin)}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot><tr><th /><th>Total</th><th>{rupees(money.revenue)}</th><th>{rupees(money.cost)}</th><th>{rupees(money.margin)}</th></tr></tfoot>
              </table>
            </div>
          </>
        )}
      </section>

      <section id="people">
        <h2>Who has what</h2>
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
