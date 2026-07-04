"""
Schedule API Routes
Manage watering and lighting schedules
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import Schedule, ActuatorType

router = APIRouter()

class ScheduleCreate(BaseModel):
    name: str
    actuator: ActuatorType
    start_time: str
    end_time: str
    days_of_week: str
    pwm_value: int = 255
    is_active: bool = True

@router.get("/")
async def get_schedules(db: AsyncSession = Depends(get_db)):
    """Get all schedules"""
    result = await db.execute(select(Schedule))
    return {"status": "ok", "schedules": result.scalars().all()}

@router.post("/")
async def create_schedule(req: ScheduleCreate, db: AsyncSession = Depends(get_db)):
    """Create a new schedule"""
    new_schedule = Schedule(**req.model_dump())
    db.add(new_schedule)
    await db.commit()
    await db.refresh(new_schedule)
    
    return {"status": "ok", "schedule": new_schedule}

@router.delete("/{schedule_id}")
async def delete_schedule(schedule_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a schedule"""
    result = await db.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = result.scalar_one_or_none()
    if schedule:
        await db.delete(schedule)
        await db.commit()
        return {"status": "ok", "message": "Deleted"}
    return {"status": "error", "message": "Not found"}
