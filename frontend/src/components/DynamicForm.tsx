import { useState } from 'react'
import type { FormEvent } from 'react'
import type { Answers, FormDefinition, FormField } from '../types'

interface DynamicFormProps {
  definition: FormDefinition
  onSubmit: (answers: Answers) => void | Promise<void>
}

function FormFieldControl({
  field,
  checkboxError,
}: {
  field: FormField
  checkboxError: boolean
}) {
  const common = {
    id: field.id,
    name: field.id,
    required: field.required && field.type !== 'checkbox',
    maxLength: field.maxlength,
  }

  if (field.type === 'textarea') {
    return <textarea {...common} rows={4} />
  }
  if (field.type === 'select') {
    return (
      <select {...common} defaultValue="">
        <option value="" disabled>
          Select...
        </option>
        {field.options?.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    )
  }
  if (field.type === 'radio' || field.type === 'checkbox') {
    return (
      <fieldset className="choice-group">
        <legend>
          {field.label}
          {field.required && <span className="required-mark"> *</span>}
        </legend>
        <div className="choice-options">
          {field.options?.map((option) => (
            <label className="choice-option" key={option}>
              <input
                type={field.type}
                name={field.id}
                value={option}
                required={field.type === 'radio' && field.required}
              />
              <span>{option}</span>
            </label>
          ))}
        </div>
        {checkboxError && (
          <p className="field-error" role="alert">
            Choose at least one option.
          </p>
        )}
      </fieldset>
    )
  }
  return <input {...common} max={field.max} min={field.min} type={field.type} />
}

export default function DynamicForm({ definition, onSubmit }: DynamicFormProps) {
  const [submitting, setSubmitting] = useState(false)
  const [checkboxErrors, setCheckboxErrors] = useState<Record<string, boolean>>({})
  const [submissionError, setSubmissionError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    const errors: Record<string, boolean> = {}
    for (const field of definition.fields) {
      if (
        field.type === 'checkbox' &&
        field.required &&
        data.getAll(field.id).length === 0
      ) {
        errors[field.id] = true
      }
    }
    setCheckboxErrors(errors)
    if (Object.keys(errors).length > 0) return

    setSubmissionError('')
    const answers: Answers = {}
    for (const field of definition.fields) {
      const values = data.getAll(field.id).map(String)
      const value = field.type === 'checkbox' ? values : values[0] ?? ''
      if (
        !field.required &&
        (value === '' || (Array.isArray(value) && value.length === 0))
      ) {
        continue
      }
      if (field.type === 'number' && typeof value === 'string') {
        answers[field.id] = Number(value)
      } else {
        answers[field.id] = value
      }
    }

    setSubmitting(true)
    try {
      await onSubmit(answers)
    } catch (reason) {
      setSubmissionError(
        reason instanceof Error ? reason.message : 'Could not submit your response.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form className="dynamic-form" onSubmit={handleSubmit}>
      <div className="form-heading">
        <h1>{definition.title}</h1>
        {definition.description && <p>{definition.description}</p>}
      </div>
      {definition.fields.map((field) => (
        <div className="form-field" key={field.id}>
          {field.type !== 'radio' && field.type !== 'checkbox' && (
            <label htmlFor={field.id}>
              {field.label}
              {field.required && <span className="required-mark"> *</span>}
            </label>
          )}
          <FormFieldControl
            field={field}
            checkboxError={Boolean(checkboxErrors[field.id])}
          />
        </div>
      ))}
      {submissionError && <p className="field-error" role="alert">{submissionError}</p>}
      <button className="button button-primary" type="submit" disabled={submitting}>
        {submitting ? 'Submitting...' : 'Submit'}
      </button>
    </form>
  )
}
