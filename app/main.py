"""
Orchid AIoT Backend - FastAPI Application
Hệ thống AIoT giám sát & chăm sóc hoa lan Hồ Điệp (Phalaenopsis)
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import socketio

from app.core.config import settings
from app.api import sensors, actuators, config, ai, alerts, reports, growth, auth, export, schedule
from app.services.mqtt_service import mqtt_manager
from app.services.scheduler_service import scheduler_manager
from app.db.session import engine, Base
from app.db.influxdb import influx_client


# --- Socket.IO for real-time ---
sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup & Shutdown events"""
    # --- Startup ---
    print("🌿 Starting Orchid AIoT Backend...")

    # Init SQL Server tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ SQL Server connected")

    # Start MQTT listener
    await mqtt_manager.connect()
    print("✅ MQTT Broker connected")

    # Start background scheduler (daily reports, ML retrain, etc.)
    scheduler_manager.start()
    print("✅ Scheduler started")

    # Verify InfluxDB connection
    if influx_client.health():
        print("✅ InfluxDB connected")
    else:
        print("⚠️ InfluxDB connection failed - time-series features disabled")

    print("🚀 Orchid AIoT Backend is ready!")

    yield

    # --- Shutdown ---
    print("🛑 Shutting down Orchid AIoT Backend...")
    await mqtt_manager.disconnect()
    scheduler_manager.shutdown()
    influx_client.close()
    await engine.dispose()
    print("👋 Goodbye!")


# --- FastAPI App ---
app = FastAPI(
    title="Orchid AIoT API",
    description="API Backend cho hệ thống AIoT giám sát & chăm sóc hoa lan Hồ Điệp",
    version="1.0.0",
    lifespan=lifespan,
)

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- API Routes ---
app.include_router(auth.router,      prefix="/api/auth",      tags=["Authentication"])
app.include_router(sensors.router,   prefix="/api/sensors",   tags=["Sensors"])
app.include_router(actuators.router, prefix="/api/actuators", tags=["Actuators"])
app.include_router(config.router,    prefix="/api/config",    tags=["Configuration"])
app.include_router(ai.router,        prefix="/api/ai",        tags=["AI & ML"])
app.include_router(alerts.router,    prefix="/api/alerts",    tags=["Alerts"])
app.include_router(reports.router,   prefix="/api/reports",   tags=["Reports"])
app.include_router(growth.router,    prefix="/api/growth",    tags=["Growth Tracking"])
app.include_router(schedule.router,  prefix="/api/schedule",  tags=["Schedule"])
app.include_router(export.router,    prefix="/api/export",    tags=["Export"])

# --- Mount Socket.IO ---
socket_app = socketio.ASGIApp(sio, other_asgi_app=app)


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "Orchid AIoT Backend",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "mqtt": mqtt_manager.is_connected,
        "influxdb": influx_client.health(),
        "scheduler": scheduler_manager.is_running,
    }
