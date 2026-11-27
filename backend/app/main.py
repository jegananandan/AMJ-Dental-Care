from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.ws import ws_manager
from app.database.init_db import init_db
from app.routes import (
    activities,
    admin,
    appointments,
    auth,
    notifications,
    patients,
    schedules,
    services,
    settings as settings_route,
    specialists,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.PDF_OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    init_db()
    yield


app = FastAPI(
    title="AMJ Dental Care API",
    description="Backend API for AMJ Dental Care Patient Mobile App & Admin Dashboard",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if not settings.DEV_MODE else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(appointments.router)
app.include_router(services.router)
app.include_router(specialists.router)
app.include_router(schedules.router)
app.include_router(activities.router)
app.include_router(notifications.router)
app.include_router(settings_route.router)
app.include_router(admin.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "dev_mode": settings.DEV_MODE,
        "timezone": settings.TIMEZONE,
    }


@app.websocket("/ws/admin")
async def admin_websocket(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
