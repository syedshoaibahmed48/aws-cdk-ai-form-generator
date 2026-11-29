import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { claimEmail } from '../api'
import { EMAIL_KEY, getSavedEmail } from '../storage'

export default function EmailPage() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  if (getSavedEmail()) return <Navigate to="/forms" replace />

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')
    const normalizedEmail = email.trim().toLowerCase()
    try {
      await claimEmail(normalizedEmail)
      try {
        window.localStorage.setItem(EMAIL_KEY, normalizedEmail)
      } catch {
        setError('Could not save your email in this browser.')
        return
      }
      navigate('/forms', { replace: true })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="email-screen">
      <section className="card email-card">
        <p className="eyebrow">FORM BUILDER</p>
        <h1>Welcome to DescrbeForm</h1>
        <p className="muted">Enter your email to continue.</p>
        <form className="stack-form" onSubmit={handleSubmit}>
          <label htmlFor="account-email">Email address</label>
          <input
            autoComplete="email"
            id="account-email"
            onChange={(event) => setEmail(event.target.value)}
            required
            type="email"
            value={email}
          />
          {error && <p className="field-error" role="alert">{error}</p>}
          <button className="button button-primary" disabled={loading} type="submit">
            {loading ? 'Continuing...' : 'Continue'}
          </button>
        </form>
      </section>
    </main>
  )
}
