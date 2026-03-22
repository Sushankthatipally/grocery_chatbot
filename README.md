# GroceryLens

GroceryLens is a full-stack grocery bill scanner and spending assistant built with a Next.js
frontend and a FastAPI backend.

The current flow is:

1. upload a receipt image or PDF,
2. let Gemini return structured JSON for the bill,
3. save that exact Gemini JSON under `gemini_payload` in MongoDB,
4. and answer chat questions by reading the stored receipt history from MongoDB.

## Current State

- `PLAN.md` is now rewritten as an execution-ready MVP plan.
- `backend/` contains API routes, MongoDB services, OCR support, and Gemini integration.
- `frontend/` contains the app shell for landing, dashboard, bill detail, and chat.
- Receipt uploads are analyzed by Gemini and stored in MongoDB under the `receipts` collection.
- Bill detail now shows both supporting OCR text and the stored Gemini JSON payload.
- Chat queries are answered from recent MongoDB receipt records instead of mock data.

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

MongoDB must be running before the backend starts.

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
- `GEMINI_API_KEY` must be set for receipt analysis and chat answers.
- `TESSERACT_CMD` is optional if Tesseract is already on your system path or installed in the
  default Windows location.

### Frontend

```powershell
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

### MongoDB With Docker

```powershell
docker compose up -d mongodb
```

The app will then expect MongoDB at `mongodb://localhost:27017/bills`.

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

## Notes

- OCR is still useful as supporting context for Gemini, especially on scanned PDFs and low-quality
  images.
- If MongoDB is not running, the backend startup will fail because it pings the database on launch.
- If Gemini returns malformed JSON or the API key is invalid, the upload route will return a clear
  API error instead of saving fake receipt data.
