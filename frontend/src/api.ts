import type {
  Answers,
  FormDefinition,
  FormResponse,
  StoredForm,
} from './types'

const STORAGE_KEY = 'descrbe-form-data'
const EMAIL_KEY = 'descrbe-form-email'

interface FakeDatabase {
  forms: StoredForm[]
  responses: FormResponse[]
}

let memoryDatabase: FakeDatabase | null = null
let generationCount = 0

function wait(): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, 600 + Math.floor(Math.random() * 301))
  })
}

function makeId(): string {
  return crypto.randomUUID()
}

function createSeedDatabase(): FakeDatabase {
  const firstForm: StoredForm = {
    id: makeId(),
    owner: 'alex@example.com',
    createdAt: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString(),
    definition: {
      title: 'Team Offsite RSVP',
      description: 'Help us plan a great team offsite.',
      fields: [
        { id: 'name', label: 'Your name', type: 'text', required: true },
        { id: 'email', label: 'Work email', type: 'email', required: true },
        {
          id: 'attendance',
          label: 'Will you attend?',
          type: 'radio',
          required: true,
          options: ['Yes, absolutely', 'Maybe', 'Unable to attend'],
        },
        {
          id: 'activities',
          label: 'Activities you enjoy',
          type: 'checkbox',
          options: ['Hiking', 'Cooking', 'Games', 'Relaxing'],
        },
        { id: 'arrival', label: 'Arrival date', type: 'date' },
        {
          id: 'notes',
          label: 'Anything else we should know?',
          type: 'textarea',
          maxlength: 300,
        },
      ],
    },
  }
  const secondForm: StoredForm = {
    id: makeId(),
    owner: 'alex@example.com',
    createdAt: new Date(Date.now() - 12 * 24 * 60 * 60 * 1000).toISOString(),
    definition: {
      title: 'Remote Work Setup',
      description: 'Tell us about your home office setup.',
      fields: [
        {
          id: 'days',
          label: 'Days working remotely each week',
          type: 'number',
          min: 0,
          max: 5,
          required: true,
        },
        {
          id: 'equipment',
          label: 'Equipment you need',
          type: 'select',
          options: ['Monitor', 'Keyboard', 'Chair', 'No equipment'],
          required: true,
        },
      ],
    },
  }
  const attendance = ['Yes, absolutely', 'Maybe', 'Unable to attend']
  const activities = [
    ['Hiking', 'Games'],
    ['Cooking'],
    ['Relaxing', 'Games'],
    ['Hiking', 'Cooking'],
    ['Games'],
    ['Hiking', 'Relaxing'],
  ]
  const responses = Array.from({ length: 12 }, (_, index): FormResponse => {
    const daysAgo = Math.floor(index / 3)
    const submittedAt = new Date(
      Date.now() - daysAgo * 24 * 60 * 60 * 1000 - (index % 3) * 3 * 60 * 60 * 1000,
    )
    return {
      id: makeId(),
      formId: firstForm.id,
      submittedAt: submittedAt.toISOString(),
      answers: {
        name: ['Morgan Lee', 'Jamie Chen', 'Sam Rivera', 'Taylor Kim'][index % 4],
        email: `attendee${index + 1}@example.com`,
        attendance: attendance[index % attendance.length],
        activities: activities[index % activities.length],
        arrival: `2026-07-${String(12 + (index % 5)).padStart(2, '0')}`,
        ...(index % 3 === 0 ? { notes: 'Looking forward to seeing everyone.' } : {}),
      },
    }
  })

  return { forms: [firstForm, secondForm], responses }
}

function persistDatabase(database: FakeDatabase): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(database))
  } catch {
    // Keep using the in-memory copy when browser storage is unavailable.
  }
}

