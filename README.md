# GroceryLens

GroceryLens is a full-stack grocery bill scanner and spending assistant built with a Next.js
frontend and a FastAPI backend.

The current flow is:

1. upload a receipt image or PDF,
2. let Gemini return structured JSON for the bill,
3. save that exact Gemini JSON under `gemini_payload` in MongoDB,
4. answer chat questions by reading the stored receipt history from MongoDB,
5. cache repeat chat answers in Redis when the receipt history has not changed,
6. and drive dashboard analytics, budgets, alerts, recommendations, and Telegram chat from the same stored data.

## Current State

- `PLAN.md` is now rewritten as an execution-ready MVP plan.
- `backend/` contains API routes, MongoDB services, OCR support, and Gemini integration.
- `frontend/` contains the app shell for landing, dashboard, bill detail, and chat.
- Receipt uploads are analyzed by Gemini and stored in MongoDB under the `receipts` collection.
- Bill detail now shows both supporting OCR text and the stored Gemini JSON payload.
- Chat queries are answered from recent MongoDB receipt records instead of mock data.
- Dashboard now includes spend graphs, category/store breakdowns, budget alerts, and recommendations.
- Telegram bot integration can reuse the same chat service through polling or webhook mode.

## Repo Layout

```text
.
|-- backend/
|-- frontend/
|-- docker-compose.yml
|-- PLAN.md
`-- README.md
```

## Local Development

### Backend

MongoDB must be running before the backend starts. Redis is optional but recommended for chat caching.

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

Backend environment values:

- `MONGODB_URI` should point to your MongoDB instance.
- `MONGODB_DATABASE` controls the database name.
- `REDIS_URL` controls the Redis cache connection for recent chat answers.
- `GEMINI_API_KEY` must be set for receipt analysis and chat answers.
- `TELEGRAM_BOT_TOKEN` enables Telegram chat integration.
- `TELEGRAM_BOT_MODE` can be `off`, `polling`, or `webhook`.
- `TESSERACT_CMD` is optional if Tesseract is already on your system path or installed in the
  default Windows location.

### Frontend

```powershell
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

### Local Infra With Docker

```powershell
docker compose up -d mongodb redis
```

The app will then expect MongoDB at `mongodb://localhost:27017/bills` and Redis at `redis://localhost:6379/0`.

## API Flow

- `POST /api/v1/bills/upload`
  Saves the uploaded receipt, optionally extracts support text with OCR, sends the receipt to
  Gemini, and stores the exact returned JSON in the receipt document under `gemini_payload`.
- `GET /api/v1/bills`
  Returns the saved receipt history from MongoDB.
- `GET /api/v1/bills/{id}`
  Returns one stored receipt, including the parsed items and the saved Gemini JSON payload.
- `POST /api/v1/chat`
  Loads recent receipt records from MongoDB and asks Gemini to answer the user's question strictly
  from that purchase history.
- `GET /api/v1/analytics/overview`
  Returns spend totals, trends, and category/store breakdowns for the selected month.
- `GET /api/v1/budgets`
  Returns the current month's budget status, category budgets, and active alerts.
- `PUT /api/v1/budgets/{month}`
  Saves the monthly budget and category limits for a selected month.
- `GET /api/v1/recommendations`
  Builds store-based buying recommendations from your own saved receipt history.
- `POST /api/v1/telegram/webhook`
  Accepts Telegram updates when the bot is running in webhook mode.

## Notes

- OCR is still useful as supporting context for Gemini, especially on scanned PDFs and low-quality
  images.
- If MongoDB is not running, the backend startup will fail because it pings the database on launch.
- If Redis is not running, the app still works, but repeated chat answers will fall back to Mongo chat history instead of live Redis cache hits.
- If Gemini returns malformed JSON or the API key is invalid, the upload route will return a clear
  API error instead of saving fake receipt data.
