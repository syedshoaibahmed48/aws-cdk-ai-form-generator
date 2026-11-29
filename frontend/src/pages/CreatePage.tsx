import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { generateForm, saveForm } from '../api'
import DynamicForm from '../components/DynamicForm'
import type { FormDefinition } from '../types'

export default function CreatePage() {
  const [prompt, setPrompt] = useState('')
  const [definition, setDefinition] = useState<FormDefinition | null>(null)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function generate() {
    setLoading(true)
    setError('')
    try {
      setDefinition(await generateForm(prompt))
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not generate a form.')
    } finally {
      setLoading(false)
    }
  }

  async function save() {
    if (!definition) return
    setSaving(true)
    setError('')
    try {
      await saveForm(definition)
      navigate('/forms')
    } catch {
      setError('Could not save the form. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="page-shell narrow-shell">
      <Link className="back-link" to="/forms">← Back to forms</Link>
      <div className="page-heading-block">
        <p className="eyebrow">NEW FORM</p>
        <h1>Describe what you need</h1>
      </div>
      <section className="card create-card">
        <label htmlFor="form-prompt">Describe the form you need</label>
        <textarea
          id="form-prompt"
          onChange={(event) => setPrompt(event.target.value)}
          placeholder="For example, an RSVP form for our team offsite..."
          rows={5}
          value={prompt}
        />
        {error && <p className="field-error" role="alert">{error}</p>}
        {!definition && (
          <button className="button button-primary" disabled={loading || !prompt.trim()} onClick={() => void generate()} type="button">
            {loading ? 'Generating...' : 'Generate'}
          </button>
        )}
      </section>
      {definition && (
        <section className="preview-section">
          <div className="page-title-row preview-title">
            <div>
              <p className="eyebrow">LIVE PREVIEW</p>
              <h2>Your generated form</h2>
            </div>
            <button className="button button-secondary" disabled={loading} onClick={() => void generate()} type="button">
              {loading ? 'Generating...' : 'Regenerate'}
            </button>
          </div>
          <div className="card preview-card">
            <DynamicForm definition={definition} onSubmit={() => undefined} />
          </div>
          <div className="save-row">
            <button className="button button-primary" disabled={saving} onClick={() => void save()} type="button">
              {saving ? 'Saving...' : 'Save form'}
            </button>
          </div>
        </section>
      )}
    </main>
  )
}
