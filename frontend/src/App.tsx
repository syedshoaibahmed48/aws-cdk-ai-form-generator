import { Navigate, Route, Routes } from 'react-router-dom'
import AdminLayout from './components/AdminLayout'
import CreatePage from './pages/CreatePage'
import EmailPage from './pages/EmailPage'
import FormsPage from './pages/FormsPage'
import PublicFormPage from './pages/PublicFormPage'
import ResponsesPage from './pages/ResponsesPage'

function App() {
  return (
    <Routes>
      <Route path="/" element={<EmailPage />} />
      <Route path="/form/:id" element={<PublicFormPage />} />
      <Route element={<AdminLayout />}>
        <Route path="/forms" element={<FormsPage />} />
        <Route path="/create" element={<CreatePage />} />
        <Route path="/forms/:id" element={<ResponsesPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
