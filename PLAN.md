# GroceryLens

## Product Goal

GroceryLens helps users upload grocery bills, extract structured purchase data from images or PDFs,
review the parsed result, and ask natural-language questions about their spending history.

## What Needed Improvement

The original plan had the right product direction, but it mixed MVP work with scale-up work:

- Too many integrations were treated as day-one requirements.
- Async workers, vector search, and multi-provider storage add complexity before the core flow exists.
- The phases were good conceptually, but they needed clearer deliverables and an explicit "build order."

This revised plan keeps the same long-term architecture while making the first version realistic to
ship and easier to debug.

## MVP Scope

### In Scope

- User authentication with Supabase Auth
- Bill upload from image or PDF
- OCR extraction behind a service boundary
- LLM-based parsing of OCR text into structured bill data
- Bill list and bill detail views
- Manual correction for parsed items
- Natural-language chat over the user's own bill history
- PostgreSQL-backed storage for bills, items, and chat history

### Out of Scope for MVP

- pgvector semantic search
- Websocket status streaming
- Advanced analytics and charts
- Multi-cloud storage abstraction
- Price comparison recommendations
- Fully automated category intelligence beyond simple tagging

## Architecture Decisions

### Monorepo Layout

- `frontend/`: Next.js App Router app for dashboard, bill detail, and chat
- `backend/`: FastAPI API, OCR/parsing services, and worker entrypoints
- Root-level docs and Docker Compose for local development

### Backend Strategy

- Keep service boundaries from day one: storage, OCR, parser, chat, and persistence are separate modules.
- Start with a synchronous processing path for local development and smoke testing.
- Add Celery + Redis once the upload-to-parse path is stable.

### Data Strategy

- PostgreSQL remains the primary target database.
- SQLAlchemy models are the source of truth for persistence.
- Alembic migrations are introduced as soon as the schema stops changing daily.

### AI and OCR Strategy

- Treat OCR and parsing as pluggable providers.
- Local development can use mocked OCR/parsing so the app remains usable without paid APIs.
- Google Vision and Claude stay the production-target providers, but the interface should not lock us in.

## Core User Flow

1. User signs in.
2. User uploads a grocery bill image or PDF.
3. Backend stores the file and creates a `bill` record.
4. OCR extracts raw text.
5. Parser converts raw text into structured JSON.
6. Backend stores the normalized bill and line items.
7. User reviews and corrects the extracted data.
8. User opens chat and asks spending questions.
9. Chat service queries only that user's data and returns a grounded answer.

## Recommended Schema

```sql
users (
  id UUID PRIMARY KEY,
  email TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

bills (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL,
  source_file_name TEXT,
  image_url TEXT,
  uploaded_at TIMESTAMP NOT NULL DEFAULT NOW(),
  processed_at TIMESTAMP,
  status TEXT NOT NULL CHECK (status IN ('pending', 'processing', 'done', 'failed')),
  raw_text TEXT,
  store_name TEXT,
  bill_date DATE,
  total_amount DECIMAL(10, 2),
  currency TEXT NOT NULL DEFAULT 'INR'
);

bill_items (
  id UUID PRIMARY KEY,
  bill_id UUID NOT NULL,
  user_id UUID NOT NULL,
  name TEXT NOT NULL,
  quantity DECIMAL(10, 2),
  unit_price DECIMAL(10, 2),
  total_price DECIMAL(10, 2),
  category TEXT,
  confidence_score DECIMAL(5, 2)
);

chat_messages (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
  content TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);
```

## Delivery Plan

### Phase 0: Bootstrap

Goal: create a runnable repo with clear boundaries.

- Create `frontend/` and `backend/` skeletons
- Add root docs, env examples, and local infra
- Add health endpoints and starter pages
- Keep upload and chat flows usable with mocked services

### Phase 1: Bills Foundation

Goal: make the bill pipeline real before adding AI complexity.

- Add SQLAlchemy models and initial migrations
- Implement upload endpoint with file validation
- Persist bill records and bill items
- Add dashboard bill list and bill detail page
- Introduce local storage in dev and storage abstraction for Supabase/S3

### Phase 2: OCR and Parsing

Goal: extract structured bill data reliably.

- Wire Google Vision integration into `ocr.py`
- Wire Claude parsing into `parser.py`
- Store raw OCR text and parsed structured data
- Add retry-safe processing logic
- Add correction UI for low-confidence items

### Phase 3: Async Processing

Goal: move heavy work off the request thread.

- Add Redis and Celery worker
- Queue upload processing jobs
- Add bill processing states and polling
- Add error recovery for failed jobs

### Phase 4: Chat Experience

Goal: answer spending questions over user-owned data.

- Add chat endpoint and persistence
- Add query tools for purchases and spending summaries
- Stream answers to the frontend
- Ground responses in user-scoped database queries

### Phase 5: Hardening and Launch Readiness

Goal: make the app dependable and deployable.

- Add auth verification middleware/dependencies
- Enable Supabase storage and auth end-to-end
- Add charts and dashboard polish
- Improve mobile responsiveness
- Add monitoring, structured logging, and deployment docs

## Immediate Build Order

These are the first tickets we should execute in order:

1. Bootstrap the monorepo and local developer experience.
2. Create FastAPI routes for health, bills, and chat with mocked services.
3. Create the Next.js landing, dashboard, bill detail, and chat screens.
4. Add local file uploads and synchronous mock processing.
5. Swap the mock OCR/parser implementations for real providers.
6. Add PostgreSQL migrations and move processing to Celery.

## Risks and Mitigations

### OCR Is Noisy

- Store raw OCR text for debugging.
- Keep a manual correction UI in the MVP.
- Track confidence where possible.

### Auth Across Frontend and Backend Can Drift

- Use a single user identity source: Supabase JWT.
- Add backend auth dependencies early, even if dev mode supports a demo user.

### Async Processing Adds Operational Load

- Start synchronously in local development.
- Keep the async worker behind a service boundary so the transition is low-risk.

### Vendor Lock-In

- Keep OCR, parsing, storage, and chat providers behind interfaces.
- Never let route handlers talk to vendors directly.

## Definition of Done for MVP

The MVP is done when a user can:

- sign in,
- upload a bill,
- see structured bill items,
- edit incorrect values,
- view past bills,
- ask a spending question in chat,
- and receive an answer based only on their own stored data.

## Current Status

- Plan revised for MVP-first delivery
- Project scaffold started in this repo
- Next step after scaffold: wire persistence and replace mocked OCR/parsing with real providers
