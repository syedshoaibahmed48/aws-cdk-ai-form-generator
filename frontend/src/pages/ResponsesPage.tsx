import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getForm, listResponses } from '../api'
import type { FormField, FormResponse, StoredForm } from '../types'

const SUBMITTED_COLUMN = 'submittedAt'

function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function answerText(value: unknown): string {
  if (Array.isArray(value)) return value.join('; ')
  return value == null ? '' : String(value)
}

function csvCell(value: string): string {
  return `"${value.replaceAll('"', '""')}"`
}

export default function ResponsesPage() {
  const { id = '' } = useParams()
  const [form, setForm] = useState<StoredForm | null>(null)
  const [responses, setResponses] = useState<FormResponse[]>([])
  const [loading, setLoading] = useState(true)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const [visibleColumns, setVisibleColumns] = useState<string[]>([])
  const [loadedId, setLoadedId] = useState('')
  const [loadedAt, setLoadedAt] = useState(0)

  useEffect(() => {
    let active = true
    void Promise.all([getForm(id), listResponses(id)])
      .then(([loadedForm, loadedResponses]) => {
        if (!active) return
        setForm(loadedForm)
        setResponses(loadedResponses)
        setLoadedId(id)
        setLoadedAt(Date.now())
        setNotFound(false)
        setError('')
        setVisibleColumns([
          ...loadedForm.definition.fields.slice(0, 4).map((field) => field.id),
          SUBMITTED_COLUMN,
        ])
      })
      .catch((reason: unknown) => {
        if (!active) return
        if (reason instanceof Error && reason.message === 'Form not found.') {
          setNotFound(true)
        } else {
          setError('Could not load responses. Please try again.')
        }
        setLoadedId(id)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [id])

  const latestResponse = responses[0]
  const lastDayCount = responses.filter(
    (response) => {
      const submittedAt = Date.parse(response.submittedAt)
      return submittedAt <= loadedAt && submittedAt >= loadedAt - 24 * 60 * 60 * 1000
    },
  ).length

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(`${window.location.origin}/form/${id}`)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch {
      setError('Could not copy the form link.')
    }
  }

  function toggleColumn(column: string, checked: boolean) {
    setVisibleColumns((current) =>
      checked
        ? [...current, column]
        : current.filter((value) => value !== column),
    )
  }

  function downloadCsv() {
    if (!form) return
    const columns = form.definition.fields.filter((field) =>
      visibleColumns.includes(field.id),
    )
    const headings = [
      ...columns.map((field) => field.label),
      ...(visibleColumns.includes(SUBMITTED_COLUMN) ? ['Submitted at'] : []),
    ]
    const rows = responses.map((response) => [
      ...columns.map((field) => answerText(response.answers[field.id])),
      ...(visibleColumns.includes(SUBMITTED_COLUMN)
        ? [formatDateTime(response.submittedAt)]
        : []),
    ])
    const csv = [headings, ...rows]
      .map((row) => row.map(csvCell).join(','))
      .join('\r\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `${form.definition.title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-responses.csv`
    link.click()
    URL.revokeObjectURL(url)
  }

  if (loading || loadedId !== id) {
    return <main className="page-shell"><p className="loading-state">Loading responses...</p></main>
  }
  if (notFound) {
    return (
      <main className="page-shell">
        <Link className="back-link" to="/forms">← Back to forms</Link>
        <section className="card empty-state">
          <h1>Form not found</h1>
          <p className="muted">This form may have been deleted.</p>
        </section>
      </main>
    )
  }
  if (!form) {
    return <main className="page-shell"><p className="field-error" role="alert">{error || 'Could not load the form.'}</p></main>
  }

  return (
    <main className="page-shell">
      <Link className="back-link" to="/forms">← Back to forms</Link>
      <div className="page-title-row response-page-title">
        <div>
          <p className="eyebrow">FORM RESPONSES</p>
          <h1>{form.definition.title}</h1>
        </div>
        <button className="button button-secondary" onClick={() => void copyLink()} type="button">
          {copied ? 'Copied' : 'Copy link'}
        </button>
      </div>
      {error && <p className="field-error page-error" role="alert">{error}</p>}

      <section className="summary-grid" aria-label="Response summary">
        <article className="card summary-card">
          <p className="eyebrow">TOTAL RESPONSES</p>
          <strong className="summary-value">{responses.length}</strong>
        </article>
        <article className="card summary-card">
          <p className="eyebrow">LAST 24 HOURS</p>
          <strong className="summary-value">{lastDayCount}</strong>
        </article>
        <article className="card summary-card">
          <p className="eyebrow">LATEST RESPONSE</p>
          <strong className="summary-latest">
            {latestResponse ? formatDateTime(latestResponse.submittedAt) : '—'}
          </strong>
        </article>
      </section>

      {responses.length === 0 ? (
        <section className="card empty-state">
          <h2>No responses yet</h2>
          <p className="muted">Responses to this form will appear here.</p>
        </section>
      ) : (
        <>
          <section className="analytics-section">
            <div className="section-heading">
              <p className="eyebrow">RESPONSE SUMMARY</p>
              <h2>What people answered</h2>
            </div>
            <div className="breakdown-grid">
              {form.definition.fields
                .filter((field) => ['select', 'radio', 'checkbox'].includes(field.type))
                .map((field) => (
                  <ChoiceBreakdown field={field} key={field.id} responses={responses} />
                ))}
              {form.definition.fields
                .filter((field) => field.type === 'number')
                .map((field) => (
                  <NumberBreakdown field={field} key={field.id} responses={responses} />
                ))}
            </div>
          </section>
          <section className="responses-section">
            <div className="page-title-row section-title-row">
              <div>
                <p className="eyebrow">SUBMISSIONS</p>
                <h2>All responses</h2>
              </div>
              <button className="button button-primary" onClick={downloadCsv} type="button">
                Download CSV
              </button>
            </div>
            <div className="column-picker card">
              <span className="column-picker-label">Visible columns</span>
              {form.definition.fields.map((field) => (
                <label key={field.id}>
                  <input
                    checked={visibleColumns.includes(field.id)}
                    onChange={(event) => toggleColumn(field.id, event.target.checked)}
                    type="checkbox"
                  />
                  {field.label}
                </label>
              ))}
              <label>
                <input
                  checked={visibleColumns.includes(SUBMITTED_COLUMN)}
                  onChange={(event) => toggleColumn(SUBMITTED_COLUMN, event.target.checked)}
                  type="checkbox"
                />
                Submitted at
              </label>
            </div>
            <div className="table-scroll card response-table-card">
              <table className="data-table response-table">
                <thead>
                  <tr>
                    {form.definition.fields
                      .filter((field) => visibleColumns.includes(field.id))
                      .map((field) => <th key={field.id}>{field.label}</th>)}
                    {visibleColumns.includes(SUBMITTED_COLUMN) && <th>Submitted at</th>}
                  </tr>
                </thead>
                <tbody>
                  {responses.map((response) => (
                    <tr key={response.id}>
                      {form.definition.fields
                        .filter((field) => visibleColumns.includes(field.id))
                        .map((field) => (
                          <td key={field.id}>{answerText(response.answers[field.id]) || '—'}</td>
                        ))}
                      {visibleColumns.includes(SUBMITTED_COLUMN) && (
                        <td>{formatDateTime(response.submittedAt)}</td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </main>
  )
}

function ChoiceBreakdown({
  field,
  responses,
}: {
  field: FormField
  responses: FormResponse[]
}) {
  const counts = (field.options ?? []).map((option) => ({
    option,
    count: responses.filter((response) => {
      const answer = response.answers[field.id]
      return Array.isArray(answer) ? answer.includes(option) : answer === option
    }).length,
  }))
  return (
    <article className="card breakdown-card">
      <p className="eyebrow">{field.type.toUpperCase()}</p>
      <h3>{field.label}</h3>
      <div className="breakdown-options">
        {counts.map(({ option, count }) => (
          <div className="breakdown-option" key={option}>
            <div className="breakdown-label">
              <span>{option}</span>
              <span className="mono-number">{count}</span>
            </div>
            <div className="bar-track">
              <span style={{ width: `${responses.length ? (count / responses.length) * 100 : 0}%` }} />
            </div>
          </div>
        ))}
      </div>
    </article>
  )
}

function NumberBreakdown({
  field,
  responses,
}: {
  field: FormField
  responses: FormResponse[]
}) {
  const values = responses
    .map((response) => response.answers[field.id])
    .filter((value): value is number => typeof value === 'number')
  const average = values.length
    ? values.reduce((total, value) => total + value, 0) / values.length
    : null
  return (
    <article className="card breakdown-card">
      <p className="eyebrow">NUMBER</p>
      <h3>{field.label}</h3>
      <div className="number-stats">
        <span>Average <strong className="mono-number">{average === null ? '—' : average.toFixed(1)}</strong></span>
        <span>Min <strong className="mono-number">{values.length ? Math.min(...values) : '—'}</strong></span>
        <span>Max <strong className="mono-number">{values.length ? Math.max(...values) : '—'}</strong></span>
      </div>
    </article>
  )
}
