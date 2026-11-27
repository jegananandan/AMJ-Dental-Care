# AMJ Dental Care — Backend API

FastAPI + SQLAlchemy backend for the AMJ Dental Care patient mobile app and clinic admin dashboard.

## Setup (Development)

1. Create & activate virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Configure `.env` (uses SQLite `sqlite:///./amjdental.db` and `DEV_MODE=true` by default).
   - **Default Dev Admin**: `admin@amjdentalcare.com` / `AMJAdmin@2026` — **change `ADMIN_EMAIL` and `ADMIN_PASSWORD` before production**.
3. Run the server:
   ```powershell
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
   ```
4. Swagger docs: `http://localhost:8000/docs`

## Production (PostgreSQL / Supabase + WhatsApp Cloud API)

1. Set `DATABASE_URL=postgresql+psycopg://user:password@host:5432/dbname`
2. Set `DEV_MODE=false`
3. Set a strong `SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`
4. Configure Meta WhatsApp Cloud API:
   - `WHATSAPP_PHONE_NUMBER_ID`
   - `WHATSAPP_ACCESS_TOKEN`
   - `WHATSAPP_ADMIN_NUMBER`
   - Approved template names (`amj_otp`, `amj_appointment_approved`, `amj_appointment_rejected`, `amj_appointment_rescheduled`)

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
