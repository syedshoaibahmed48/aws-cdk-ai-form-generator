# Form Definition Format

The form definition is the JSON format the AI generates, the server validates and stores, and the frontend renders. It is a small custom schema (not JSON Schema) that uses native HTML vocabulary.

The reference implementation of these rules is `form_spec.py` (the validator and the AI tool schema). If this document and the code disagree, fix one of them.

## Top-level structure

```json
{
  "title": "Team Offsite RSVP",
  "description": "Let us know if you can make it.",
  "fields": [ ... ]
}
```

| Property | Required | Rules |
|---|---|---|
| `title` | Yes | String, 1-100 characters |
| `description` | No | String, up to 300 characters |
| `fields` | Yes | Array of 1-30 field objects |

Unknown top-level properties are rejected.

## Allowed field types (closed list of 11)

| Type | Renders as | Answer value | Needs `options` |
|---|---|---|---|
| `text` | `<input type="text">` | string | No |
| `textarea` | `<textarea>` | string | No |
| `email` | `<input type="email">` | string | No |
| `number` | `<input type="number">` | number | No |
| `date` | `<input type="date">` | `YYYY-MM-DD` string | No |
| `time` | `<input type="time">` | `HH:MM` string | No |
| `tel` | `<input type="tel">` | string | No |
| `url` | `<input type="url">` | string | No |
| `select` | `<select>` (pick one) | one option string | Yes |
| `radio` | Radio group (pick one) | one option string | Yes |
| `checkbox` | Checkbox group (pick many) | array of option strings | Yes |

Any other type is rejected.

## Field properties

| Property | Required | Applies to | Rules |
|---|---|---|---|
| `id` | Yes | All | Pattern `q<number>` (`q1`, `q2`, ...), unique within the form. Responses are keyed by it |
| `label` | Yes | All | String, 1-200 characters |
| `type` | Yes | All | One of the 11 types above |
| `required` | No | All | Boolean, defaults to `false`. Omit when false |
| `options` | Yes for `select`, `radio`, `checkbox` | Those three only | Array of 2-20 unique strings, each 1-100 characters. Not allowed on any other type |
| `min` | No | `number` only | Number. Must be less than or equal to `max` when both are present |
| `max` | No | `number` only | Number |
| `maxlength` | No | `text`, `textarea` only | Integer, 1-2000 |

Unknown field properties are rejected (for example `help` and `placeholder` are not part of v1).

## Property matrix

| Type | `required` | `min` / `max` | `maxlength` | `options` |
|---|:-:|:-:|:-:|:-:|
| `text` | ✓ | | ✓ | |
| `textarea` | ✓ | | ✓ | |
| `email` | ✓ | | | |
| `number` | ✓ | ✓ | | |
| `date` | ✓ | | | |
| `time` | ✓ | | | |
| `tel` | ✓ | | | |
| `url` | ✓ | | | |
| `select` | ✓ | | | required |
| `radio` | ✓ | | | required |
| `checkbox` | ✓ | | | required |

`id`, `label` and `type` are required on every field and are not shown in the matrix.

## Server-side validation

### Form definition (checked once, before it is stored)

1. The top level contains only known properties, and `title` and `fields` are present.
2. Every field has `id`, `label` and `type`. The type is in the allowed list, and each `id` matches the pattern and is unique.
3. `options` is present with 2-20 unique strings when the type needs it, and absent otherwise.
4. `min`, `max` and `maxlength` appear only on the types that allow them, and `min` is not greater than `max`.
5. All strings are within their length limits, and unknown properties are rejected.

Once stored, a form is trusted and immutable. To change it, regenerate it.

### Submissions (checked against the stored form)

- Every required field has an answer, and no answers are accepted for unknown field IDs.
- Each answer matches its type:
  - `select` and `radio`: the value is one of the options.
  - `checkbox`: an array whose values are all among the options.
  - `number`: a number within `min` and `max` when set.
  - `email`: looks like an email address.
  - `date`: `YYYY-MM-DD`. `time`: `HH:MM`.
  - `text` and `textarea`: a string within `maxlength` when set.
- Optional fields left empty are omitted from the submission.
- The total payload stays under a size limit.

## Not supported in v1

Conditional logic, multi-page forms, file uploads, default values, custom validation patterns, star ratings, help text and placeholders. When a prompt asks for these, the AI skips the unsupported part and still produces the rest of the form. For a file upload, it uses a `url` field asking for a link instead.

## Example

```json
{
  "title": "Cloud Engineer Application",
  "description": "Tell us a bit about yourself.",
  "fields": [
    { "id": "q1", "label": "Full name", "type": "text", "required": true },
    { "id": "q2", "label": "Email", "type": "email", "required": true },
    { "id": "q3", "label": "Phone", "type": "tel" },
    { "id": "q4", "label": "Portfolio or GitHub link", "type": "url" },
    { "id": "q5", "label": "Years of AWS experience", "type": "number", "required": true, "min": 0, "max": 40 },
    { "id": "q6", "label": "Earliest start date", "type": "date" },
    { "id": "q7", "label": "Preferred interview format", "type": "select", "options": ["Video call", "Phone call", "In person"] },
    { "id": "q8", "label": "Why do you want this role?", "type": "textarea", "required": true, "maxlength": 800 }
  ]
}
```