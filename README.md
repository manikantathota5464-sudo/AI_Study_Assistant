# AI Study Assistant — Interactive AI-Powered Learning Platform

A full-stack Python + Streamlit learning platform powered by the **Google Gemini API** (`google-genai`) and a persistent **SQLite + SQLAlchemy** database.

Every statistic, quiz score, study hour, streak, point total, and unlocked badge comes directly from real database records — no hardcoded responses or fake dashboards.

---

## Pages & Features

1. **Dashboard** — Real KPIs (study hours, quizzes, notes, points, streaks, daily goal progress), weekly activity chart, subject-wise quiz chart, and recently unlocked badges.
2. **Ask AI** — Preserves the 5-step AI Agent router (`Auto`, `Question Answering`, `Notes Generator`, `Quiz Generator`, `Study Planner`, `Text Summarizer`) with persistent chat history.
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
├── config.py                # Settings, .env loader, DB path, badges catalog
├── database.py              # SQLite engine, session manager & init_db()
├── models.py                # All 12 core SQLAlchemy tables + helper tables
├── crud.py                  # Clean CRUD operations with strict user isolation
├── study_assistant.db       # SQLite database (auto-created, open in DB Browser)
├── services/
│   ├── auth_service.py      # bcrypt auth, profile, local timezone date helpers
│   ├── gamification.py      # Points ledger, streaks, real badge unlocks
│   ├── planner_service.py   # Task/exam CRUD, time tracking, 3D progress data
│   ├── quiz_service.py      # MCQ/multi-select/T-F grading & negative marking
│   ├── notes_service.py     # Smart Notes & download history persistence
│   ├── export_service.py    # PDF (ReportLab), DOCX (python-docx), TXT, MD exporters
│   └── visuals_service.py   # Matplotlib diagrams/charts, SVG concept map, Three.js 3D
├── views/                   # All 9 Streamlit pages + shared UI helpers
├── data/                    # Persistent SQLite database (auto-created, gitignored)
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Installation & Running Locally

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

Or from any folder:
```powershell
streamlit run "c:\Users\manik\OneDrive\Documents\Bhudevi KrishiMitra\ai_study_assistant\app.py"
```

---

## How to Test Every Feature

1. **Create an account** on the Sign In screen and confirm your Dashboard starts with real `0` values (zero fake stats!).
2. Click **Test Gemini Connection** in the sidebar to verify your key and model.
3. Open **Ask AI**, send a question in `Auto` mode, and check that points + streak update on the Dashboard.
4. Open **Notes Generator**, enter a topic, preview the flowchart/mind map/chart tabs, and download **PDF**, **DOCX**, **TXT**, and **Markdown**. Check **Download History**.
5. Open **Visual Learning Studio** to generate an interactive concept map and explore the **Interactive 3D Lab**.
6. Open **Quiz Center**, enable/disable negative marking, answer questions one by one with Previous/Next, submit, and inspect the result chart and **Past Attempts**.
7. Open **Study Planner**, add/edit/complete/delete a task, add an exam countdown, log study minutes, and rotate the **3D Progress View**.
8. Open **Rewards & Achievements** and **Progress & Analytics** to confirm every badge, streak day, and chart reflects your real actions.
9. Restart Streamlit (`Ctrl + C` → `streamlit run app.py`), sign back in, and verify all your data persisted!
