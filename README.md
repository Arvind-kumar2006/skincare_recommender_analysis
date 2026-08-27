# 🌿 Skincare Routine Recommender

Personalised 4-step skincare routines — ingredient-aware, allergen-safe, and powered by TF-IDF content matching over 1,472 real products.

**Live demo:** https://skincare-recommender-analysis.vercel.app  
**API docs:** https://skincare-recommender-analysis.onrender.com/docs  
**Backend health:** https://skincare-recommender-analysis.onrender.com/health

> ⏱ The backend runs on Render's free tier and sleeps after inactivity. The first request after a sleep period can take 30–60 seconds. The frontend shows a "Server is waking up…" message during this wait.

---

## Quick Start (Local)

You need two terminals — one for the backend, one for the frontend.

### Terminal 1 — Backend (FastAPI)

```bash
cd Backend

# 1. Install Python deps
pip install -r requirements.txt

# 2. Set up environment
cp .env.example .env
# Edit .env — add GEMINI_API_KEY if you want AI narration (optional)

# 3. Start the API server
uvicorn api.main:app --reload
# → Runs at http://localhost:8000
# → Swagger docs at http://localhost:8000/docs
```

### Terminal 2 — Frontend (React + Vite)

```bash
cd frontend

# 1. Install Node deps (already done if node_modules/ exists)
npm install

# 2. Set up environment
cp .env.example .env
# Default: VITE_API_BASE_URL=http://localhost:8000

# 3. Start the dev server
npm run dev
# → Runs at http://localhost:5173
```

Open **http://localhost:5173** in your browser.

---

## Run Tests

```bash
cd Backend
PYTHONPATH=. pytest tests/ -v
```

---

## Project Structure

```
skincare-routine-recommender/
├── Backend/
│   ├── src/
│   │   ├── config.py          # All constants (CONCERN_KEYWORDS, ALLERGEN_CATEGORIES, …)
│   │   ├── safety_rules.py    # allergen_hits() — the safety filter
│   │   ├── recommender.py     # load_data(), recommend_category(), build_routine()
│   │   └── llm_narrator.py    # Gemini narration (optional, graceful fallback)
│   ├── api/
│   │   └── main.py            # FastAPI app — POST /recommend, GET /health
│   ├── tests/
│   │   └── test_recommender.py
│   ├── data/
│   │   ├── raw/cosmetics.csv
│   │   └── processed/cosmetics_clean.csv
│   └── notebooks/
│       └── skincare_recommender_analysis.ipynb
├── frontend/
│   └── src/
│       ├── App.jsx            # Root component + state management
│       ├── api.js             # Backend communication layer
│       └── components/
│           ├── InputForm.jsx  # 4-field form
│           ├── ResultsPanel.jsx
│           └── RoutineCard.jsx
├── DOCUMENTATION.md
└── README.md
```

---

## Deployment

| Service   | What          | Free tier |
|-----------|---------------|-----------|
| **Render**  | Backend (FastAPI) | ✓ (sleeps when idle — ~30–60 s cold start) |
| **Vercel**  | Frontend (Vite)   | ✓ generous |

**Render backend config:**
- Root directory: `Backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
- Environment variables: `GEMINI_API_KEY`, `FRONTEND_ORIGIN` (your Vercel URL)

**Vercel frontend config:**
- Root directory: `frontend`
- Framework: Vite
- Environment variable: `VITE_API_BASE_URL` (your Render URL)

---

> **Note:** `GEMINI_API_KEY` is entirely optional — the app is fully functional without it.  
> Narration simply falls back to showing the structured ingredient-match reasons.
