"""
Configuration API Routes
GET/PUT /api/config/thresholds - Manage alert thresholds
PUT /api/config/controller - Switch controller mode (ON-OFF / PID / Fuzzy PID)
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import Threshold, ControllerMode, Device
from app.services.mqtt_service import mqtt_manager

router = APIRouter()

class ThresholdBase(BaseModel):
    parameter: str
    min_value: float | None = None
    max_value: float | None = None
    unit: str = ""

class ThresholdResponse(ThresholdBase):
    id: int
    device_id: str

class ControllerModeRequest(BaseModel):
    device_id: str
    mode: ControllerMode

@router.get("/thresholds/{device_id}", response_model=List[ThresholdResponse])
async def get_thresholds(device_id: str, db: AsyncSession = Depends(get_db)):
    """Get all thresholds for a specific device"""
    result = await db.execute(select(Threshold).where(Threshold.device_id == device_id))
    thresholds = result.scalars().all()
    return thresholds

@router.put("/thresholds/{device_id}", response_model=List[ThresholdResponse])
async def update_thresholds(device_id: str, thresholds: List[ThresholdBase], db: AsyncSession = Depends(get_db)):
    """Update thresholds and push to ESP32"""
    # 1. Update in database
    result = await db.execute(select(Threshold).where(Threshold.device_id == device_id))
    existing_thresholds = result.scalars().all()
    
    # Simple replace logic for demo purposes
    for existing in existing_thresholds:
        await db.delete(existing)
        
    new_thresholds = []
    for t in thresholds:
        new_t = Threshold(
            device_id=device_id,
            parameter=t.parameter,
            min_value=t.min_value,
            max_value=t.max_value,
            unit=t.unit
        )
        db.add(new_t)
        new_thresholds.append(new_t)
        
    await db.commit()
    
    # 2. Push to ESP32 via MQTT
    threshold_dict = {t.parameter: {"min": t.min_value, "max": t.max_value} for t in thresholds}
    await mqtt_manager.update_thresholds(threshold_dict)
    
    # Return updated
    result = await db.execute(select(Threshold).where(Threshold.device_id == device_id))
    return result.scalars().all()

@router.put("/controller")
async def update_controller_mode(req: ControllerModeRequest, db: AsyncSession = Depends(get_db)):
    """Change control algorithm: ON_OFF, PID, or FUZZY_PID"""
    result = await db.execute(select(Device).where(Device.device_id == req.device_id))
    device = result.scalar_one_or_none()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
        
    device.controller_mode = req.mode
    await db.commit()
    
    # Push mode to ESP32
    await mqtt_manager.set_controller_mode(req.mode.value)
    
    return {"status": "ok", "device_id": req.device_id, "mode": req.mode}
