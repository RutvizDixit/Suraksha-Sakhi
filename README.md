# Suraksha Sakhi — Citizen Digital Privacy & DPDP Audit Portal

Suraksha Sakhi helps smartphone users inspect application privacy policies, device permissions, data-sharing flows, and exercise their statutory rights under India's **Digital Personal Data Protection (DPDP) Act, 2023**.

> **Scope Advisory:** Reports analyze *declared privacy practices* and requested permissions — not verified runtime app behaviour. Risk scores are indicative and do not constitute legal advice.

---

## Architecture

- **Frontend (`frontend/`):** React 18, Vite, React Flow (`@xyflow/react`), Recharts, Web Speech API (TTS), and PWA Web Share Target v2 (`manifest.json` + `sw.js`). Ready for **Vercel**.
- **Backend (`backend/`):** Python, FastAPI, SQLite persistence, `pdfplumber` / `PyMuPDF`, `BeautifulSoup4`, `fpdf2` PDF reports, and Google Gemini (`google-genai`). Ready for **Render** or **Docker**.
- **Android Native Project (`android/`):** Kotlin `ACTION_SEND` Share Sheet receiver + optional user-initiated floating assistant (`FloatingSakhiService.kt`).

---

## Deploying to GitHub + Render + Vercel

### 1. Push to GitHub
```powershell
git remote add origin https://github.com/RutvizDixit/suraksha-sakhi.git
git push -u origin main
```
*(Note: `backend/.env` is excluded by `.gitignore` so your `GEMINI_API_KEY` is never pushed to GitHub.)*

### 2. Deploy Backend on Render
1. In **Render Dashboard**, choose **New → Blueprint** and connect your GitHub repository (`render.yaml` is already configured).
2. Set `GEMINI_API_KEY` when prompted.
3. Copy your live Render URL (e.g. `https://suraksha-sakhi-api.onrender.com`).

### 3. Deploy Frontend on Vercel
1. In **Vercel Dashboard**, import the same GitHub repository and set **Root Directory** to `frontend`.
2. Add Environment Variable:
   - `VITE_API_BASE_URL` = `https://suraksha-sakhi-api.onrender.com`
3. Deploy! Once live over HTTPS, installing the site on Android Chrome adds **Suraksha Sakhi** to your mobile **Share** sheet.
4. *(Recommended)* Update `ALLOWED_ORIGINS` on Render to your Vercel URL (e.g. `https://your-app.vercel.app`).

---

## Running Locally

```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend (dev mode)
cd frontend
npm run dev

# Backend tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