function loadDatabase(): FakeDatabase {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as FakeDatabase
      if (Array.isArray(parsed.forms) && Array.isArray(parsed.responses)) {
        memoryDatabase = parsed
        return parsed
      }
    }
  } catch {
    // Fall through to the in-memory copy or seed data.
  }

  if (!memoryDatabase) {
    memoryDatabase = createSeedDatabase()
    persistDatabase(memoryDatabase)
  }
  return memoryDatabase
}

function getOwner(): string {
  try {
    return window.localStorage.getItem(EMAIL_KEY) || 'Unknown owner'
  } catch {
    return 'Unknown owner'
  }
}

function saveDatabase(database: FakeDatabase): void {
  memoryDatabase = database
  persistDatabase(database)
}

const offsiteDefinition = (alternate: boolean): FormDefinition => ({
  title: alternate ? 'Team Offsite RSVP — Summer Session' : 'Team Offsite RSVP',
  description: alternate
    ? 'Let us know how you would like to spend our summer team offsite.'
    : 'Help us plan a great team offsite.',
  fields: [
    { id: 'name', label: 'Your name', type: 'text', required: true },
    { id: 'email', label: 'Work email', type: 'email', required: true },
    {
      id: 'attendance',
      label: alternate ? 'Can we save you a place?' : 'Will you attend?',
      type: 'radio',
      required: true,
      options: ['Yes, absolutely', 'Maybe', 'Unable to attend'],
    },
    {
      id: 'activities',
      label: 'Activities you enjoy',
      type: 'checkbox',
      options: alternate
        ? ['Hiking', 'Cooking', 'Board games', 'Time to relax']
        : ['Hiking', 'Cooking', 'Games', 'Relaxing'],
    },
    { id: 'arrival', label: 'Arrival date', type: 'date' },
    {
      id: 'notes',
      label: alternate ? 'Dietary needs or other notes' : 'Anything else we should know?',
      type: 'textarea',
      maxlength: 300,
    },
  ],
})

export async function claimEmail(email: string): Promise<void> {
  await wait()
  if (email === 'taken@example.com') {
    throw new Error('That email is already in use.')
  }
}

export async function generateForm(prompt: string): Promise<FormDefinition> {
  await wait()
  if (/\bfail\b/i.test(prompt)) {
    throw new Error('Could not generate a form. Try rephrasing.')
  }
  generationCount += 1
  return offsiteDefinition(generationCount % 2 === 0)
}

export async function listForms(): Promise<StoredForm[]> {
  await wait()
  return [...loadDatabase().forms]
}

export async function getForm(id: string): Promise<StoredForm> {
  await wait()
  const form = loadDatabase().forms.find((item) => item.id === id)
  if (!form) throw new Error('Form not found.')
  return form
}

export async function saveForm(definition: FormDefinition): Promise<StoredForm> {
  await wait()
  const form: StoredForm = {
    id: makeId(),
    owner: getOwner(),
    createdAt: new Date().toISOString(),
    definition,
  }
  const database = loadDatabase()
  saveDatabase({ ...database, forms: [form, ...database.forms] })
  return form
}

export async function deleteForm(id: string): Promise<void> {
  await wait()
  const database = loadDatabase()
  saveDatabase({
    forms: database.forms.filter((form) => form.id !== id),
    responses: database.responses.filter((response) => response.formId !== id),
  })
}

export async function listResponses(formId: string): Promise<FormResponse[]> {
  await wait()
  return loadDatabase().responses
    .filter((response) => response.formId === formId)
    .sort((a, b) => b.submittedAt.localeCompare(a.submittedAt))
}

export async function submitResponse(
  formId: string,
  answers: Answers,
): Promise<FormResponse> {
  await wait()
  const database = loadDatabase()
  if (!database.forms.some((form) => form.id === formId)) {
    throw new Error('Form not found.')
  }
  const response: FormResponse = {
    id: makeId(),
    formId,
    submittedAt: new Date().toISOString(),
    answers,
  }
  saveDatabase({ ...database, responses: [response, ...database.responses] })
  return response
}
