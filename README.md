# AI Study Assistant — Interactive AI-Powered Learning Platform

A full-stack Python + Streamlit learning platform powered by the **Google Gemini API** (`google-genai`) and a persistent **SQLAlchemy + SQLite** (or **PostgreSQL**) database.

Every statistic, quiz score, study hour, streak, point total, and unlocked badge comes directly from real database records — no hardcoded responses or fake dashboards.

---

## Pages & Features

1. **Dashboard** — Real KPIs (study hours, quizzes, notes, points, streaks, daily goal progress), weekly activity chart, subject-wise quiz chart, and recently unlocked badges.
2. **Ask AI** — 5-step AI Agent router (`Auto`, `Question Answering`, `Notes Generator`, `Quiz Generator`, `Study Planner`, `Text Summarizer`) with persistent chat history.
3. **Notes Generator** — Complete Smart Notes with headings, definitions, examples, formulas, comparison tables, **process flowcharts**, **mind maps**, **educational charts**, exam questions, quick revision, live preview, saved library, download history, and **PDF, DOCX, TXT, and Markdown** exports.
4. **Visual Learning Studio** — Gemini-generated flowcharts, interactive clickable SVG concept maps, mind maps, Plotly charts, step-by-step explanations, and an **Interactive 3D Lab** powered by Three.js (Solar System, Animal Cell/Anatomy, Molecular Structures, 3D Geometry Solids, 3D Physics Demonstrations).
5. **Quiz Center** — MCQ, Multiple-Select, and True/False quizzes with Easy/Medium/Hard difficulty, custom count, live countdown timer, one question at a time, Previous/Next navigation, marks system, optional negative marking, topic-wise performance chart, detailed explanations, and saved attempt history.
6. **Study Planner** — Full CRUD (add, edit, delete, complete), daily/weekly/calendar views, upcoming deadlines, exam countdown, manual study time logging, AI timetable importer, and an **interactive 3D Plotly progress visualization**.
7. **Progress & Analytics** — Study minutes by subject, activity mix, and quiz score trends over time.
8. **Rewards & Achievements** — Points ledger, accurate **local-calendar-date** streak tracking (once per day!), 28-day streak calendar heatmap, 9 real badges & virtual gifts, and accessible optional celebration animations.
9. **Settings** — Profile editing, daily goal minutes, timezone selection for streak accuracy, animations toggle, and live **Test Gemini Connection**.

---

## Project Structure

```text
ai_study_assistant/
├── app.py                   # Multi-page Streamlit platform (auth + sidebar nav)
├── agent.py                 # 5-step AI Agent tool router
├── tools.py                 # Gemini-powered study, notes, quiz, and visual tools
├── llm.py                   # Official google-genai SDK wrapper + error handling
├── config.py                # Settings, .env / env var loader, DB path, badges catalog
├── database.py              # SQLAlchemy engine, session manager & init_db()
├── models.py                # All 12 core SQLAlchemy tables + helper tables
├── crud.py                  # Clean CRUD operations with strict user isolation
├── study_assistant.db       # Local SQLite database (auto-created, gitignored)
├── render.yaml              # Render Blueprint deployment config (0.0.0.0 + $PORT + /var/data)
├── .streamlit/
│   └── config.toml          # Production Streamlit server & theme configuration
├── services/                # Auth, notes, PDF/DOCX export, quizzes, planner, streaks, visuals
├── views/                   # All 9 Streamlit pages + shared UI helpers
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Running Locally

### 1. Open PowerShell in the project folder
```powershell
cd "c:\Users\manik\OneDrive\Documents\Bhudevi KrishiMitra\ai_study_assistant"
```

### 2. Install all dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure `.env`
Copy `.env.example` to `.env` and add your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey):

```env
GEMINI_API_KEY=your_real_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TEMPERATURE=0.4
```

### 4. Launch the app
```powershell
streamlit run app.py
```

---

## Deploying to Render (Public Website URL)

### Before Pushing to GitHub
Make sure `.env` and `study_assistant.db` are **never** pushed to GitHub (both are already excluded in `.gitignore`). Verify with:
```powershell
git status
```

### Option A: Deploy with `render.yaml` (Blueprint — Recommended with PostgreSQL)
1. Push the `ai_study_assistant` repository to GitHub.
2. Open [Render Dashboard](https://dashboard.render.com/) -> **New +** -> **Blueprint**.
3. Connect your GitHub repository; Render reads `render.yaml` automatically, provisions a **PostgreSQL** database (`ai-study-assistant-db`), and wires `DATABASE_URL` automatically.
4. When prompted for `GEMINI_API_KEY`, paste your real Google Gemini API key.
5. Click **Apply** and wait for the build to go live!

### Option B: Manual Render Web Service Setup
1. Create a **PostgreSQL** database on Render (recommended for production) and copy its **Internal Database URL**.
2. Go to **New +** -> **Web Service** -> Connect your GitHub repo.
3. **Runtime:** `Python 3`
4. **Build Command:**
   ```bash
   pip install --upgrade pip && pip install -r requirements.txt
   ```
5. **Start Command:**
   ```bash
   streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
   ```
6. **Environment Variables** (in Render Dashboard -> **Environment**):
   - `GEMINI_API_KEY` = your real Google Gemini API key
   - `GEMINI_MODEL` = `gemini-3.5-flash-lite`
   - `GEMINI_TEMPERATURE` = `0.4`
   - `DATABASE_URL` = your Render PostgreSQL **Internal Database URL**

> **PostgreSQL vs SQLite on Render:** Locally, your app keeps using `study_assistant.db` (SQLite) automatically. In production on Render, **PostgreSQL** is preferred because container disks are temporary/ephemeral on restarts and free SQLite disks don't persist across deploys. If you prefer SQLite on Render instead of PostgreSQL, you must attach a paid Persistent Disk mounted at `/var/data` and set `DB_PATH=/var/data/study_assistant.db`.
