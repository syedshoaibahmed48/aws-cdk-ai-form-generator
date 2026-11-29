import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { deleteForm, listForms, listResponses } from '../api'
import type { StoredForm } from '../types'

function formatDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(
    new Date(value),
  )
}

export default function FormsPage() {
  const [forms, setForms] = useState<StoredForm[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copiedId, setCopiedId] = useState('')
  const [responseCounts, setResponseCounts] = useState<Record<string, number>>({})

  async function refreshForms() {
    try {
      const results = await listForms()
      const counts = await Promise.all(
        results.map(async (form) => [form.id, (await listResponses(form.id)).length] as const),
      )
      setForms(results)
      setResponseCounts(Object.fromEntries(counts))
    } catch {
      setError('Could not load forms. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void Promise.resolve().then(refreshForms)
  }, [])

  async function copyLink(id: string) {
    try {
      await navigator.clipboard.writeText(`${window.location.origin}/form/${id}`)
      setCopiedId(id)
      window.setTimeout(() => setCopiedId(''), 1600)
    } catch {
      setError('Could not copy the form link.')
    }
  }

  async function removeForm(id: string, title: string) {
    if (!window.confirm(`Delete "${title}"?`)) return
    try {
      await deleteForm(id)
      setForms((current) => current.filter((form) => form.id !== id))
    } catch {
      setError('Could not delete the form. Please try again.')
    }
  }

  return (
    <main className="page-shell">
      <div className="page-title-row">
        <div>
          <p className="eyebrow">YOUR WORKSPACE</p>
          <h1>Forms</h1>
        </div>
        <Link className="button button-primary" to="/create">
          New form
        </Link>
      </div>
      {error && <p className="field-error page-error" role="alert">{error}</p>}
      {loading ? (
        <p className="loading-state">Loading forms...</p>
      ) : forms.length === 0 ? (
        <section className="card empty-state">
          <p className="eyebrow">GET STARTED</p>
          <h2>No forms yet</h2>
          <p className="muted">Describe the form you need to create your first one.</p>
          <Link className="button button-primary" to="/create">Create a form</Link>
        </section>
      ) : (
        <div className="table-scroll card forms-card">
          <table className="data-table forms-table">
            <thead>
              <tr>
                <th>Form</th>
                <th>Owner</th>
                <th>Created</th>
                <th>Responses</th>
                <th><span className="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {forms.map((form) => (
                <tr key={form.id}>
                  <td className="form-name-cell">
                    <Link to={`/forms/${form.id}`}>{form.definition.title}</Link>
                  </td>
                  <td>{form.owner}</td>
                  <td>{formatDate(form.createdAt)}</td>
                  <td>{responseCounts[form.id] ?? 0}</td>
                  <td>
                    <div className="table-actions">
                      <button className="button button-small button-secondary" onClick={() => void copyLink(form.id)} type="button">
                        {copiedId === form.id ? 'Copied' : 'Copy link'}
                      </button>
                      <Link className="text-link" to={`/forms/${form.id}`}>View responses</Link>
                      <button className="text-button danger-text" onClick={() => void removeForm(form.id, form.definition.title)} type="button">Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  )
}
