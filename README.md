# AI Form Generator

Describe a form in plain English, save it, get a shareable link and a responses dashboard. Built as a serverless AWS project with Python CDK, and designed to be deployed with one command and destroyed just as easily.

> **Status: work in progress.** The frontend and the hosting infrastructure are done. The backend (API, database, AI generation) is next.

## What it does

1. **Describe** the form you need ("RSVP for our team offsite with dietary needs"), AI creates a JSON definition of the form, this json is used to render the form.
2. **Review** the generated form, then save it.
3. **Share** the link. Respondents fill it in without logging in.
4. **Watch** responses arrive in a table with charts and CSV export.

Forms are stored as JSON in a small custom format (see [form-definition.md](form-definition.md)), so the AI, the server validation and the renderer all work from one definition.

## Architecture

```
Browser ──HTTPS──> CloudFront ──┬─ /*     ──> S3 (private, via OAC): React SPA
                                │             + CloudFront Function: rewrites SPA routes to /index.html
                                │
                                └─ /api/* ──> API Gateway (HTTP API)
                                                ├─> Lambda: public ──> DynamoDB
                                                ├─> Lambda: admin  ──> DynamoDB
                                                └─> Lambda: ai     ──> Amazon Bedrock (Nova), DynamoDB
```

The site and the API share one CloudFront distribution, so the browser talks to a single domain and there is no CORS to configure. The three Lambdas have separate least-privilege roles: only `ai` can call Bedrock, and `public` can only read forms and write responses.

## AI generation

Forms are generated with Amazon Bedrock, using the Converse API with tool use. The model's output is checked by a server-side validator before it is stored.

The project uses **Amazon Nova 2 Lite** through its global inference profile, which proved good enough during local proof-of-concept testing. Deploy to a region where this profile is available (`us-east-1` works). Global profiles can route requests to other regions, so check that this fits your data-residency needs.

To use a different model, change these two constants at the top of `infra/ai_form_generator/ai_form_generator_stack.py`:

- `AI_MODEL_ID`: the model or inference profile ID the app calls (for example `global.amazon.nova-2-lite-v1:0`).
- `AI_BASE_MODEL_ID`: the underlying model ID without any region prefix (for example `amazon.nova-2-lite-v1:0`), used in the IAM policy.

Change both together. The IAM policy in the stack is written for a global inference profile, so a geographic profile (`us.`, `eu.`) also needs its policy adjusted. Everything else your model needs is up to you: availability in your region, any access steps in your AWS account, and support for the Converse API with tool use.

## Prerequisites

- An AWS account and credentials configured for the CLI (a profile or SSO) with permission to create the resources in this stack. `AdministratorAccess` on a sandbox account is simplest.
- Node.js and npm
- Python 3.10 or later
- The AWS CDK CLI

## Deploy

```bash
# 1. Build the frontend - creates /dist
cd frontend
npm install
npm run build

# 2. Deploy the infrastructure
cd ../infra
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap        # if using cdk cli for 1st time
cdk deploy
```

Stack outputs the site URL when it finishes.

## Destroy

```bash
cd infra
cdk destroy
```

Removes the stack, bucket and its contents.

## Cost

No hourly cost in this stack. CloudFront, S3 and Lambda bill by usage and have free allowances, so a short-lived demo costs effectively just cents.

## ToDo

- [x] React frontend with a fake API (forms list, create, dashboard, public form)
- [x] Private S3 + CloudFront hosting with OAC, cache invalidation and SPA route rewrite
- [x] DynamoDB table (single-table design) and GSI
- [x] HTTP API behind the same CloudFront distribution (`/api/*`)
- [ ] Lambdas for fetching and submitting forms, saving forms, and AI generation
- [ ] Replace the frontend's fake API with real calls
- [ ] AI cost controls: daily quota, token cap, throttling and a budget alarm
- [ ] cdk-nag checks and a few assertion tests
- [ ] A single `make up` / `make down` flow