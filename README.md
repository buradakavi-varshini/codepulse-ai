# CodePulse AI

AI coding mentor — code review, bug detection, complexity analysis, code
explanation, code conversion, and a personalized learning roadmap. Backed by
Gemini + Firebase. Sign-in is passwordless: one email, one 4-digit code.

## Structure
```
codepulse-ai/
├── .vscode/
│   ├── extensions.json
│   ├── launch.json
│   └── settings.json
├── backend/
│   ├── .venv/
│   ├── .env
│   ├── main.py
│   ├── requirements.txt
│   ├── seed_problems.py
│   └── serviceAccountKey.json   ← you add this, gitignored
├── frontend/
│   ├── dashboard.html   The app — 6 tool screens
│   ├── index.html       Landing page + public demo
│   └── login.html       Email + OTP sign-in
├── .gitignore
└── README.md
```

## Backend
```bash
cd backend
python3 -m venv .venv && .venv\Scripts\activate   # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in GEMINI_API_KEY, SMTP_USER, SMTP_PASSWORD
```
Firebase: download a service account key into `backend/serviceAccountKey.json`,
and create a **Firestore database** (Native mode, `(default)` ID) in the
Firebase console — both are required.

Run:
```bash
cd backend
.venv\Scripts\activate
uvicorn main:app --reload
```
Or press **F5** in VS Code — `.vscode/launch.json` runs the same thing.

## Frontend
Open the project in VS Code, right-click `frontend/login.html` → **Open with
Live Server** (configured in `.vscode/settings.json` to serve from
`/frontend` on port `5501`). All pages point to
`const API = "http://localhost:8000"` — update this when you deploy.

## Sign-in
One email field for both signup and login. `/send-otp` emails a 4-digit code
(server-side only, 5 min expiry). `/verify-otp` creates the account if it's
new or logs in if it isn't, then returns a Firebase custom token.

## What's live
Dashboard tiles wired end-to-end: **Code Review / Bug Detector / Code
Explainer** (one screen, tabs), **Complexity Analyzer**, **Code Converter**,
**Learning Roadmap**, **Progress Tracking**. `/interview` and `/practice`
exist on the backend but have no UI yet.

## Tech stack — what's used where

**Backend**
- **Python 3 + FastAPI** — the entire API (`main.py`): all `/review`, `/explain`,
  `/complexity`, `/convert`, `/roadmap`, `/progress`, `/dsa-progress`, `/send-otp`,
  `/verify-otp` routes
- **Uvicorn** — ASGI server that actually runs the FastAPI app
- **Pydantic** — request body validation (e.g. `OTPRequest`, `ConvertRequest`)
- **python-dotenv** — loads `GEMINI_API_KEY` / `SMTP_USER` / `SMTP_PASSWORD` from `.env`
- **smtplib** (Python standard library) — sends the OTP emails over Gmail SMTP

**AI**
- **Google Gemini API** (`google-genai`) — powers every AI tool: code review,
  bug detection, explanations, complexity analysis, code conversion, and
  roadmap generation. All prompts in `main.py` ask Gemini to return structured JSON.

**Auth & database**
- **Firebase Authentication** (`firebase-admin`) — creates/looks up user
  accounts and mints the custom token used for passwordless sign-in
- **Cloud Firestore** (Native mode) — stores per-user activity history
  (`log_activity`), DSA roadmap checkboxes, and is read back to compute
  streaks/badges/analytics in `/progress`

**Frontend**
- **Plain HTML/CSS/JavaScript** — no framework; `index.html`, `login.html`,
  `dashboard.html` are each self-contained
- **Tailwind CSS** (CDN build, `cdn.tailwindcss.com`) — all styling/layout
- **Google Fonts** — Inter (body text) and Fira Code (code blocks) loaded via
  `fonts.googleapis.com`
- **Fetch API** — every call from the frontend to the FastAPI backend
  (`const API = "http://localhost:8000"`)

**Dev environment**
- **VS Code** — `.vscode/launch.json` (F5 to run the backend),
  `.vscode/settings.json` (interpreter path, Live Server config),
  `.vscode/extensions.json` (recommended extensions)
- **Live Server** (VS Code extension) — serves the `frontend/` folder on port `5501`
- **Prettier** — HTML formatting
- **Git** — version control (`.gitignore` keeps `.env`, `serviceAccountKey.json`, `.venv` out of the repo)

## Before launch
- Lock down CORS (`allow_origins=["*"]` → your real domain)
- Move OTP store from in-memory dict to Redis/Firestore if scaling
- Add Firestore security rules
- Double-check `.env` and `serviceAccountKey.json` are gitignored