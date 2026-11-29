import { useState } from 'react'
import { Link, Navigate, Outlet, useNavigate } from 'react-router-dom'
import { getSavedEmail, EMAIL_KEY } from '../storage'

export default function AdminLayout() {
  const [signOutError, setSignOutError] = useState('')
  const email = getSavedEmail()
  const navigate = useNavigate()

  if (!email) return <Navigate to="/" replace />

  function signOut() {
    try {
      window.localStorage.removeItem(EMAIL_KEY)
    } catch {
      setSignOutError('Could not sign out because browser storage is unavailable.')
      return
    }
    navigate('/', { replace: true })
  }

  return (
    <>
      <header className="site-header">
        <div className="header-inner">
          <Link className="wordmark" to="/forms">
            DescrbeForm
          </Link>
          <div className="header-account">
            <span>{email}</span>
            <button className="text-button" onClick={signOut} type="button">
              Sign out
            </button>
            {signOutError && <span className="field-error" role="alert">{signOutError}</span>}
          </div>
        </div>
      </header>
      <Outlet />
    </>
  )
}
