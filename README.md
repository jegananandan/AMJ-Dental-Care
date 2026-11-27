# AMJ Dental Care — Full-Stack Application

Complete dental clinic booking & administration system:
- **Backend** (`backend/`): FastAPI, SQLAlchemy, SQLite (dev) / PostgreSQL (prod), JWT + bcrypt OTP auth, WhatsApp Cloud API integration, ReportLab PDF generation, WebSocket real-time admin alerts.
- **Mobile App** (`mobile/`): React Native, Expo Router, TypeScript, Zustand, SecureStore.
- **Admin Dashboard** (`admin/`): React, Vite, TypeScript, TanStack Query, Zustand, WebSocket notifications.

## Quick Start

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
```
- Swagger Docs: `http://localhost:8000/docs`
- Default Dev Admin: `admin@amjdentalcare.com` / `AMJAdmin@2026` (change before production)

### 2. Admin Dashboard
```powershell
cd admin
npm run dev
```
- Opens at `http://localhost:5173`

### 3. Mobile App
```powershell
cd mobile
npx expo start
```

## Generating the Installable Android APK
```powershell
cd mobile
npm install -g eas-cli
eas login
eas build -p android --profile preview
```
