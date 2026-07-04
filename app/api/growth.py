"""
Growth Log API Routes
Manage orchid growth phases and notes
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime

from app.db.session import get_db
from app.db.models import GrowthLog, GrowthPhase

router = APIRouter()

class GrowthLogCreate(BaseModel):
    phase: GrowthPhase
    notes: str = ""
    image_url: str | None = None

@router.get("/")
async def get_growth_logs(db: AsyncSession = Depends(get_db)):
    """Get history of growth phases"""
    result = await db.execute(select(GrowthLog).order_by(desc(GrowthLog.started_at)))
    return {"status": "ok", "logs": result.scalars().all()}

@router.post("/")
async def add_growth_log(req: GrowthLogCreate, db: AsyncSession = Depends(get_db)):
    """Record a new growth phase"""
    # End the previous phase if exists
    result = await db.execute(select(GrowthLog).order_by(desc(GrowthLog.started_at)).limit(1))
    last_log = result.scalar_one_or_none()
    if last_log and not last_log.ended_at:
        last_log.ended_at = datetime.utcnow()
        
    new_log = GrowthLog(
        phase=req.phase,
        notes=req.notes,
        image_url=req.image_url
    )
    db.add(new_log)
    await db.commit()
    
    return {"status": "ok", "log": new_log}
