"""
Alerts API Routes
GET /api/alerts - Get list of alerts
PUT /api/alerts/{id}/resolve - Mark an alert as resolved
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List

from app.db.session import get_db
from app.db.models import Alert

router = APIRouter()

@router.get("/")
async def get_alerts(
    limit: int = Query(50, ge=1, le=100),
    is_resolved: bool | None = None,
    db: AsyncSession = Depends(get_db)
):
    """Get recent alerts, optionally filtered by resolution status"""
    query = select(Alert).order_by(desc(Alert.created_at)).limit(limit)
    
    if is_resolved is not None:
        query = query.where(Alert.is_resolved == is_resolved)
        
    result = await db.execute(query)
    alerts = result.scalars().all()
    
    return {"status": "ok", "alerts": alerts}

@router.put("/{alert_id}/resolve")
async def resolve_alert(alert_id: int, db: AsyncSession = Depends(get_db)):
    """Mark an alert as resolved"""
    from datetime import datetime
    
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    
    if alert:
        alert.is_resolved = True
        alert.resolved_at = datetime.utcnow()
        await db.commit()
        return {"status": "ok", "message": "Alert resolved"}
    
    return {"status": "error", "message": "Alert not found"}
