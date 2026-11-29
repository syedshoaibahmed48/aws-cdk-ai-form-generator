export const EMAIL_KEY = 'descrbe-form-email'

export function getSavedEmail(): string {
  try {
    return window.localStorage.getItem(EMAIL_KEY) ?? ''
  } catch {
    return ''
  }
}
