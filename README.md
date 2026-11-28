# Mera Hisaab

A voice diary for daily-wage construction workers: log work days, advances and payments in Hindi or Hinglish, then ask "Kitna baaki hai?".

Status: skeleton (task A0). The API returns canned replies for now.

## Run
```bash
docker compose up --build
```
Open http://localhost:3000. No .env file or API key is needed.

## Develop
- Backend: `cd backend && pip install -r requirements-dev.txt && uvicorn app.main:app --port 3000`, tests with `python -m pytest`
- Frontend: `cd frontend && npm install && npm run dev`

See docs/PLAN.md and docs/CONTRACT.md. Full README is lane C's task C5.
