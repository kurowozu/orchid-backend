"""
Reports API Routes
GET /api/reports/daily - Daily statistics
GET /api/reports/weekly - Weekly trend and recommendations
"""

from fastapi import APIRouter
from datetime import datetime
from app.db.influxdb import influx_client

router = APIRouter()

@router.get("/daily")
async def get_daily_report(date: str | None = None):
    """Get min/max/avg for all sensors for a specific day"""
    stats = influx_client.query_daily_stats(date)
    return {
        "status": "ok",
        "date": date or datetime.utcnow().strftime("%Y-%m-%d"),
        "stats": stats
    }

@router.get("/weekly")
async def get_weekly_report():
    """Get weekly aggregated data and insights"""
    # TODO: Calculate weekly trend
    return {
        "status": "ok",
        "summary": "Nhiệt độ ổn định, tuy nhiên độ ẩm có xu hướng giảm vào buổi trưa. Đã tự động tăng thời gian phun sương.",
        "data": "..."
    }
