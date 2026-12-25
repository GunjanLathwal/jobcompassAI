# JobCompass AI

JobCompass AI is a local-first job discovery and skill-gap application built with React, TypeScript, FastAPI and SQLAlchemy.

## Start locally

Backend:
```powershell
cd backend
py -3.11 -m pip install -r requirements.txt
py -3.11 -m uvicorn app.main:app --reload
```

Frontend:
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` and the API documentation at `http://127.0.0.1:8000/docs`.

## Algorithms

- Resume parsing uses PyMuPDF for PDF text and python-docx for DOCX text.
- Skill extraction is a modular dictionary/phrase pipeline with aliases.
- Job matching combines a word-overlap baseline with extracted required-skill coverage.
- Skill gaps compare extracted skills with the required and preferred skills of each demonstration job.
- Career preferences are stored locally in the browser for each signed-in account.

All job records are explicitly labeled as demonstration data and are not represented as verified vacancies.
