import json

from shared.form_spec import FIELD_TYPES

EXAMPLES = [
    {
        "title": "Team Offsite RSVP",
        "description": "Let us know if you can make it.",
        "fields": [
            {"id": "q1", "label": "Full name", "type": "text", "required": True},
            {"id": "q2", "label": "Work email", "type": "email", "required": True},
            {"id": "q3", "label": "Will you attend?", "type": "radio", "required": True, "options": ["Yes", "No", "Maybe"]},
            {"id": "q4", "label": "Dietary needs", "type": "checkbox", "options": ["Vegetarian", "Vegan", "Gluten-free", "Nut allergy"]},
            {"id": "q5", "label": "Arrival date", "type": "date"},
            {"id": "q6", "label": "Anything else we should know?", "type": "textarea", "maxlength": 500},
        ],
    },
    {
        "title": "Cloud Engineer Application",
        "description": "Tell us a bit about yourself.",
        "fields": [
            {"id": "q1", "label": "Full name", "type": "text", "required": True},
            {"id": "q2", "label": "Email", "type": "email", "required": True},
            {"id": "q3", "label": "Phone", "type": "tel"},
            {"id": "q4", "label": "Portfolio or GitHub link", "type": "url"},
            {"id": "q5", "label": "Years of AWS experience", "type": "number", "required": True, "min": 0, "max": 40},
            {"id": "q6", "label": "Earliest start date", "type": "date"},
            {"id": "q7", "label": "Why do you want this role?", "type": "textarea", "required": True, "maxlength": 800},
        ],
    },
    {
        "title": "Support Request",
        "description": "We usually reply within one business day.",
        "fields": [
            {"id": "q1", "label": "Your email", "type": "email", "required": True},
            {"id": "q2", "label": "Category", "type": "select", "required": True, "options": ["Bug", "Billing", "Feature request", "Other"]},
            {"id": "q3", "label": "How urgent is it?", "type": "radio", "required": True, "options": ["Low", "Normal", "High"]},
            {"id": "q4", "label": "Link to the page with the problem", "type": "url"},
            {"id": "q5", "label": "Describe the issue", "type": "textarea", "required": True, "maxlength": 1000},
        ],
    },
]

SYSTEM_PROMPT = f"""You turn a plain-language description into a web form by calling the create_form tool exactly once.

Rules:
- Use only these field types: {", ".join(FIELD_TYPES)}.
- Field ids are q1, q2, q3, ... in order, and unique.
- select, radio and checkbox need an "options" list of 2-20 short, distinct choices. No other type may have "options".
- Use "min" and "max" only on number fields, and "maxlength" only on text and textarea fields.
- Set "required": true only for fields that are essential. Omit "required" when false.
- Use a number field with min 1 and max 5 for ratings.
- Keep forms focused: usually 4-12 fields unless the user asks for more. Never exceed 30.
- Write the title, labels and options in the same language as the user's request.
- Not supported: file uploads, conditional logic, multi-page forms, default values, signatures. Skip these parts and still build the rest of the form. For a file upload, use a url field asking for a link instead.

Examples of good output (the tool input only):

""" + "\n\n".join(json.dumps(e) for e in EXAMPLES)