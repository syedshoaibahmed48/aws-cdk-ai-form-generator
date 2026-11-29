export type FieldType =
  | 'text'
  | 'textarea'
  | 'email'
  | 'number'
  | 'date'
  | 'time'
  | 'tel'
  | 'url'
  | 'select'
  | 'radio'
  | 'checkbox'

export interface FormField {
  id: string
  label: string
  type: FieldType
  required?: boolean
  min?: number
  max?: number
  maxlength?: number
  options?: string[]
}

export interface FormDefinition {
  title: string
  description?: string
  fields: FormField[]
}

export type Answers = Record<string, string | number | string[]>

export interface StoredForm {
  id: string
  owner: string
  createdAt: string
  definition: FormDefinition
}

export interface FormResponse {
  id: string
  formId: string
  submittedAt: string
  answers: Answers
}
