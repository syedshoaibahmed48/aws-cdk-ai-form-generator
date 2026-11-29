import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { getForm, submitResponse } from '../api'
import DynamicForm from '../components/DynamicForm'
import type { Answers, StoredForm } from '../types'

export default function PublicFormPage() {
  const { id = '' } = useParams()
  const [form, setForm] = useState<StoredForm | null>(null)
  const [loading, setLoading] = useState(true)
  const [submitted, setSubmitted] = useState(false)
  const [error, setError] = useState('')
  const [loadedId, setLoadedId] = useState('')

  useEffect(() => {
    let active = true
    void getForm(id)
      .then((result) => {
        if (active) {
          setForm(result)
          setLoadedId(id)
          setSubmitted(false)
          setError('')
        }
      })
      .catch(() => {
        if (active) {
          setError('Form not found.')
          setLoadedId(id)
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [id])

  async function handleSubmit(answers: Answers) {
    if (!form) return
    await submitResponse(form.id, answers)
    setSubmitted(true)
  }

  if (loading || loadedId !== id) {
    return <main className="public-shell"><p className="loading-state">Loading form...</p></main>
  }
  if (error || !form) {
    return (
      <main className="public-shell">
        <section className="card not-found-card">
          <p className="eyebrow">PUBLIC FORM</p>
          <h1>Form not found</h1>
          <p className="muted">This form may have been deleted or the link may be incorrect.</p>
        </section>
      </main>
    )
  }
  if (submitted) {
    return (
      <main className="public-shell">
        <section className="card thank-you-card">
          <p className="eyebrow">RESPONSE RECEIVED</p>
          <h1>Thank you</h1>
          <p className="muted">Your response has been submitted.</p>
        </section>
      </main>
    )
  }
  return (
    <main className="public-shell">
      <section className="card public-form-card">
        <DynamicForm definition={form.definition} onSubmit={handleSubmit} />
      </section>
    </main>
  )
}
