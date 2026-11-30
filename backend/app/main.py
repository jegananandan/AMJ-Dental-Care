import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError

from app.core.config import settings
from app.core.dependencies import is_admin_token_version_valid
from app.core.security import decode_token
from app.core.ws import ws_manager
from app.database.database import SessionLocal
from app.database.init_db import init_db
from app.models.user import User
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

origins = [o for o in settings.cors_origins_list if o != "*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$" if settings.DEV_MODE else None,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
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
    await websocket.accept()
    try:
        auth_msg = await asyncio.wait_for(websocket.receive_json(), timeout=5.0)
    except Exception:
        await websocket.close(code=1008)
        return

    if not isinstance(auth_msg, dict) or auth_msg.get("type") != "auth":
        await websocket.close(code=1008)
        return

    token = auth_msg.get("token")
    if not token or not isinstance(token, str):
        await websocket.close(code=1008)
        return

    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        token_type = payload.get("type")
        role = payload.get("role")
        if not user_id or token_type != "access" or role != "admin":
            await websocket.close(code=1008)
            return
    except JWTError:
        await websocket.close(code=1008)
        return

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id, User.role == "admin").first()
        if not user or not is_admin_token_version_valid(db, user, payload):
            await websocket.close(code=1008)
            return
    finally:
        db.close()

    ws_manager.register_authenticated(websocket)
    try:
        await websocket.send_json({"type": "auth_ok"})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
